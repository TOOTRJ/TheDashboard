"""Genuine held-position terminal originals, exclusion and restart semantics."""
import base64
from copy import deepcopy
from dataclasses import replace
import unittest
from uuid import UUID, uuid4

from tests.security_support import deny_network
with deny_network():
    from tests.prospective_v18_support import NativeJournal, genuine_held
    from tests.test_prospective_ga_v3_model import inputs_for_mark, new_inputs
    from tests.test_prospective_source_v3 import OWNER, RUN
    from vonneumann.core.prospective_runtime import (ProspectiveRuntime, RuntimePending,
        RuntimeRefused, JournalExcluded)
    from vonneumann.core.prospective_terminal import TerminalBundle, prepare_terminal, verify_terminal
    from vonneumann.market import provider_acquisition_v3 as acquisition


class TerminalBundleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = deny_network(); guard.__enter__(); self.addCleanup(guard.__exit__, None, None, None)
        self.fixture = await genuine_held()
        original = self.fixture['runtime']
        self.journal = NativeJournal(self.fixture['entries'])
        self.runtime = ProspectiveRuntime(OWNER, RUN, self.journal,
            lambda kind, digest: self.fixture['artifacts'][kind, digest])
        self.runtime._ledger = deepcopy(original._ledger)
        self.runtime._state = original.state
        self.runtime._sequence, self.runtime._head_sha256 = original.sequence, original.head_sha256
        self.before = self.runtime.state.to_dict()
        self.assertEqual(len(self.before['positions']), 8)
        self.binding = self.fixture['config'].initial_binding
        self.input = inputs_for_mark(self.fixture['last_observation'], serial=900, generation=1, offset=1_000_000)
        self.request_id = str(uuid4())

    def bundle(self, *, rollover=False):
        if not rollover:
            return prepare_terminal(self.runtime, self.request_id, self.binding, stop_inputs=self.input)
        binding = replace(self.binding, acquisition_epoch=str(UUID(int=8_000_001)))
        first = new_inputs(self.input.event_us, 1_000_000, serial=901, generation=1, epoch=binding.acquisition_epoch)
        second = new_inputs(self.input.event_us + 1, 1_000_001, serial=902, generation=1, epoch=binding.acquisition_epoch)
        return prepare_terminal(self.runtime, self.request_id, binding, rollover_inputs=first, stop_inputs=second)

    async def test_same_epoch_stop_retains_all_eight_positions_and_aborts_unscored(self):
        bundle = self.bundle()
        following = verify_terminal(self.runtime, bundle)
        self.assertEqual(self.runtime.state.to_dict(), self.before)
        self.assertEqual(following.state.to_dict()['positions'], self.before['positions'])
        self.assertEqual(following.state.to_dict()['status'], 'stopped')
        self.assertTrue(all(not assessment['selection_eligible'] and assessment['fitness_float64'] is None
            for row in following.history[-1:] for assessment in row['assessments']))

    async def test_prepared_rollover_pair_survives_both_lost_acknowledgements_without_new_epoch(self):
        await self.journal.begin_close(self.request_id, 'owner_stop')
        bundle = self.bundle(rollover=True)
        self.journal.lose_prepare = self.journal.lose_apply = True
        with self.assertRaises(TimeoutError):
            await self.journal.prepare_terminal(self.request_id, bundle.wire, bundle.sha256)
        retained = await self.journal.get_closing()
        with self.assertRaises(TimeoutError):
            await self.journal.apply_terminal(self.request_id, retained['bundle_sha256'])
        retained = await self.journal.get_closing()
        following = verify_terminal(self.runtime, TerminalBundle(retained['bundle_wire']))
        self.assertEqual(following.state.to_dict()['positions'], self.before['positions'])
        self.assertEqual(following.head_sha256, self.journal.rows[-1].sha256)
        restarted = ProspectiveRuntime(OWNER, RUN, self.journal,
            lambda kind, digest: self.fixture['artifacts'][kind, digest])
        restarted.restore(self.journal.rows)
        self.assertEqual(restarted.state.to_dict(), following.state.to_dict())
        self.assertEqual(self.journal.calls['prepare'], 1)
        self.assertEqual(self.journal.calls['apply'], 1)

    async def test_corrupt_second_entry_does_not_mutate_original_and_no_state_mirror_is_imported(self):
        bundle = self.bundle(rollover=True)
        row = bundle.to_dict()
        second = bundle.entries[-1].to_dict()
        second['previous_sha256'] = '0' * 64
        row['entries'][-1] = base64.b64encode(acquisition.canonical(second)).decode()
        with self.assertRaises(RuntimeRefused):
            TerminalBundle(acquisition.canonical(row))
        self.assertEqual(self.runtime.state.to_dict(), self.before)

    async def test_only_exact_native_exclusion_clears_pending_uuid4_original(self):
        original = prepare_terminal(self.runtime, self.request_id, self.binding, stop_inputs=self.input).entries[0]
        # Ordinary losing command has a separate UUIDv4 identity. Its immutable
        # bytes remain the reconciliation subject after the native fence.
        row = original.to_dict(); row['command_id'] = str(uuid4())
        from vonneumann.core.prospective_runtime import JournalEntry
        pending = JournalEntry(acquisition.canonical(row))
        self.runtime._pending = pending
        with self.assertRaises(RuntimePending):
            await self.runtime.reconcile()
        self.assertTrue(self.runtime.pending)
        await self.journal.begin_close(self.request_id, 'owner_stop')
        with self.assertRaises(JournalExcluded):
            await self.runtime.reconcile()
        self.assertFalse(self.runtime.pending)
        self.assertEqual(self.runtime.state.to_dict(), self.before)


if __name__ == '__main__':
    unittest.main()
