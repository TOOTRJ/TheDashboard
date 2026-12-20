"""Owner Stop, shutdown and cumulative-budget expiry inside genuine replay."""
import asyncio
import base64
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from tests.security_support import deny_network
with deny_network():
    from tests.prospective_v18_support import NativeJournal, genuine_held
    from tests.test_prospective_service import WaitingFeed
    from tests.test_prospective_ga_v3_model import inputs_for_mark, subsecond_mark
    from tests.test_prospective_source_v3 import OWNER
    from vonneumann.core import cooperative_work
    from vonneumann.core.prospective_recovery import RecoveryBudget, RecoveryLimit, RecoveryPolicy
    from vonneumann.core.prospective_terminal import prepare_rescue
    from vonneumann.db.prospective_journal import MAX_REPLY, ProspectiveSQLJournal
    from vonneumann.server.prospective_service import ProspectivePaperService


class CooperativeServiceRecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)
        self.fixture = await genuine_held()
        self.original_count = len(self.fixture['entries'])
        self.journal = NativeJournal(self.fixture['entries'])
        self.feed = WaitingFeed()
        last = self.fixture['last_observation']
        row = last.to_dict()
        fresh = subsecond_mark(last, delta=30_000_000, identity=3_000_000,
            sequence=int(row['reference']['ingest_sequence'])+1,
            price=row['price_decimal'], block=int(row['block_ref'])+1,
            source_second=int(row['estimated_source_second'])+30)
        artifacts = {**self.fixture['artifacts'], ('mark', fresh.sha256): fresh}

        async def restore():
            pass

        self.artifacts = SimpleNamespace(reader=lambda kind, digest: artifacts[kind, digest],
                                         restore=restore)
        self.clock_inputs = inputs_for_mark(fresh, serial=1100, generation=1, offset=1_000_000)
        rescue = prepare_rescue(self.fixture['runtime'], self.clock_inputs)
        self.journal.rescue = {'head_sequence': self.original_count,
            'head_sha256': self.journal.rows[-1].sha256,
            'wire': rescue.wire, 'sha256': rescue.sha256}
        self.journal.accounted += len(rescue.wire)+512

    def service(self, **kwargs):
        service = ProspectivePaperService(self.journal, self.feed, self.fixture['config'],
            artifacts=self.artifacts, clock=lambda binding: self.clock_inputs.clock, **kwargs)
        self.addAsyncCleanup(service.close)
        return service

    def pause_inner_work(self, service):
        """Pause the first actual cooperative step in the owned recovery task."""
        entered, release = asyncio.Event(), asyncio.Event()
        original_sleep = asyncio.sleep
        blocked = [False]

        async def sleep(delay, *args, **kwargs):
            if asyncio.current_task() is service._recovery_task and not blocked[0]:
                blocked[0] = True
                entered.set()
                await release.wait()
            return await original_sleep(delay, *args, **kwargs)

        return entered, release, patch.object(cooperative_work.asyncio, 'sleep', sleep)

    async def test_owner_stop_inside_genuine_replay_keeps_original_and_held_positions(self):
        service = self.service()
        entered, release, pause = self.pause_inner_work(service)
        stop_id = str(uuid4())
        with pause:
            await service.initialize()
            await asyncio.wait_for(entered.wait(), 10)
            before = await service.status(OWNER)
            self.assertIsNone(before['projection'])
            self.assertIsNone(before['revision'])
            self.assertEqual(before['sequence'], 0)
            await service.stop(OWNER, stop_id)
            self.assertEqual(self.journal.controls[-1]['request_id'], stop_id)
            self.assertEqual(self.feed.calls, 0)
            release.set()
            await service.wait_ready()
            if service._task is not None:
                await service._task
        status = await service.status(OWNER)
        self.assertEqual(status['phase'], 'stopped')
        self.assertEqual([row['request_id'] for row in self.journal.controls], [stop_id])
        self.assertEqual(self.journal.closing['request_id'], stop_id)
        self.assertEqual(self.journal.closing['phase'], 'applied')
        self.assertEqual(service.runtime.state.to_dict()['positions'],
                         self.fixture['runtime'].state.to_dict()['positions'])
        self.assertEqual(self.feed.calls, 0)
        self.assertEqual(service._recovery_budget.entries, self.original_count)

    async def test_shutdown_inside_proof_settles_work_without_publishing_partial_model(self):
        service = self.service()
        entered, _release, pause = self.pause_inner_work(service)
        with pause:
            await service.initialize()
            await asyncio.wait_for(entered.wait(), 10)
            await service.close()
        self.assertTrue(service._recovery_task.done())
        self.assertTrue(service._recovery_task.cancelled())
        self.assertFalse(service._initialized)
        self.assertTrue(service.runtime._busy)
        self.assertTrue(service.runtime._restoring)
        self.assertIsNone(service.runtime.state)
        self.assertEqual(service.runtime.sequence, 0)
        self.assertEqual(self.journal.controls, [])
        self.assertEqual(self.feed.calls, 0)
        self.assertTrue(self.feed.closed)

    async def test_original_900_second_budget_expires_at_inner_checkpoint(self):
        now = [0.0]
        service = self.service(monotonic=lambda: now[0])
        entered, release, pause = self.pause_inner_work(service)
        with pause:
            await service.initialize()
            await asyncio.wait_for(entered.wait(), 10)
            budget = service._recovery_budget
            self.assertEqual(budget.started, 0.0)
            now[0] = 900.000001
            release.set()
            await service._recovery_task
        status = await service.status(OWNER)
        self.assertFalse(service._initialized)
        self.assertEqual(status['phase'], 'pending')
        self.assertIsNone(status['projection'])
        self.assertEqual(status['sequence'], 0)
        self.assertEqual(status['last_failure'], 'recovery_budget_exhausted')
        self.assertEqual(budget.reason, 'recovery_time_limit')
        self.assertEqual(budget.started, 0.0)
        self.assertEqual(budget.entries, 1)
        self.assertEqual(self.journal.closing['reason'], 'recovery')
        self.assertEqual(len(self.journal.controls), 1)
        self.assertEqual(self.feed.calls, 0)


class CooperativeJournalScanTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)
        fixture = await genuine_held()
        self.expected = [entry.wire for entry in fixture['entries'][:2]]
        self.rows = [{'wire': base64.b64encode(wire).decode('ascii')} for wire in self.expected]
        self.calls = []
        # Credentials/connections are absent from this parser-boundary fixture;
        # existing transport tests own TLS and admitted-transaction cleanup.
        self.journal = object.__new__(ProspectiveSQLJournal)

        async def rpc(operation, body):
            self.calls.append((operation, body))
            return self.rows

        self.journal._rpc = rpc

    def pause_parser(self, owned):
        entered, release = asyncio.Event(), asyncio.Event()
        original_sleep, blocked = asyncio.sleep, [False]

        async def sleep(delay, *args, **kwargs):
            if asyncio.current_task() is owned[0] and not blocked[0]:
                blocked[0] = True
                entered.set()
                await release.wait()
            return await original_sleep(delay, *args, **kwargs)

        return entered, release, patch.object(cooperative_work.asyncio, 'sleep', sleep)

    async def test_returned_originals_are_pinned_before_parser_yields(self):
        owned = [None]
        budget = RecoveryBudget(RecoveryPolicy())
        entered, release, pause = self.pause_parser(owned)
        with pause:
            owned[0] = asyncio.create_task(self.journal.scan_cooperative(after_sequence=0, limit=25,
                check=budget.check, charge=budget.check))
            await asyncio.wait_for(entered.wait(), 10)
            self.rows[1]['wire'] = 'changed after the original response returned'
            release.set()
            entries = await owned[0]
        self.assertEqual([entry.wire for entry in entries], self.expected)
        self.assertEqual(self.calls, [('scan', {'after_sequence': 0, 'limit': 25})])
        self.assertEqual((budget.pages, budget.bytes, budget.entries),
                         (1, sum(map(len, self.expected)), 0))

    async def test_cancel_during_returned_page_proof_never_dispatches_a_second_rpc(self):
        owned = [None]
        budget = RecoveryBudget(RecoveryPolicy())
        entered, _release, pause = self.pause_parser(owned)
        with pause:
            owned[0] = asyncio.create_task(self.journal.scan_cooperative(after_sequence=0, limit=25,
                check=budget.check, charge=budget.check))
            await asyncio.wait_for(entered.wait(), 10)
            self.assertEqual(len(self.calls), 1)
            owned[0].cancel()
            with self.assertRaises(asyncio.CancelledError):
                await owned[0]
        self.assertTrue(owned[0].done())
        self.assertEqual(self.calls, [('scan', {'after_sequence': 0, 'limit': 25})])
        self.assertEqual((budget.pages, budget.bytes, budget.entries),
                         (1, sum(map(len, self.expected)), 0))

    async def test_page_is_charged_before_expired_clock_can_refuse_parsing(self):
        now = [0.0]
        budget = RecoveryBudget(RecoveryPolicy(), monotonic=lambda: now[0])
        now[0] = 900.000001
        with self.assertRaisesRegex(RecoveryLimit, 'recovery_time_limit'):
            await self.journal.scan_cooperative(check=budget.check, charge=budget.check)
        self.assertEqual((budget.pages, budget.bytes, budget.entries),
                         (1, sum(map(len, self.expected)), 0))
        self.assertEqual(len(self.calls), 1)

    async def test_malformed_page_charges_conservative_transport_bound(self):
        budget = RecoveryBudget(RecoveryPolicy())
        self.rows[1]['wire'] = 'not-valid-base64!'
        with self.assertRaises(ValueError):
            await self.journal.scan_cooperative(check=budget.check, charge=budget.check)
        self.assertEqual((budget.pages, budget.bytes, budget.entries), (1, MAX_REPLY, 0))
        self.assertEqual(len(self.calls), 1)

    async def test_service_charges_cooperative_pages_once_including_final_empty_page(self):
        original_rpc = self.journal._rpc

        async def rpc(operation, body):
            if body['after_sequence']:
                self.calls.append((operation, body))
                return []
            return await original_rpc(operation, body)

        self.journal._rpc = rpc
        service = object.__new__(ProspectivePaperService)
        service._journal, service._closing, service._require_capacity_protocol = self.journal, False, False

        class Following:
            sequence = 0
            finished = False

            def begin_restore(self):
                pass

            async def restore_page_async(self, entries, *, check):
                check()
                self.sequence += len(entries)

            def finish_restore(self):
                self.finished = True

        following = Following()
        budget = RecoveryBudget(RecoveryPolicy())
        self.assertTrue(await service._replay_into(following, budget))
        self.assertTrue(following.finished)
        self.assertEqual((budget.pages, budget.bytes, budget.entries),
                         (2, sum(map(len, self.expected)), 2))
        self.assertEqual(len(self.calls), 2)
