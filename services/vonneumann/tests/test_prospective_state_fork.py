"""The two model proofs may reuse their own preimage, never each other's."""
import asyncio
import unittest
from unittest.mock import patch

from tests.security_support import deny_network
with deny_network():
    from tests import test_prospective_ga_v3_model as fixture
    from vonneumann.core.cooperative_work import run_async
    from vonneumann.research import prospective_ga_v3_model as model


class StateForkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep the expensive public history local to this fixture.
        class Bootstrap(fixture.ProspectiveModelV3Tests):
            pass

        Bootstrap.setUpClass()
        case = Bootstrap()
        try:
            case.setUp()
            case.bootstrap()
            cls.original = case.ledger
            initial = case.initial_inputs
            cls.inputs = fixture.new_inputs(initial.event_us + 500_000,
                initial.clock.monotonic_us + 500_000, serial=5)
        finally:
            case.doCleanups()
            Bootstrap.tearDownClass()

    def setUp(self):
        self.enterContext(deny_network())
        self.ledger = self.original._proof_snapshot()
        self.state = self.ledger._owned_current

    def stage(self):
        stage, _ = model._stage(self.state, 'control', None, None, None, None, None,
                                self.inputs, self.ledger)
        return stage

    def test_independent_reconstruction_decodes_its_own_preimage_once(self):
        decoded = []
        original = model.V3State.to_dict_steps

        def count(state):
            value = yield from original(state)
            decoded.append(value)
            return value

        with patch.object(model.V3State, 'to_dict_steps', count):
            stop = model.prepare_control(self.state, 'stop', self.inputs, ledger=self.ledger)
            self.assertEqual(len(decoded), 1)
            self.ledger.accept(stop)
        self.assertEqual(len(decoded), 2)
        self.assertEqual(decoded[0], decoded[1])
        self.assertIsNot(decoded[0]['engine'], decoded[1]['engine'])
        self.assertEqual(stop.transition['before'], self.state.to_dict())
        self.assertEqual(self.ledger._current['status'], 'stopped')

    def test_mutable_fork_has_no_shared_containers(self):
        def containers(value):
            if type(value) in (dict, list):
                yield id(value)
                for child in value.values() if type(value) is dict else value:
                    yield from containers(child)

        stage = self.stage()
        work, _, _ = model.run_sync(self.state._fork_steps(stage=stage))
        self.assertEqual(work, stage.before)
        self.assertTrue(set(containers(work)).isdisjoint(containers(stage.before)))
        work['accounts'][0]['cash'] = '0'
        work['engine']['members'].clear()
        self.assertEqual(stage.before, self.state.to_dict())
        self.assertEqual(self.ledger._current, stage.before)

    def test_python_equal_numeric_substitution_cannot_pass_either_comparison(self):
        stage = self.stage()
        for target in (stage.before, self.ledger._current):
            revision = target['revision']
            target['revision'] = float(revision)
            self.assertEqual(stage.before, self.ledger._current)
            with self.assertRaises(model.ModelError):
                model._start(self.state, self.inputs, ledger=stage, stop=True)
            target['revision'] = revision
        with self.assertRaises(model.ModelError):
            model.run_sync(self.ledger._check_wire_steps(stage.wire, fixture.RUN, fixture.OWNER))
        self.assertEqual(len(self.ledger._history), 1)

    def test_stale_stage_and_changed_live_preimage_refuse_without_publication(self):
        stage = self.stage()
        stop = model.prepare_control(self.state, 'stop', self.inputs, ledger=self.ledger)
        with self.assertRaises(model.ModelError):
            model.run_sync(stop.state._fork_steps(stage=stage))
        proof = self.ledger.accept_steps(stop)
        next(proof)
        self.ledger._current['revision'] += 1
        with self.assertRaises(model.ModelError):
            model.run_sync(proof)
        self.assertIs(self.ledger._owned_current, self.state)
        self.assertEqual(len(self.ledger._history), 1)
        self.assertFalse(self.ledger._accepted)

    def test_copy_yields_and_rejects_cycles_and_wrong_shapes(self):
        stage = self.stage()
        work = self.state._fork_steps(stage=stage)
        self.assertIsNone(next(work))
        work.close()
        self.assertEqual(self.ledger._current, self.state.to_dict())
        cycle = []
        cycle.append(cycle)
        for broken in (cycle, (1,), {0: 'key'}, [None] * 4097):
            with self.assertRaises(model.ModelError):
                model.run_sync(model._copy_preimage_steps(broken))

    def test_interruption_during_independent_copy_keeps_original_ledger(self):
        stop = model.prepare_control(self.state, 'stop', self.inputs, ledger=self.ledger)
        original_copy = model._copy_preimage_steps
        history = tuple(self.ledger._history)
        identities = set(self.ledger._identities)
        reached = asyncio.Event()

        def observe(before):
            for boundary in original_copy(before):
                reached.set()
                yield boundary

        async def cancel_copy():
            task = asyncio.create_task(run_async(self.ledger.accept_steps(stop)))
            try:
                await asyncio.wait_for(reached.wait(), timeout=5)
                self.assertTrue(task.cancel())
                with self.assertRaises(asyncio.CancelledError):
                    await task
            finally:
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)

        with patch.object(model, '_copy_preimage_steps', observe):
            asyncio.run(cancel_copy())
        self.assertIs(self.ledger._owned_current, self.state)
        self.assertEqual(self.ledger._current, self.state.to_dict())
        self.assertEqual(tuple(self.ledger._history), history)
        self.assertEqual(self.ledger._identities, identities)
        self.assertFalse(self.ledger._accepted)
