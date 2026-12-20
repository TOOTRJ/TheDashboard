"""Budget and cancellation ownership for shared proof-step drivers."""
import asyncio
import unittest

from tests.security_support import deny_network
with deny_network():
    from vonneumann.core.cooperative_work import run_sync, run_async
    from vonneumann.core.prospective_recovery import RecoveryBudget, RecoveryPolicy, RecoveryLimit


class CooperativeWorkTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    async def test_cancel_closes_nested_owned_work_before_resuming_mutation(self):
        entered = asyncio.Event()
        active, mutations, cleanup = set(), [], []

        def inner():
            active.add('owned')
            try:
                entered.set()
                yield None
                mutations.append('must not resume')
                return 'unpublished'
            finally:
                active.remove('owned')
                cleanup.append('closed')

        def outer():
            return (yield from inner())

        task = asyncio.create_task(run_async(outer()))
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual((active, mutations, cleanup), (set(), [], ['closed']))

    async def test_same_cumulative_budget_is_checked_without_double_charging_reads(self):
        now = [0.0]
        budget = RecoveryBudget(RecoveryPolicy(), monotonic=lambda: now[0])
        budget.check(bytes=4096, pages=2, entries=1)

        def proof():
            for _ in range(32):
                yield None
            return ('verified', 17)

        result = await run_async(proof(), check=budget.check)
        self.assertEqual(result, ('verified', 17))
        self.assertEqual((budget.started, budget.bytes, budget.pages, budget.entries),
                         (0.0, 4096, 2, 1))
        self.assertIsNone(budget.reason)

    async def test_late_completed_result_is_refused_and_generator_is_closed(self):
        now, closed = [0.0], []
        budget = RecoveryBudget(RecoveryPolicy(), monotonic=lambda: now[0])

        def proof():
            try:
                yield None
                now[0] = 900.000001
                return 'must not publish'
            finally:
                closed.append(True)

        with self.assertRaisesRegex(RecoveryLimit, 'recovery_time_limit'):
            await run_async(proof(), check=budget.check)
        self.assertEqual(closed, [True])
        self.assertEqual((budget.started, budget.bytes, budget.pages, budget.entries),
                         (0.0, 0, 0, 0))

    async def test_exception_identity_is_preserved_by_both_drivers(self):
        class DomainFailure(Exception):
            pass
        expected = DomainFailure('fixed public reason')
        closed = []

        def proof():
            try:
                yield None
                raise expected
            finally:
                closed.append(True)

        with self.assertRaises(DomainFailure) as sync_error:
            run_sync(proof())
        with self.assertRaises(DomainFailure) as async_error:
            await run_async(proof())
        self.assertIs(sync_error.exception, expected)
        self.assertIs(async_error.exception, expected)
        self.assertEqual(closed, [True, True])

    async def test_invalid_boundary_closes_work_in_both_drivers(self):
        closed = []

        def proof():
            try:
                yield True
                self.fail('invalid work boundary resumed')
            finally:
                closed.append(True)

        with self.assertRaisesRegex(ValueError, 'proof_work_boundary_invalid'):
            run_sync(proof())
        with self.assertRaisesRegex(ValueError, 'proof_work_boundary_invalid'):
            await run_async(proof())
        self.assertEqual(closed, [True, True])
