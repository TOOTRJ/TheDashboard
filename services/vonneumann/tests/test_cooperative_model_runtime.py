"""Genuine public model proof equivalence and cooperative atomicity checks.

The literal source corpus is synthetic, not native authority or market evidence.
No provider, database, private original, thread or background worker is used.
"""
import asyncio
from dataclasses import replace
import hashlib
import unittest
from unittest.mock import patch
from uuid import UUID

from tests.security_support import deny_network

with deny_network():
    from tests import test_prospective_ga_v3_model as fixtures
    from tests import test_prospective_source_v3 as sources
    from tests import test_prospective_runtime as journals
    from vonneumann.core import prospective_runtime as runtime_module
    from vonneumann.core.cooperative_work import run_async, run_sync
    from vonneumann.research import prospective_ga_v3_model as model
    from vonneumann.research.prospective_ga_v3_policy import V3Config, SourceBinding


# Independently executed released pre-refactor model/runtime source hashes:
# 71a6daff63187686c879227afc5d1207adc010b00c14d5f84b935befc233afb5
# 3784ddbc683fa75505839b5eba28fb045dec3e36cc348521e4adf11418515d50
# Every entry/state digest belongs to the literal public 39-entry trajectory.
BASELINE_ENTRY_DIGEST_ROOT = '33dce8978a44e2845b1b72faffb79a65ce594c75eed268c5b321238e2eb2aec0'
BASELINE_STATE_DIGEST_ROOT = 'df460fd2bd820a5f4960d38cecc36a79b04c98fbd32995b86c402f6f56a83e88'
BASELINE_HISTORY_DIGEST = 'ef95e77bd6eb4ca92e7bdea4a2d7862308fce4c228619e3735afc484f5669ebb'
BASELINE_IDENTITIES_DIGEST = '66a30b5a74d4c10cbc23cdeb385450d34d93693d9357fad4f23a6fca9a4f1261'
BASELINE_HELD_STOP_DIGEST = '6a756c96fd2146438fe344d80fd0ef73748e67efcf6d572cb62cf53caea15415'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class ArtifactFixture:
    def __init__(self):
        self.originals, self.retained = {}, set()

    def __call__(self, kind, value):
        return self.originals[kind, value]

    def resolve_steps(self, kind, value):
        yield None
        return self(kind, value)

    def retain(self, dependencies):
        self.retained = set(dependencies)


async def public_trace(runtime_type=runtime_module.ProspectiveRuntime):
    from vonneumann.market import prospective_source_v3 as source
    marks = tuple(sources.mark(index, price='100') for index in range(915))
    history = source.derive_sampled_history(sources.seal(marks))
    series = source.derive_close_series(history, expected_history_sha256=history.sha256)
    artifacts = ArtifactFixture()
    artifacts.originals.update({('history', history.sha256): history, ('series', series.sha256): series})
    journal = journals.MemoryJournal()
    runtime = runtime_type(sources.OWNER, sources.RUN, journal, artifacts)
    config = V3Config(sources.OWNER, sources.RUN, sources.MARKET,
        SourceBinding(sources.OWNER, sources.RUN, sources.MARKET, sources.PROCESS,
                      sources.PRINCIPAL, sources.PACKAGE), fixtures.fill_policy())
    serial = 0
    snapshots = {}

    async def commit(candidate):
        nonlocal serial
        serial += 1
        await runtime.submit(candidate, command_id=str(UUID(int=900000+serial)))
        state = runtime.state.to_dict()
        snapshots[serial] = (digest(runtime.state._V3State__wire), len(state['positions']), state['engine']['generation'])
        expected = {(kind, value) for kind, value in (
            ('history', state['source']['history_sha256']), ('series', state['source']['close_series_sha256']),
            ('mark', state['source']['last_mark_sha256'])) if value is not None}
        if artifacts.retained != expected:
            raise AssertionError('current_head_cache_retention_changed')

    await commit(runtime.prepare_bootstrap(config, history, series,
        inputs=fixtures.new_inputs((sources.END+5)*1000000, 54905000000)))
    all_marks = list(marks)
    trajectory = ('100', '80', '120', '100', '120', '80', '120', '100', '120')
    held_stop = None
    for bar, price in enumerate(trajectory):
        added_series = None
        if bar:
            all_marks.extend(sources.mark(index, price=trajectory[bar-1])
                             for index in range(915+(bar-1)*15, 915+bar*15))
            end = sources.END+bar*900
            history = source.derive_sampled_history(sources.seal(tuple(all_marks[-30:]),
                start=end-1800, end=end, seal_id=str(UUID(int=100000+bar))),
                previous=history, expected_previous_sha256=history.sha256)
            added_series = source.derive_close_series(history, expected_history_sha256=history.sha256)
            artifacts.originals['history', history.sha256] = history
            artifacts.originals['series', added_series.sha256] = added_series
        for later in (False, True):
            mark = sources.mark(915+bar*15+int(later), price=price)
            artifacts.originals['mark', mark.sha256] = mark
            inputs = fixtures.inputs_for_mark(mark, serial=10+serial,
                generation=runtime.state.to_dict()['engine']['generation']+1)
            await commit(runtime.prepare_protective(mark, inputs=inputs))
            await commit(runtime.prepare_decision(mark, inputs=inputs,
                history=history if bar and not later else None,
                series=added_series if bar and not later else None))
        if bar == 3:
            if len(runtime.state.to_dict()['positions']) != 8:
                raise AssertionError('public_held_fixture_changed')
            held_inputs = replace(inputs, clock=replace(inputs.clock,
                wall_lower_us=inputs.event_us+100000, wall_upper_us=inputs.event_us+100000,
                monotonic_us=inputs.clock.monotonic_us+100000), event_us=inputs.event_us+100000)
            held_stop = runtime.prepare_control('stop', held_inputs)
    rolled = SourceBinding(sources.OWNER, sources.RUN, sources.MARKET, str(UUID(int=990001)),
                           sources.PRINCIPAL, sources.PACKAGE)
    event = inputs.event_us+1000000
    roll_inputs = fixtures.new_inputs(event, 100, serial=999, generation=3, epoch=rolled.acquisition_epoch)
    await commit(runtime.prepare_epoch_rollover(rolled, roll_inputs))
    stop_inputs = replace(roll_inputs, clock=replace(roll_inputs.clock,
        wall_lower_us=event+100000, wall_upper_us=event+100000, monotonic_us=100100),
        event_us=event+100000)
    await commit(runtime.prepare_control('stop', stop_inputs))
    return runtime, journal, artifacts, snapshots, held_stop


class CooperativeModelRuntimeTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        with deny_network():
            cls.runtime, cls.journal, cls.artifacts, cls.snapshots, cls.held_stop = asyncio.run(public_trace())
            cls.expected_history = cls.runtime.history

    def setUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    def fresh(self):
        return runtime_module.ProspectiveRuntime(sources.OWNER, sources.RUN, self.journal, self.artifacts)

    def test_sync_trajectory_matches_independent_released_model_wire_oracle(self):
        self.assertEqual(len(self.journal.rows), 39)
        self.assertEqual(digest('\n'.join(entry.sha256 for entry in self.journal.rows).encode()),
                         BASELINE_ENTRY_DIGEST_ROOT)
        self.assertEqual(digest('\n'.join(self.snapshots[i][0] for i in range(1, 40)).encode()),
                         BASELINE_STATE_DIGEST_ROOT)
        self.assertEqual(digest(b'\n'.join(self.runtime._ledger._history)), BASELINE_HISTORY_DIGEST)
        from vonneumann.market import provider_acquisition_v3 as acquisition
        self.assertEqual(digest(acquisition.canonical(sorted(self.runtime._ledger._identities))),
                         BASELINE_IDENTITIES_DIGEST)
        self.assertEqual(digest(self.held_stop._wire), BASELINE_HELD_STOP_DIGEST)
        self.assertEqual(self.snapshots[17][1:], (8, 0))
        self.assertEqual(self.snapshots[33][1:], (8, 1))
        self.assertEqual(self.snapshots[39][2], 2)

    async def test_complete_cooperative_replay_matches_original_bytes_rng_and_held_terminal_history(self):
        following = self.fresh(); following.begin_restore()
        checkpoints = 0
        def check():
            nonlocal checkpoints
            checkpoints += 1
            # Every scheduling/check boundary observes the entire old or new
            # commit, never a ledger updated ahead of the runtime publication.
            if (following.state is not following._ledger._owned_current
                or len(following._ledger._history) != following.sequence):
                raise AssertionError('partial_ledger_runtime_commit')
        for entry in self.journal.rows:
            await following.restore_page_async((entry,), check=check)
            self.assertEqual(digest(following.state._V3State__wire), self.snapshots[following.sequence][0])
        following.finish_restore()
        self.assertGreater(checkpoints, len(self.journal.rows)*10)
        self.assertEqual(following.head_sha256, self.runtime.head_sha256)
        self.assertEqual(await following.history_async(), self.expected_history)
        self.assertEqual(following._ledger._identities, self.runtime._ledger._identities)
        self.assertEqual(following._ledger._acquisition_epochs, self.runtime._ledger._acquisition_epochs)
        self.assertEqual(len(following._ledger._accepted), 1)
        self.assertEqual(following.state.to_dict()['status'], 'stopped')
        self.assertEqual(len(self.held_stop.state.to_dict()['positions']), 8)
        self.assertTrue(all(row['status']=='aborted' and row['selection_eligible'] is False
                            for row in self.held_stop.history['assessments']))

    async def test_budget_failure_before_commit_keeps_runtime_and_ledger_unpublished_and_busy(self):
        following = self.fresh(); following.begin_restore()
        checks = 0
        def budget():
            nonlocal checks
            checks += 1
            if checks == 15:
                raise RuntimeError('owned_test_budget')
        with self.assertRaisesRegex(RuntimeError, 'owned_test_budget'):
            await following.restore_page_async(self.journal.rows[:1], check=budget)
        self.assertIsNone(following.state); self.assertEqual(following.sequence, 0)
        self.assertIsNone(following._ledger._current); self.assertEqual(following._ledger._history, [])
        self.assertTrue(following._busy); self.assertTrue(following._restoring)
        with self.assertRaises(runtime_module.RuntimePending): following._idle()

    async def test_last_precommit_failure_and_changed_original_leave_all_owned_state_untouched(self):
        following = self.fresh(); following.begin_restore()
        accept = following._ledger._accept_proof_steps
        calls = []
        def refused(candidate, original, proof, *, before_commit=None, **arguments):
            def fail():
                if before_commit is not None: before_commit()
                calls.append('precommit')
                raise RuntimeError('owned_precommit_refusal')
            return (yield from accept(candidate, original, proof, before_commit=fail, **arguments))
        following._ledger._accept_proof_steps = refused
        with self.assertRaisesRegex(RuntimeError, 'owned_precommit_refusal'):
            await following.restore_page_async(self.journal.rows[:1])
        self.assertEqual(calls, ['precommit'])
        self.assertIsNone(following.state); self.assertIsNone(following._ledger._current)
        self.assertEqual(following._ledger._history, []); self.assertEqual(following.sequence, 0)
        self.assertTrue(following._busy)

        following = self.fresh(); following.begin_restore()
        entry = runtime_module.JournalEntry(self.journal.rows[0].wire)
        count = 0
        def changed():
            nonlocal count
            count += 1
            if count == 5: object.__setattr__(entry, 'wire', self.journal.rows[1].wire)
        with self.assertRaises(runtime_module.RuntimeRefused):
            await following.restore_page_async((entry,), check=changed)
        self.assertIsNone(following.state); self.assertIsNone(following._ledger._current)
        self.assertEqual(following._ledger._history, []); self.assertEqual(following.sequence, 0)
        self.assertTrue(following._busy)

    async def test_transient_original_state_rng_and_ledger_mutation_cannot_poison_replay(self):
        following = self.fresh(); following.restore(self.journal.rows[:1])
        state = following.state
        old_wire, old_strategy = state._V3State__wire, state._V3State__strategy
        old_current = following._ledger._current
        old_ids, old_epochs = set(following._ledger._identities), set(following._ledger._acquisition_epochs)
        reached = []
        artifacts = self.artifacts
        class ChangedOriginal:
            def resolve_steps(inner, kind, value):
                if not reached:
                    reached.append('changed')
                    object.__setattr__(state, '_V3State__wire', self.runtime.state._V3State__wire)
                    object.__setattr__(state, '_V3State__strategy', self.runtime.state._V3State__strategy)
                    following._ledger._current = self.runtime.state.to_dict()
                    following._ledger._identities.clear(); following._ledger._acquisition_epochs.clear()
                yield None
                return artifacts(kind, value)
            def retain(inner, dependencies): artifacts.retain(dependencies)
        following._artifacts = ChangedOriginal()
        accept = following._ledger._accept_proof_steps
        def restore_before_second_replay(candidate, original, proof, **arguments):
            # Restore only after the FIRST independent model replay has finished.
            # An end-only equality check would miss the intervening poisoning.
            object.__setattr__(state, '_V3State__wire', old_wire)
            object.__setattr__(state, '_V3State__strategy', old_strategy)
            following._ledger._current = old_current
            following._ledger._identities.update(old_ids)
            following._ledger._acquisition_epochs.update(old_epochs)
            reached.append('restored')
            return (yield from accept(candidate, original, proof, **arguments))
        following._ledger._accept_proof_steps = restore_before_second_replay
        following._busy = following._restoring = True
        try:
            await following.restore_page_async(self.journal.rows[1:2])
        finally:
            object.__setattr__(state, '_V3State__wire', old_wire)
            object.__setattr__(state, '_V3State__strategy', old_strategy)
            if 'restored' not in reached:
                following._ledger._current = old_current
                following._ledger._identities.update(old_ids)
                following._ledger._acquisition_epochs.update(old_epochs)
        self.assertEqual(reached, ['changed', 'restored'])
        self.assertEqual(digest(following.state._V3State__wire), self.snapshots[2][0])
        self.assertEqual(following.head_sha256, self.journal.rows[1].sha256)

    async def test_transient_config_clock_and_identity_inputs_use_the_call_time_snapshot(self):
        row = self.journal.rows[0].to_dict()
        history = self.artifacts('history', row['witness']['history_sha256'])
        series = self.artifacts('series', row['witness']['series_sha256'])
        config = V3Config(sources.OWNER, sources.RUN, sources.MARKET,
            SourceBinding(sources.OWNER, sources.RUN, sources.MARKET, sources.PROCESS,
                          sources.PRINCIPAL, sources.PACKAGE), fixtures.fill_policy())
        inputs = fixtures.new_inputs((sources.END+5)*1000000, 54905000000)
        ledger = model.OfflineLedger(sources.OWNER, sources.RUN)
        work = model.bootstrap_steps(config, history, series,
            expected_history_sha256=history.sha256, inputs=inputs, ledger=ledger)
        cash, wall = config.initial_cash, inputs.clock.wall_upper_us
        object.__setattr__(config, 'initial_cash', '2000')
        object.__setattr__(inputs.clock, 'wall_upper_us', 0)
        ledger._identities.update(inputs.ids)
        reached = []
        create = model.V3Candidate.create_steps
        def restore_after_calculation(state, wire, witness):
            object.__setattr__(config, 'initial_cash', cash)
            object.__setattr__(inputs.clock, 'wall_upper_us', wall)
            ledger._identities.clear()
            reached.append('restored_after_calculation')
            return (yield from create(state, wire, witness))
        try:
            with patch.object(model.V3Candidate, 'create_steps', side_effect=restore_after_calculation):
                candidate = await run_async(work)
        finally:
            object.__setattr__(config, 'initial_cash', cash)
            object.__setattr__(inputs.clock, 'wall_upper_us', wall)
            ledger._identities.clear()
        self.assertEqual(reached, ['restored_after_calculation'])
        self.assertEqual(candidate._wire, row['candidate_wire'].encode())


    async def test_real_inner_work_yields_and_cancellation_preserves_owned_restore_latch(self):
        following = self.fresh(); following.begin_restore()
        reached = asyncio.Event(); checks = 0
        def inner_work():
            nonlocal checks
            checks += 1
            if checks == 300: reached.set()
        work = asyncio.create_task(following.restore_page_async(self.journal.rows[:1], check=inner_work))
        observed = asyncio.create_task(reached.wait())
        try:
            await asyncio.wait({work, observed}, return_when=asyncio.FIRST_COMPLETED)
            self.assertTrue(reached.is_set()); self.assertFalse(work.done())
            work.cancel()
            with self.assertRaises(asyncio.CancelledError): await work
        finally:
            for task in (work, observed):
                if not task.done(): task.cancel()
            await asyncio.gather(work, observed, return_exceptions=True)
        self.assertIsNone(following.state); self.assertEqual(following.sequence, 0)
        self.assertEqual(following._ledger._history, [])
        self.assertTrue(following._busy); self.assertTrue(following._restoring)

    async def test_journal_raw_wire_constructor_and_safe_step_error_semantics_match(self):
        entry = self.journal.rows[0]
        rebuilt = await runtime_module.JournalEntry.from_wire_async(entry.wire)
        self.assertIs(type(rebuilt), runtime_module.JournalEntry)
        self.assertEqual(rebuilt.wire, entry.wire)
        for original in (b'{}', entry.wire+b' '):
            with self.assertRaises(Exception) as synchronous:
                runtime_module.JournalEntry(original)
            with self.assertRaises(type(synchronous.exception)):
                await runtime_module.JournalEntry.from_wire_async(original)
        for invocation in (lambda: model.bootstrap(None, None, None,
                expected_history_sha256=None, inputs=None, ledger=None),
                lambda: run_sync(model.bootstrap_steps(None, None, None,
                    expected_history_sha256=None, inputs=None, ledger=None))):
            with self.assertRaises(model.ModelError): invocation()


class CooperativeCacheCommitTests(unittest.IsolatedAsyncioTestCase):
    """Fallible cache maintenance must precede all economic publication."""
    @classmethod
    def setUpClass(cls):
        with deny_network():
            from vonneumann.market import prospective_source_v3 as source
            marks = tuple(sources.mark(index, price='100') for index in range(915))
            history = source.derive_sampled_history(sources.seal(marks))
            series = source.derive_close_series(history, expected_history_sha256=history.sha256)
            cls.artifacts = ArtifactFixture()
            cls.artifacts.originals.update({('history', history.sha256): history,
                                            ('series', series.sha256): series})
            cls.journal = journals.MemoryJournal()
            runtime = runtime_module.ProspectiveRuntime(sources.OWNER, sources.RUN,
                cls.journal, cls.artifacts)
            config = V3Config(sources.OWNER, sources.RUN, sources.MARKET,
                SourceBinding(sources.OWNER, sources.RUN, sources.MARKET, sources.PROCESS,
                              sources.PRINCIPAL, sources.PACKAGE), fixtures.fill_policy())
            candidate = runtime.prepare_bootstrap(config, history, series,
                inputs=fixtures.new_inputs((sources.END+5)*1000000, 54905000000))
            asyncio.run(runtime.submit(candidate, command_id=str(UUID(int=990000))))

    def setUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    async def assert_cache_refusal_leaves_owned_head_untouched(self, retain, exception):
        artifacts = ArtifactFixture()
        artifacts.originals = self.artifacts.originals
        artifacts.retain = retain
        following = runtime_module.ProspectiveRuntime(sources.OWNER, sources.RUN,
            self.journal, artifacts)
        following.begin_restore()
        with self.assertRaises(exception):
            await following.restore_page_async(self.journal.rows)
        self.assertIsNone(following.state)
        self.assertIsNone(following._ledger._current)
        self.assertIsNone(following._ledger._owned_current)
        self.assertIsNone(following._ledger._history_witness)
        self.assertEqual(following._ledger._history, [])
        self.assertEqual(following._ledger._identities, set())
        self.assertEqual(following._ledger._acquisition_epochs, set())
        self.assertEqual(following._ledger._accepted, {})
        self.assertEqual(following.sequence, 0)
        self.assertIsNone(following.head_sha256)
        self.assertTrue(following._busy)
        self.assertTrue(following._restoring)
        with self.assertRaises(runtime_module.RuntimePending): following._idle()

    async def test_failing_retain_leaves_all_economic_publication_untouched(self):
        calls = []
        def fail(dependencies):
            calls.append(set(dependencies))
            raise RuntimeError('owned_cache_refusal')
        await self.assert_cache_refusal_leaves_owned_head_untouched(fail, RuntimeError)
        self.assertEqual(len(calls), 1)
        self.assertEqual({kind for kind, _ in calls[0]}, {'history', 'series'})

    async def test_actual_active_recipe_reader_refuses_before_economic_publication(self):
        from tests.test_prospective_artifacts import literal_recipe
        from vonneumann.core.prospective_artifacts import SourceRecipeReader
        mark, recipe = literal_recipe(0)
        reader = SourceRecipeReader(sources.OWNER, sources.RUN,
            lambda kind, value: recipe.wire)
        concurrent = reader.resolve_steps('mark', mark.sha256)
        try:
            next(concurrent)
            self.assertTrue(reader._active)
            await self.assert_cache_refusal_leaves_owned_head_untouched(
                reader.retain, runtime_module.RuntimeRefused)
            self.assertTrue(reader._active)
        finally:
            concurrent.close()
        self.assertFalse(reader._active)
