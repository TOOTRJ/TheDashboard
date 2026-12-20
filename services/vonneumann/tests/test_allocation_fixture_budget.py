"""Pure owned-lock observation regressions; no PostgreSQL or subprocesses."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from tests.security_support import deny_network

with deny_network():
    from tests.postgres import allocation_control_v3_fixture as fixture
    from tests.postgres import test_allocation_stop_intent_v3 as stop_intent


class AllocationFixtureObservationBudgetTests(unittest.TestCase):
    def setUp(self):
        for context in (deny_network(),
                        patch.object(fixture.subprocess, 'Popen', side_effect=AssertionError('No process')),
                        patch.object(fixture.subprocess, 'run', side_effect=AssertionError('No process'))):
            context.__enter__()
            self.addCleanup(context.__exit__, None, None, None)
        self.clock = SimpleNamespace(now=100.0)
        clock = patch.object(fixture.time, 'monotonic', side_effect=lambda: self.clock.now)
        clock.start(); self.addCleanup(clock.stop)
        self.subject = fixture.AllocationFixture.__new__(fixture.AllocationFixture)
        self.subject.db = SimpleNamespace(scalar=Mock())

    def replies(self, values):
        values = iter(values)

        def scalar(query, *, timeout):
            self.assertEqual(query, 'SELECT to_jsonb(pg_blocking_pids(101));')
            elapsed, blockers = next(values)
            self.clock.now += elapsed
            return json.dumps(blockers)

        self.subject.db.scalar.side_effect = scalar

    def test_explicit_stop_budget_observes_exact_blocker_after_original_window(self):
        self.replies(((.4, []), (.4, [202])))
        self.subject.wait_for_blocker(101, 202, observation_seconds=2)
        self.assertEqual(self.subject.db.scalar.call_count, 2)
        self.assertEqual([c.kwargs['timeout'] for c in self.subject.db.scalar.call_args_list], [1, 1])
        self.assertAlmostEqual(self.clock.now, 100.8)

    def test_default_window_and_remaining_probe_deadline_are_preserved(self):
        self.replies(((.45, []), (.10, [202])))
        self.subject.wait_for_blocker(101, 202)
        timeouts = [c.kwargs['timeout'] for c in self.subject.db.scalar.call_args_list]
        self.assertAlmostEqual(timeouts[0], .6)
        self.assertAlmostEqual(timeouts[1], .15)
        self.assertAlmostEqual(self.clock.now, 100.55)

    def test_exact_blocker_at_or_after_deadline_is_not_accepted(self):
        for budget, elapsed in ((.6, .6), (.6, .7), (2, 2)):
            with self.subTest(budget=budget, elapsed=elapsed):
                self.clock.now = 100.0
                self.subject.db.scalar.reset_mock()
                self.replies(((elapsed, [202]),))
                with self.assertRaisesRegex(RuntimeError, '^b2_owned_lock_event_unobserved$'):
                    self.subject.wait_for_blocker(101, 202, observation_seconds=budget)
                self.assertEqual(self.subject.db.scalar.call_count, 1)
                self.assertLessEqual(self.subject.db.scalar.call_args.kwargs['timeout'], budget)

    def test_wrong_extra_or_boolean_blockers_do_not_authorize_the_race(self):
        for blockers, blocker_pid in (([303], 202), ([202, 303], 202), ([], 202), ([True], 1)):
            with self.subTest(blockers=blockers, blocker_pid=blocker_pid):
                self.clock.now = 100.0
                self.subject.db.scalar.reset_mock()
                self.replies(((.2, blockers), (.2, blockers), (.2, blockers)))
                with self.assertRaisesRegex(RuntimeError, '^b2_owned_lock_event_unobserved$'):
                    self.subject.wait_for_blocker(101, blocker_pid)
                self.assertEqual(self.subject.db.scalar.call_count, 3)

    def test_invalid_identities_or_budgets_refuse_before_any_observer(self):
        for waiter, blocker in ((True, 202), (101, False), (101, 101), (0, 202), (101, -1), ('101', 202)):
            with self.subTest(waiter=waiter, blocker=blocker):
                with self.assertRaisesRegex(ValueError, '^b2_owned_backend_identity_refused$'):
                    self.subject.wait_for_blocker(waiter, blocker)
        for budget in (True, False, 0, -.1, 2.0001, float('inf'), float('nan'), '2', None):
            with self.subTest(budget=budget):
                with self.assertRaisesRegex(ValueError, '^b2_owned_observation_budget_refused$'):
                    self.subject.wait_for_blocker(101, 202, observation_seconds=budget)
        self.subject.db.scalar.assert_not_called()

    def test_stop_intent_alone_requests_two_seconds_with_existing_four_second_sql_lock(self):
        helper = SimpleNamespace(fixture=SimpleNamespace(wait_for_blocker=Mock()))
        waiter = SimpleNamespace(send=Mock(), backend_pid=Mock(return_value=101),
                                 _process=SimpleNamespace(stdin=SimpleNamespace(close=Mock())))
        winner = SimpleNamespace(backend_pid=Mock(return_value=202))
        stop_intent.AllocationStopIntentNativeTests.wait_for_operation(helper, waiter, winner, 'SELECT race;')
        self.assertEqual(waiter.send.call_args_list,
                         [call("SET LOCAL lock_timeout='4000ms';\n"), call('SELECT race;')])
        helper.fixture.wait_for_blocker.assert_called_once_with(101, 202, observation_seconds=2)
        waiter._process.stdin.close.assert_called_once_with()
