"""Protocol18 admission, exact terminal recovery and bounded full replay."""
import asyncio
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from uuid import UUID, uuid4

from tests.security_support import deny_network
with deny_network():
    from tests.prospective_v18_support import NativeJournal, genuine_held
    from tests.test_prospective_service import WaitingFeed, EmptyArtifacts
    from tests.test_prospective_ga_v3_model import fill_policy, inputs_for_mark, subsecond_mark
    from tests.test_prospective_source_v3 import OWNER, RUN, MARKET, START, mark
    from vonneumann.core.prospective_capacity import NORMAL_LIMIT_BYTES, MAX_ITERATION_BYTES, TERMINAL_RESERVE_BYTES
    from vonneumann.core.prospective_recovery import RecoveryPolicy
    from vonneumann.core.prospective_runtime import ProspectiveRuntime, RuntimeRefused, RuntimePending, JournalClosing
    from vonneumann.core.prospective_terminal import prepare_rescue, TerminalBundle
    from vonneumann.research.prospective_ga_v3_policy import V3Config
    from vonneumann.server.prospective_service import (ProspectivePaperService, SourceBatch,
        FINITE_START_MIN_US, FINITE_START_MAX_US, StartWindowRefused)
    from vonneumann.server.prospective_source_feed import ProspectiveSourceFeed
    from vonneumann.market import prospective_source_v3 as source


class V18WarmupTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        guard = deny_network(); guard.__enter__(); self.addCleanup(guard.__exit__, None, None, None)
        self.journal, self.feed = NativeJournal(), WaitingFeed()
        self.config = V3Config(OWNER, RUN, MARKET, self.feed.current_binding, fill_policy())

    def service(self, **kwargs):
        service = ProspectivePaperService(self.journal, self.feed, self.config,
            artifacts=kwargs.pop('artifacts', EmptyArtifacts()), **kwargs)
        self.addAsyncCleanup(service.close)
        return service

    async def test_idle_status_ages_without_journal_reads_and_start_rechecks_database(self):
        service = self.service()
        await service.wait_ready()
        at = service._head_sample_started_ns
        self.assertTrue((await service.status(OWNER))['operational']['can_start'])
        with patch.object(self.journal, 'head', side_effect=AssertionError('status dispatched a native call')), \
                patch('vonneumann.server.prospective_service.time.monotonic_ns', return_value=at + 47 * 3600 * 10**9):
            status = (await service.status(OWNER))['operational']
            self.assertEqual(status['credential_seconds_remaining'], 3600)
            self.assertTrue(status['start_window_blocked'])
            self.assertFalse(status['can_start'])
        self.journal.now_us = self.journal.expiry_us - 3600 * 10**6
        with self.assertRaises(StartWindowRefused):
            await service.start(OWNER, str(uuid4()))
        self.assertTrue((await service.status(OWNER))['operational']['start_window_blocked'])
        self.assertEqual((self.journal.controls, self.feed.calls), ([], 0))

    async def test_expired_unconfirmed_owner_stop_remains_pending_for_an_operator(self):
        service = self.service()
        await service.wait_ready()
        request = str(uuid4())
        async def lost(request_id, action):
            self.assertEqual((request_id, action), (request, 'stop'))
            raise TimeoutError()
        self.journal.control = lost
        with self.assertRaises(RuntimePending):
            await service.stop(OWNER, request)
        at = service._head_sample_started_ns
        with patch('vonneumann.server.prospective_service.time.monotonic_ns', return_value=at + 48 * 3600 * 10**9):
            status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'pending')
        self.assertTrue(status['requires_reconciliation'])
        self.assertTrue(status['operational']['recovery']['operator_required'])
        self.assertEqual(status['operational']['credential_seconds_remaining'], 0)
        self.assertFalse(status['operational']['can_start'])
        self.assertFalse(status['operational']['terminal'])
        self.assertEqual(self.journal.controls, [])

    async def test_finite_window_exact_db_bounds_and_no_duplicate_on_original_readback(self):
        self.assertEqual((FINITE_START_MIN_US, FINITE_START_MAX_US), (59_580_000_000, 604_800_000_000))
        service = self.service()
        await service.wait_ready()
        for remaining in (FINITE_START_MIN_US-1, FINITE_START_MAX_US+1):
            self.journal.expiry_us = self.journal.now_us + remaining
            with self.assertRaises(StartWindowRefused):
                await service.start(OWNER, str(uuid4()))
            self.assertEqual((self.journal.controls, self.feed.calls), ([], 0))
        self.journal.expiry_us = self.journal.now_us + FINITE_START_MIN_US
        original = str(uuid4())
        await service.start(OWNER, original)
        await asyncio.wait_for(self.feed.entered.wait(), 2)
        self.journal.now_us += 1
        self.assertEqual((await service.start(OWNER, original))['last_request_id'], original)
        with self.assertRaises(StartWindowRefused):
            await service.start(OWNER, str(uuid4()))
        self.assertEqual(len(self.journal.controls), 1)
        await service.stop(OWNER, str(uuid4()))
        self.feed.release.set()
        await service._task
        self.assertEqual([c['action'] for c in self.journal.controls], ['start','stop'])
        self.assertFalse((await service.status(OWNER))['operational']['can_start'])

    async def test_normal_preseed_stop_resumes_but_capacity_head0_stop_is_permanent(self):
        service = self.service()
        await service.start(OWNER, str(uuid4()))
        await asyncio.wait_for(self.feed.entered.wait(), 2)
        await service.stop(OWNER, str(uuid4()))
        self.feed.release.set(); await service._task
        status = await service.status(OWNER)
        self.assertFalse(status['operational']['terminal'])
        self.assertTrue(status['operational']['can_start'])
        self.feed.entered.clear(); self.feed.release.clear()
        await service.start(OWNER, str(uuid4()))
        await asyncio.wait_for(self.feed.entered.wait(), 2)
        self.assertEqual(self.feed.calls, 2)
        await service.stop(OWNER, str(uuid4()))
        self.feed.release.set(); await service._task
        self.assertIsNone(self.journal.closing)

        journal, feed = NativeJournal(), WaitingFeed()
        journal.accounted = NORMAL_LIMIT_BYTES - MAX_ITERATION_BYTES + 1
        service = ProspectivePaperService(journal, feed, self.config, artifacts=EmptyArtifacts())
        self.addAsyncCleanup(service.close)
        await service.start(OWNER, str(uuid4()))
        await service.wait_ready(); await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertTrue(status['operational']['terminal'])
        self.assertFalse(status['operational']['can_start'])
        self.assertEqual(status['operational']['close_reason'], 'capacity')
        self.assertEqual(feed.calls, 0)
        self.assertEqual(journal.rows, [])
        with self.assertRaisesRegex(RuntimeRefused, 'terminal_run_requires_new_run'):
            await service.start(OWNER, str(uuid4()))

    async def test_native_credential_margin_closes_before_provider_io_without_extending_expiry(self):
        self.journal.expiry_us = self.journal.now_us + 120_000_000
        original_expiry = self.journal.expiry_us
        service = self.service()
        await service.wait_ready(); await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertEqual(status['operational']['close_reason'], 'credential_deadline')
        self.assertFalse(status['operational']['can_start'])
        self.assertEqual(self.feed.calls, 0)
        self.assertEqual(self.journal.expiry_us, original_expiry)

    async def test_recovery_admission_byte_boundary_allows_equality_and_closes_one_above(self):
        policy = RecoveryPolicy()
        threshold = policy.max_bytes - MAX_ITERATION_BYTES - TERMINAL_RESERVE_BYTES
        self.assertEqual(threshold, 102_232_064)
        for accounted in (102_232_063, 102_232_064, 102_232_065):
            with self.subTest(accounted=accounted):
                self.journal, self.feed = NativeJournal(), WaitingFeed()
                self.journal.accounted = accounted
                service = self.service()
                # Exercise the native-header preflight directly: Start itself
                # adds a control row and would move the exact byte boundary.
                self.assertEqual(await service._admit_collection(), accounted <= threshold)
                self.assertEqual(self.feed.calls, 0)
                self.assertEqual(self.journal.rows, [])
                self.assertEqual(self.journal.calls['scan'], 0)
                if accounted <= threshold:
                    self.assertIsNone(self.journal.closing)
                    self.assertEqual(self.journal.controls, [])
                else:
                    self.assertEqual(self.journal.closing['reason'], 'recovery')
                    self.assertEqual(self.journal.calls['begin'], 1)
                    self.assertEqual([row['action'] for row in self.journal.controls], ['stop'])

    async def test_recovery_admission_entry_boundary_allows_equality_and_closes_one_above(self):
        self.assertEqual(RecoveryPolicy().max_entries - 4, 1020)
        for sequence in (1019, 1020, 1021):
            with self.subTest(sequence=sequence):
                self.journal, self.feed = NativeJournal(), WaitingFeed()
                original_head = await self.journal.head()
                # This is a header-only admission test, not a model-prefix
                # replay. No fake economic originals or large wires are made.
                async def entry_count_head(sequence=sequence, original=original_head):
                    return {**original, 'sequence': sequence, 'sha256': 'a' * 64}
                self.journal.head = entry_count_head
                service = self.service()
                self.assertEqual(await service._admit_collection(), sequence <= 1020)
                self.assertEqual(self.feed.calls, 0)
                self.assertEqual(self.journal.rows, [])
                self.assertEqual(self.journal.calls['scan'], 0)
                if sequence <= 1020:
                    self.assertIsNone(self.journal.closing)
                    self.assertEqual(self.journal.controls, [])
                else:
                    self.assertEqual(self.journal.closing['reason'], 'recovery')
                    self.assertEqual(self.journal.calls['begin'], 1)
                    self.assertEqual([row['action'] for row in self.journal.controls], ['stop'])

    async def test_recovery_admission_repeat_preserves_original_stop_without_new_writes(self):
        self.journal.accounted = 102_232_065
        service = self.service()
        await service.start(OWNER, str(uuid4()))
        await service.wait_ready()
        await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertEqual(status['operational']['close_reason'], 'recovery')
        self.assertTrue(status['operational']['terminal'])
        self.assertFalse(status['operational']['can_start'])
        original = await self.journal.get_closing()
        self.assertEqual(original['phase'], 'applied')
        before = (deepcopy(self.journal.controls), self.journal.accounted,
            deepcopy(self.journal.calls), original)
        for _ in range(2):
            self.assertFalse(await service._admit_collection())
            self.assertEqual(service._closing_intent_id, original['request_id'])
        self.assertEqual((self.journal.controls, self.journal.accounted,
            self.journal.calls, await self.journal.get_closing()), before)
        self.assertEqual(self.journal.calls['begin'], 1)
        self.assertEqual(len([row for row in self.journal.controls if row['action'] == 'stop']), 1)
        self.assertEqual(self.feed.calls, 0)
        self.assertEqual(self.journal.rows, [])

    async def test_recovery_admission_preserves_native_capacity_and_credential_precedence(self):
        for capacity, expires, existing, expected in (
                (True, False, False, 'capacity'),
                (False, True, False, 'credential_deadline'),
                (True, True, False, 'credential_deadline'),
                (True, True, True, 'history_gap')):
            with self.subTest(capacity=capacity, expires=expires, existing=existing):
                self.journal, self.feed = NativeJournal(), WaitingFeed()
                self.journal.accounted = (NORMAL_LIMIT_BYTES - MAX_ITERATION_BYTES + 1
                    if capacity else 102_232_065)
                if expires:
                    self.journal.expiry_us = self.journal.now_us + (RecoveryPolicy().max_seconds + 120) * 1_000_000 - 1
                prior = None
                if existing:
                    prior = await self.journal.begin_close(str(uuid4()), 'history_gap')
                service = self.service()
                self.assertFalse(await service._admit_collection())
                original = await self.journal.get_closing()
                self.assertEqual(original['reason'], expected)
                if prior is not None:
                    self.assertEqual(original, prior)
                self.assertEqual(self.journal.calls['begin'], 1)
                self.assertEqual([row['action'] for row in self.journal.controls], ['stop'])
                self.assertEqual(self.feed.calls, 0)
                self.assertEqual(self.journal.rows, [])
                self.assertEqual(self.journal.calls['scan'], 0)

    async def test_unknown_or_malformed_native_header_cannot_launch_provider(self):
        original = self.journal.head
        async def wrong(): return {**await original(), 'protocol': 17}
        self.journal.head = wrong
        service = self.service()
        await service.initialize(); await service._recovery_task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'failed')
        self.assertIsNone(status['projection'])
        self.assertFalse(self.feed.restored)
        self.assertEqual(self.feed.calls, 0)

    async def test_elapsed_recovery_bound_is_durable_closing_with_no_partial_projection(self):
        logical = [0]
        class SlowRestore:
            reader = staticmethod(lambda *args: None)
            async def restore(self): logical[0] = 2
        service = self.service(artifacts=SlowRestore(), recovery_policy=RecoveryPolicy(max_seconds=1),
            monotonic=lambda: logical[0])
        await service.initialize(); await service._recovery_task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'pending')
        self.assertIsNone(status['projection'])
        self.assertEqual(status['operational']['close_reason'], 'recovery')
        self.assertEqual(status['operational']['recovery']['limit_reason'], 'recovery_time_limit')
        self.assertTrue(status['operational']['recovery']['operator_required'])
        self.assertEqual(self.feed.calls, 0)
        self.assertEqual(self.journal.rows, [])

    async def test_unknown_closing_original_cannot_be_erased_by_resumable_warmup_stop(self):
        service = self.service()
        attempts = []
        async def failed_begin(request_id, reason):
            attempts.append((request_id, reason))
            raise TimeoutError()
        async def failed_sample():
            raise ValueError('fixed fixture failure')
        self.journal.begin_close = failed_begin
        self.feed.next_observation = failed_sample
        await service.wait_ready()
        await service.start(OWNER, str(uuid4())); await service._task
        original = service._closing_intent_id
        self.assertIsNotNone(original)
        self.assertEqual(attempts, [(original, 'recovery')])
        with self.assertRaisesRegex(RuntimePending, 'original_control_unresolved'):
            await service.stop(OWNER, str(uuid4()))
        self.assertEqual((await service.status(OWNER))['phase'], 'pending')
        self.assertFalse((await service.status(OWNER))['operational']['can_start'])
        self.assertEqual(len(self.journal.controls), 1)
        with self.assertRaisesRegex(RuntimePending, 'paper_service_unavailable'):
            await service.start(OWNER, str(uuid4()))
        self.assertEqual(service._closing_intent_id, original)
        self.assertEqual(attempts, [(original, 'recovery')])
        self.assertEqual(len(self.journal.controls), 1)

    async def test_known_native_closing_race_during_start_finishes_existing_original(self):
        service = self.service(); await service.wait_ready()
        stop_id = str(uuid4())
        async def race(request_id, action):
            await self.journal.begin_close(stop_id, 'capacity')
            raise JournalClosing('native_closing_committed')
        self.journal.control = race
        start_id = str(uuid4())
        with self.assertRaisesRegex(RuntimeRefused, 'terminal_run_requires_new_run'):
            await service.start(OWNER, start_id)
        await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertEqual(status['last_request_id'], stop_id)
        self.assertEqual(status['operational']['close_reason'], 'capacity')
        self.assertEqual([row['request_id'] for row in self.journal.controls], [stop_id])
        self.assertEqual((self.journal.calls['begin'], self.journal.calls['apply']), (1, 1))
        self.assertEqual(self.feed.calls, 0)

    async def test_shutdown_cancels_only_owned_provider_wait_without_permanent_stop(self):
        service = self.service(); await service.wait_ready()
        await service.start(OWNER, str(uuid4()))
        await asyncio.wait_for(self.feed.entered.wait(), 2)
        await asyncio.wait_for(service.close(), 1)
        self.assertTrue(service._task.done())
        self.assertTrue(self.feed.closed)
        self.assertTrue(self.journal.closed)
        self.assertIsNone(self.journal.closing)
        self.assertEqual([row['action'] for row in self.journal.controls], ['start'])
        self.assertEqual(self.journal.calls['begin'], 0)
        with self.assertRaisesRegex(RuntimePending, 'paper_service_unavailable'):
            await service.start(OWNER, str(uuid4()))


class V18SeededServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = deny_network(); guard.__enter__(); self.addCleanup(guard.__exit__, None, None, None)
        self.fixture = await genuine_held()
        self.journal, self.feed = NativeJournal(self.fixture['entries']), WaitingFeed()
        before = self.fixture['last_observation'].to_dict()
        self.fresh = subsecond_mark(self.fixture['last_observation'], delta=30_000_000,
            identity=3_000_000, sequence=int(before['reference']['ingest_sequence'])+1,
            price=before['price_decimal'], block=int(before['block_ref'])+1,
            source_second=int(before['estimated_source_second'])+30)
        self.artifact_map = {**self.fixture['artifacts'], ('mark', self.fresh.sha256): self.fresh}
        self.reader = lambda kind, digest: self.artifact_map[kind, digest]
        class Ready:
            async def restore(self): pass
        self.artifacts = Ready(); self.artifacts.reader = self.reader
        self.config = self.fixture['config']
        self.original_positions = self.fixture['runtime'].state.to_dict()['positions']
        rescue = prepare_rescue(self.fixture['runtime'], inputs_for_mark(self.fresh,
            serial=1100, generation=1, offset=1_000_000))
        self.journal.rescue = {'head_sequence': len(self.journal.rows),
            'head_sha256': self.journal.rows[-1].sha256, 'wire': rescue.wire, 'sha256': rescue.sha256}
        self.journal.accounted += len(rescue.wire) + 512

    async def service(self, *, restored=False, **kwargs):
        service = ProspectivePaperService(self.journal, self.feed, self.config,
            artifacts=self.artifacts, clock=lambda binding: inputs_for_mark(self.fresh,
                serial=1000, generation=1, offset=1_000_000).clock, **kwargs)
        self.addAsyncCleanup(service.close)
        if restored:
            original = self.fixture['runtime']
            service.runtime._ledger = deepcopy(original._ledger)
            service.runtime._state = original.state
            service.runtime._sequence, service.runtime._head_sha256 = original.sequence, original.head_sha256
            service._initialized = True
            service._recovery_task = asyncio.create_task(asyncio.sleep(0))
            await service._recovery_task
        return service

    async def test_full_seeded_restart_verifies_prefix_then_stop_retains_positions(self):
        await self.journal.control(str(uuid4()), 'start')
        service = await self.service()
        await service.wait_ready()
        await asyncio.wait_for(self.feed.entered.wait(), 2)
        self.assertEqual(service.runtime.state.to_dict(), self.fixture['runtime'].state.to_dict())
        await service.stop(OWNER, str(uuid4()))
        self.feed.release.set(); await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)
        self.assertEqual(self.journal.calls['prepare'], 1)
        self.assertEqual(self.journal.calls['apply'], 1)

    async def test_new_process_closes_with_exact_old_binding_rescue_and_no_new_clock(self):
        service = await self.service(restored=True)
        old_rescue = self.journal.rescue['wire']
        self.feed.current_binding = replace(self.feed.current_binding,
            acquisition_epoch=str(uuid4()))
        def forbidden_clock(binding):
            raise AssertionError('closing must not invent a new Stop clock')
        service._clock = forbidden_clock
        await service.stop(OWNER, str(uuid4())); await service._task
        self.assertEqual((await service.status(OWNER))['phase'], 'stopped')
        self.assertEqual(self.journal.rows[-1].wire, old_rescue)
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)
        self.assertEqual(service.runtime.state.to_dict()['source']['current_binding'],
            self.fixture['runtime'].state.to_dict()['source']['current_binding'])

    async def test_unknown_bootstrap_stop_fences_head0_before_permanent_exclusion(self):
        self.journal.rows.clear(); self.journal.by_id.clear()
        self.journal.rescue, self.journal.accounted = None, 512
        service = await self.service(restored=True)
        original = self.fixture['entries'][0]
        accepted = ProspectiveRuntime(OWNER, RUN, self.journal, self.reader)
        accepted.restore([original])
        rescue = prepare_rescue(accepted, inputs_for_mark(self.fresh,
            serial=1200, generation=1, offset=1_000_000))
        service.runtime = ProspectiveRuntime(OWNER, RUN, self.journal, self.reader)
        service.runtime._pending, service.runtime._pending_rescue = original, rescue
        await service.stop(OWNER, str(uuid4())); await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertTrue(status['operational']['terminal'])
        self.assertFalse(status['operational']['can_start'])
        self.assertFalse(service.runtime.pending)
        self.assertIsNone(service.runtime._pending_rescue)
        self.assertIsNone(service.runtime.state)
        self.assertEqual(self.journal.rows, [])
        self.assertEqual(self.journal.closing['frozen_sequence'], 0)
        self.assertEqual((self.journal.calls['begin'], self.journal.calls['apply']), (1, 1))

    async def test_real_missing_history_minute_closes_before_another_economic_sample(self):
        service = await self.service(restored=True)
        history = self.reader('history', service.runtime.state.to_dict()['source']['history_sha256'])
        end = int(history.to_dict()['range']['end']) + source.BAR_SECONDS
        first = (end - 2 * source.BAR_SECONDS - START) // 60
        # Twenty-nine actual public-parser originals, with exactly one minute
        # absent in the next required thirty-minute overlap window.
        gap = SimpleNamespace(_history=history,
            _marks=[mark(index) for index in range(first, first+30) if index != first+20],
            _history_gap=False, _mark_clocks={}, _recovery_budget=None)
        gap._restore_check = lambda **charge: ProspectiveSourceFeed._restore_check(gap, **charge)
        gap._mark_clock = lambda item: ProspectiveSourceFeed._mark_clock(gap, item)
        self.assertEqual(await ProspectiveSourceFeed._history_update(gap,
            end*1_000_000 + source.COMPLETION_MARGIN_US), (None, None))
        self.assertTrue(gap._history_gap)
        async def observation():
            self.feed.calls += 1
            return SourceBatch(self.fresh)
        self.feed.next_observation = observation
        self.feed.status = lambda: {'history_gap': gap._history_gap, 'observed_minutes': 29, 'required_minutes': 915}
        count = len(self.journal.rows)
        await service.start(OWNER, str(uuid4())); await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertEqual(status['operational']['close_reason'], 'history_gap')
        self.assertFalse(status['operational']['can_start'])
        self.assertEqual([entry.to_dict()['witness']['kind'] for entry in self.journal.rows[count:]], ['control'])
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)
        self.assertTrue(all(not item['selection_eligible'] for item in service.runtime.history[-1]['assessments']))

    async def test_unavailable_after_state_rescue_never_dispatches_candidate_and_closes_prior_head(self):
        service = await self.service(restored=True)
        async def observation(): return SourceBatch(self.fresh)
        self.feed.next_observation = observation
        original_stop = self.journal.rescue['wire']
        count = len(self.journal.rows)
        with patch('vonneumann.server.prospective_service.prepare_rescue',
                side_effect=RuntimeRefused('terminal_candidate_unavailable')):
            await service.start(OWNER, str(uuid4())); await service._task
        self.assertEqual([entry.to_dict()['witness']['kind'] for entry in self.journal.rows[count:]], ['control'])
        self.assertEqual(self.journal.rows[-1].wire, original_stop)
        self.assertFalse(service.runtime.pending)
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)

    async def test_both_phases_replace_only_derived_rescue_then_stop_uses_final_exact_original(self):
        service = await self.service(restored=True, interval=5, sleep=lambda _: asyncio.sleep(0))
        entered, release = asyncio.Event(), asyncio.Event()
        calls = []
        async def observation():
            calls.append(1)
            if len(calls) == 1:
                return SourceBatch(self.fresh)
            entered.set(); await release.wait()
            return SourceBatch(self.fresh)
        self.feed.next_observation = observation
        count = len(self.journal.rows)
        await service.start(OWNER, str(uuid4()))
        await asyncio.wait_for(entered.wait(), 10)
        accepted = list(self.journal.rows[count:])
        self.assertEqual([row.to_dict()['witness']['kind'] for row in accepted], ['protective', 'decision'])
        cached = await self.journal.get_rescue()
        self.assertEqual(cached['head_sha256'], accepted[-1].sha256)
        self.assertEqual(self.journal.rescue_hashes[accepted[-1].to_dict()['command_id']], cached['sha256'])
        self.assertEqual(len(self.journal.rescue_hashes), 2)
        self.assertEqual(self.journal.accounted,
            512 + sum(len(row.wire)+512 for row in self.journal.rows)
            + len(cached['wire'])+512 + len(self.journal.controls)*512)
        await service.stop(OWNER, str(uuid4())); release.set(); await service._task
        self.assertEqual(self.journal.rows[-1].wire, cached['wire'])
        self.assertEqual(self.journal.rows[count:count+2], accepted)
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)

    async def test_unknown_append_ack_is_reconciled_once_then_terminal_original_survives_lost_replies(self):
        service = await self.service(restored=True)
        async def observation(): return SourceBatch(self.fresh)
        self.feed.next_observation = observation
        original = self.journal.append
        attempts = []
        async def lose(entry, **kwargs):
            attempts.append(entry.wire)
            result = await original(entry, **kwargs)
            if len(attempts) == 1: raise TimeoutError()
            return result
        self.journal.append = lose
        self.journal.lose_prepare = self.journal.lose_apply = True
        count = len(self.journal.rows)
        await service.start(OWNER, str(uuid4())); await service._task
        self.assertEqual((await service.status(OWNER))['phase'], 'stopped')
        self.assertEqual(len(attempts), 1)
        self.assertFalse(service.runtime.pending)
        self.assertEqual([entry.to_dict()['witness']['kind'] for entry in self.journal.rows[count:]], ['protective', 'control'])
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)
        self.assertEqual(self.journal.calls['prepare'], 1)
        self.assertEqual(self.journal.calls['apply'], 1)

    async def test_unobserved_terminal_apply_keeps_same_original_and_never_generates_another(self):
        service = await self.service(restored=True)
        self.journal.drop_apply = True
        await service.stop(OWNER, str(uuid4())); await service._task
        first = await self.journal.get_closing()
        self.assertEqual((await service.status(OWNER))['phase'], 'pending')
        await service.stop(OWNER, str(uuid4())); await service._task
        second = await self.journal.get_closing()
        self.assertEqual(first['bundle_wire'], second['bundle_wire'])
        self.assertEqual((self.journal.calls['prepare'], self.journal.calls['apply']), (1, 1))
        self.assertEqual(len(self.journal.rows), len(self.fixture['entries']))
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)

    async def test_applied_head_requires_exact_terminal_original_get_before_state_publication(self):
        # Ordinary storage/readback fault adapters: this does NOT claim an
        # induced PostgreSQL trigger failure or privileged native exploit.
        for fault in ('missing', 'different_original', 'unavailable', 'cancelled'):
            with self.subTest(fault=fault):
                self.journal = NativeJournal(self.fixture['entries'])
                rescue = prepare_rescue(self.fixture['runtime'], inputs_for_mark(self.fresh,
                    serial=1500, generation=1, offset=1_000_000))
                self.journal.rescue = {'head_sequence': len(self.journal.rows),
                    'head_sha256': self.journal.rows[-1].sha256,'wire':rescue.wire,'sha256':rescue.sha256}
                self.journal.accounted += len(rescue.wire)+512
                service = await self.service(restored=True)
                before_state, before_sequence = service.runtime.state, service.runtime.sequence
                original_get = self.journal.get
                async def faulty_get(command, mode=fault):
                    record = self.journal.closing
                    if record is not None and record['phase'] == 'applied':
                        expected = TerminalBundle(record['bundle_wire']).entries[-1]
                        if command == expected.to_dict()['command_id']:
                            if mode == 'missing': return None
                            if mode == 'different_original': return self.fixture['entries'][0]
                            if mode == 'cancelled': raise asyncio.CancelledError()
                            raise TimeoutError()
                    return await original_get(command)
                self.journal.get = faulty_get
                request = str(uuid4())
                await service.stop(OWNER, request); await service._task
                status = await service.status(OWNER)
                self.assertEqual(status['phase'], 'pending')
                self.assertTrue(status['requires_reconciliation'])
                self.assertIs(service.runtime.state, before_state)
                self.assertEqual(service.runtime.sequence, before_sequence)
                original = await self.journal.get_closing()
                self.assertEqual(original['request_id'], request)
                self.assertEqual((self.journal.calls['prepare'],self.journal.calls['apply']), (1,1))
                self.assertIsNone(service._automatic_close_id)
                self.assertEqual(len(self.journal.controls),1)
                self.journal.get = original_get
                await service.stop(OWNER, request); await service._task
                self.assertEqual((await service.status(OWNER))['phase'],'stopped')
                self.assertEqual((self.journal.calls['prepare'],self.journal.calls['apply']), (1,1))
                self.assertEqual((await self.journal.get_closing())['bundle_wire'], original['bundle_wire'])
                self.assertIsNone(service._automatic_close_id)
                self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)

    async def test_repeated_empty_original_scan_cannot_publish_an_ahead_applied_head(self):
        service = await self.service(restored=True)
        original_apply, actual_head = self.journal.apply_terminal, self.journal.head
        phantom = {}
        async def head():
            return phantom if phantom else await actual_head()
        async def applied_without_original(request,digest):
            result = await original_apply(request,digest)
            phantom.update(await actual_head())
            missing = self.journal.rows.pop()
            self.journal.by_id.pop(missing.to_dict()['command_id'])
            return result
        self.journal.apply_terminal, self.journal.head = applied_without_original, head
        before_state, before_sequence = service.runtime.state, service.runtime.sequence
        request = str(uuid4())
        await service.stop(OWNER,request); await service._task
        self.assertEqual((await service.status(OWNER))['phase'],'pending')
        self.assertIs(service.runtime.state,before_state)
        original = await self.journal.get_closing()
        scans = self.journal.calls['scan']
        await service.stop(OWNER,request); await service._task
        self.assertEqual((await service.status(OWNER))['phase'],'pending')
        self.assertIs(service.runtime.state,before_state)
        self.assertEqual(service.runtime.sequence,before_sequence)
        self.assertLessEqual(self.journal.calls['scan']-scans, 4)
        self.assertEqual((self.journal.calls['prepare'],self.journal.calls['apply']), (1,1))
        self.assertEqual((await self.journal.get_closing())['bundle_wire'], original['bundle_wire'])
        self.assertIsNone(service._automatic_close_id)

    async def test_recovery_page_limit_stops_reads_and_hides_verified_but_incomplete_prefix(self):
        original = self.journal.scan
        async def one(after_sequence=0, limit=25): return await original(after_sequence, 1)
        self.journal.scan = one
        service = await self.service(recovery_policy=RecoveryPolicy(max_pages=1))
        await service.initialize(); await service._recovery_task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'pending')
        self.assertIsNone(status['projection'])
        self.assertEqual(status['recovery_sequence'], 1)
        self.assertEqual(status['operational']['recovery']['limit_reason'], 'recovery_page_limit')
        self.assertTrue(status['operational']['recovery']['operator_required'])
        self.assertEqual(self.journal.calls['scan'], 2)
        self.assertEqual(self.journal.closing['reason'], 'recovery')
        self.assertEqual(self.feed.calls, 0)
        await service.stop(OWNER, str(uuid4()))
        following = await service.status(OWNER)
        self.assertEqual(following['phase'], 'pending')
        self.assertTrue(following['operational']['recovery']['operator_required'])
        self.assertIsNone(following['projection'])

    async def test_remote_advanced_head_requires_native_source_provenance_before_state_replacement(self):
        service = await self.service(restored=True)
        original_state, original_sequence = service.runtime.state.to_dict(), service.runtime.sequence
        request = str(uuid4())
        record = await self.journal.begin_close(request, 'owner_stop')
        from vonneumann.core.prospective_terminal import terminal_from_rescue
        from vonneumann.core.prospective_runtime import JournalEntry
        bundle = terminal_from_rescue(service.runtime, request, JournalEntry(self.journal.rescue['wire']))
        await self.journal.prepare_terminal(request, bundle.wire, bundle.sha256)
        await self.journal.apply_terminal(request, bundle.sha256)
        calls = []
        async def tampered_native_receipt():
            calls.append(1)
            raise RuntimeRefused('invalid_native_source_original')
        self.feed.verify_provenance = tampered_native_receipt
        with self.assertRaisesRegex(RuntimeRefused, 'invalid_native_source_original'):
            await service._refresh_native_prefix()
        self.assertEqual(calls, [1])
        self.assertEqual(service.runtime.sequence, original_sequence)
        self.assertEqual(service.runtime.state.to_dict(), original_state)
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)

    async def test_fenced_remote_history_advance_does_not_acknowledge_unknown_live_publication(self):
        service = await self.service(restored=True)
        partial = ProspectiveRuntime(OWNER, RUN, self.journal, self.reader)
        partial.restore(self.fixture['entries'][:1])
        first_history = partial.state.to_dict()['source']['history_sha256']
        service.runtime = partial
        calls = []
        async def verified_native_originals(): calls.append('verified')
        self.feed.verify_provenance = verified_native_originals
        def original_feed_ack(digest):
            self.assertEqual(digest, first_history, 'original live feed knows only its old publication')
            calls.append('ack')
        self.feed.set_consumed_history_sha256 = original_feed_ack
        request = str(uuid4())
        await self.journal.begin_close(request, 'owner_stop')
        await service._refresh_native_prefix()
        self.assertEqual(calls, ['verified'])
        self.assertNotEqual(service.runtime.state.to_dict()['source']['history_sha256'], first_history)
        self.assertEqual(service.runtime.state.to_dict(), self.fixture['runtime'].state.to_dict())
        await service._stop_native_model()
        self.assertEqual((await service.status(OWNER))['phase'], 'stopped')
        self.assertEqual(calls, ['verified'])
        self.assertEqual(service.runtime.state.to_dict()['positions'], self.original_positions)


class V18RiskServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_genuine_risk_trip_closes_with_positions_and_aborted_assessments_retained(self):
        guard = deny_network(); guard.__enter__(); self.addCleanup(guard.__exit__, None, None, None)
        from tools.measure_prospective_capacity import genuine_held_prefix
        fixture = await genuine_held_prefix(native_uuid4=True, account_loss_bps='49')
        original = fixture['runtime']; before = original.state.to_dict()
        self.assertEqual(len(before['positions']), 8)
        ref = fixture['last_observation'].to_dict()
        price = str(Decimal(before['positions'][0]['entry']['reference_price']) * Decimal('0.975'))
        adverse = subsecond_mark(fixture['last_observation'], delta=30_000_000,
            identity=4_000_000, sequence=int(ref['reference']['ingest_sequence'])+1,
            price=price, block=int(ref['block_ref'])+1,
            source_second=int(ref['estimated_source_second'])+30)
        artifacts = {**fixture['artifacts'], ('mark', adverse.sha256): adverse}
        class Ready:
            reader = staticmethod(lambda kind, digest: artifacts[kind, digest])
            async def restore(self): pass
        journal, feed = NativeJournal(fixture['entries']), WaitingFeed()
        service = ProspectivePaperService(journal, feed, fixture['config'], artifacts=Ready(),
            clock=lambda binding: inputs_for_mark(adverse, serial=1300, generation=1, offset=1_000_000).clock)
        self.addAsyncCleanup(service.close)
        service.runtime._ledger = deepcopy(original._ledger)
        service.runtime._state = original.state
        service.runtime._sequence, service.runtime._head_sha256 = original.sequence, original.head_sha256
        service._initialized = True
        service._recovery_task = asyncio.create_task(asyncio.sleep(0)); await service._recovery_task
        rescue = prepare_rescue(original, inputs_for_mark(adverse, serial=1301, generation=1, offset=1_000_000))
        journal.rescue = {'head_sequence': original.sequence, 'head_sha256': original.head_sha256,
            'wire': rescue.wire, 'sha256': rescue.sha256}
        journal.accounted += len(rescue.wire)+512
        samples = []
        async def observation():
            samples.append(1)
            if len(samples) > 1:
                raise AssertionError('provider collection continued after risk halt')
            return SourceBatch(adverse)
        feed.next_observation = observation
        count = len(journal.rows)
        await service.start(OWNER, str(uuid4())); await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertEqual(status['operational']['close_reason'], 'risk_halt')
        self.assertFalse(status['operational']['can_start'])
        self.assertEqual(len(samples), 1)
        self.assertEqual([row.to_dict()['witness']['kind'] for row in journal.rows[count:]], ['protective', 'control'])
        after = service.runtime.state.to_dict()
        self.assertTrue(after['engine']['lifecycle']['risk']['active'])
        self.assertIsNotNone(after['engine']['lifecycle']['risk']['trip_id'])
        self.assertEqual(after['positions'], before['positions'])
        self.assertEqual(after['accounts'], before['accounts'])
        self.assertEqual(after['reserve'], before['reserve'])
        assessments = service.runtime.history[-2]['assessments']
        self.assertEqual(len(assessments), 8)
        self.assertTrue(all(not row['selection_eligible'] and row['fitness_float64'] is None
            and row['roi_float64'] is None for row in assessments))

        # Replay the durable prefix at a process crash immediately AFTER the
        # risk entry and its atomic rescue, BEFORE any closing control. A new
        # acquisition epoch must close from that original before provider I/O
        # or an epoch rollover, preserving the original conditional Stop clock.
        restarted_journal = NativeJournal(journal.rows[:-1])
        restarted_journal.controls = [dict(journal.controls[0])]
        restarted_journal.rescue = dict(journal.rescue)
        restarted_journal.accounted += 512 + len(journal.rescue['wire'])+512
        restarted_feed = WaitingFeed()
        restarted_feed.current_binding = replace(restarted_feed.current_binding,
            acquisition_epoch=str(uuid4()))
        def no_new_clock(binding):
            raise AssertionError('persisted risk halt must use the old exact Stop')
        restarted = ProspectivePaperService(restarted_journal, restarted_feed,
            fixture['config'], artifacts=Ready(), clock=no_new_clock)
        self.addAsyncCleanup(restarted.close)
        await restarted.wait_ready(); await restarted._task
        restart_status = await restarted.status(OWNER)
        self.assertEqual(restart_status['phase'], 'stopped')
        self.assertEqual(restart_status['operational']['close_reason'], 'risk_halt')
        self.assertEqual(restarted_feed.calls, 0)
        self.assertEqual(restarted_journal.rows[-1].wire, journal.rows[-1].wire)
        self.assertEqual(restarted.runtime.state.to_dict(), service.runtime.state.to_dict())
        self.assertEqual(restarted.runtime.history, service.runtime.history)


if __name__ == '__main__':
    unittest.main()
