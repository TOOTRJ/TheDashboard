"""Real synthetic source work stays identical, bounded and interruptible."""
import asyncio
from collections import Counter
from dataclasses import asdict, replace
import hashlib
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import UUID

from tests.security_support import deny_network
with deny_network():
    from tests.test_prospective_artifacts import literal_recipe
    from tests.test_prospective_source_v3 import OWNER, RUN, MARKET, PACKAGE, START, END
    from tests.test_prospective_source_feed import SourceJournal
    from tests import test_provider_recorded_transport_v3 as provider_fixture
    from vonneumann.core.cooperative_work import run_sync, run_async
    from vonneumann.core.prospective_artifacts import (
        SourceRecipeReader, SourceRecipeStore, history_recipe, history_recipe_steps,
        series_recipe, series_recipe_steps,
    )
    from vonneumann.core.prospective_runtime import RuntimeRefused, _decoded
    from vonneumann.market import prospective_source_v3 as source
    from vonneumann.market import provider_acquisition_v3 as acquisition
    from vonneumann.market import provider_recorded_transport_v3 as transport
    from vonneumann.market.provider_recorded_transport_v3 import PreparedPacket
    from vonneumann.server.prospective_source_feed import (
        ProspectiveSourceFeed, SourceFeedRefused, encode_packet,
    )
    from vonneumann.server import prospective_source_feed as feed_module


class CooperativeSourceTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        with deny_network():
            pairs = tuple(literal_recipe(index) for index in range(930))
            cls.marks = tuple(pair[0] for pair in pairs)
            cls.recipes = {('mark', mark.sha256): recipe.wire for mark, recipe in pairs}
            cls.reference = cls.seal(cls.marks[:915], START, END, 700_001)
            cls.history, recipe = history_recipe(cls.marks[:915], cls.reference)
            cls.series, series_original = series_recipe(cls.history)
            cls.recipes['history', cls.history.sha256] = recipe.wire
            cls.recipes['series', cls.series.sha256] = series_original.wire
            cls.next_reference = cls.seal(cls.marks[900:930], END-900, END+900, 700_002)
            cls.following, recipe = history_recipe(cls.marks[900:930], cls.next_reference,
                previous=cls.history)
            cls.following_series, series_original = series_recipe(cls.following)
            cls.recipes['history', cls.following.sha256] = recipe.wire
            cls.recipes['series', cls.following_series.sha256] = series_original.wire

    @staticmethod
    def seal(marks, start, end, serial):
        return source.SealReference(OWNER, RUN, MARKET, str(UUID(int=serial)),
            source.record_set_digest(tuple(marks)),
            max(int(mark.to_dict()['reference']['ingest_sequence']) for mark in marks),
            start, end, end*1_000_000+source.COMPLETION_MARGIN_US, PACKAGE)

    def setUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    async def test_real_915_and_extension_match_sync_bytes_types_and_hashes(self):
        # Independently captured from released HEAD's pre-cooperative algorithm,
        # using these literal fixtures and seal UUIDs, rather than this wrapper.
        self.assertEqual(self.history.sha256,
            'e61da51f99f67952da5308a1aafcbf513df2240cd906b4afe1db87b36ab342ff')
        self.assertEqual(self.series.sha256,
            'ec03e8d9058b6c0e4a9980cc144fe252f5be7aea385fb9a3e7d6d478b188ab85')
        self.assertEqual(self.following.sha256,
            'bdeb3f655341b1de27c35ada7259da6754d384f6cd3ebdf044a1d3685a794116')
        self.assertEqual(self.following_series.sha256,
            '1a00fe3ba1adf033252d16d3784d64c29bbc76e1f9d762dcaab5f5dd903cf3fe')
        history, recipe = await run_async(history_recipe_steps(self.marks[:915], self.reference))
        self.assertIs(type(history), source.SampledHistory)
        self.assertEqual(history.wire, self.history.wire)
        self.assertEqual(recipe.wire, self.recipes['history', self.history.sha256])
        following, recipe = await run_async(history_recipe_steps(self.marks[900:930],
            self.next_reference, previous=history))
        series, series_original = await run_async(series_recipe_steps(following))
        self.assertEqual(following.wire, self.following.wire)
        self.assertEqual(recipe.wire, self.recipes['history', self.following.sha256])
        self.assertIs(type(series), source.SampledCloseSeries)
        self.assertEqual(series.wire, self.following_series.wire)
        self.assertEqual(series_original.wire, self.recipes['series', series.sha256])
        self.assertEqual(series.to_dict()['range']['observed_minutes'], '915')

    async def test_retained_predecessor_resolves_only_30_mark_originals(self):
        calls = Counter()
        def original(kind, digest):
            calls[kind, digest] += 1
            return self.recipes[kind, digest]
        reader = SourceRecipeReader(OWNER, RUN, original)
        await reader.resolve_async('history', self.history.sha256)
        reader.retain({('history', self.history.sha256)})
        calls.clear()
        following = await reader.resolve_async('history', self.following.sha256)
        self.assertEqual(following.wire, self.following.wire)
        self.assertEqual(len([key for key in calls if key[0] == 'mark']), 30)
        self.assertLessEqual(reader.cached_count, 32)
        reader.retain({('history', following.sha256)})
        self.assertEqual(reader.cached_count, 1)

    async def test_actual_anchor_work_allows_heartbeat_and_budget_cancellation(self):
        ticks = 0
        checked_anchors = 0
        stop = asyncio.Event()
        original_anchors = source._retained_anchors_steps
        def observed_anchors(*args):
            nonlocal checked_anchors
            work = original_anchors(*args)
            try:
                while True:
                    try:
                        next(work)
                    except StopIteration as completed:
                        return completed.value
                    checked_anchors += 1
                    yield
            finally:
                work.close()
        async def heartbeat():
            nonlocal ticks
            while not stop.is_set():
                ticks += 1
                await asyncio.sleep(0)
        task = asyncio.create_task(heartbeat())
        try:
            with patch.object(source, '_retained_anchors_steps', observed_anchors):
                series = await run_async(source.derive_close_series_steps(self.history,
                    expected_history_sha256=self.history.sha256))
            self.assertEqual(series.wire, self.series.wire)
            self.assertGreater(ticks, 915)
            self.assertEqual(checked_anchors, 915)
        finally:
            stop.set(); await task
        checks = 0
        def budget():
            nonlocal checks
            checks += 1
            if checks == 100:
                raise RuntimeRefused('recovery_budget_expired')
        reader = SourceRecipeReader(OWNER, RUN, lambda kind, digest: self.recipes[kind, digest])
        with self.assertRaisesRegex(RuntimeRefused, 'recovery_budget_expired'):
            await reader.resolve_async('history', self.history.sha256, check=budget)
        self.assertFalse(reader._active)
        self.assertEqual(reader.cached_count, 0)

    async def test_cancel_inside_retained_anchor_proof_closes_nested_work(self):
        entered = asyncio.Event()
        closed = False
        checked = 0
        original = source._retained_anchors_steps
        def observed(*args):
            nonlocal checked, closed
            work = original(*args)
            try:
                while True:
                    try:
                        next(work)
                    except StopIteration as completed:
                        return completed.value
                    checked += 1
                    if checked == 400:
                        entered.set()
                    yield
            finally:
                work.close(); closed = True
        with patch.object(source, '_retained_anchors_steps', observed):
            task = asyncio.create_task(run_async(source.derive_close_series_steps(self.history,
                expected_history_sha256=self.history.sha256)))
            await entered.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertEqual(checked, 400)
        self.assertTrue(closed)

    async def test_cancellation_cleans_active_and_async_resolutions_serialize(self):
        reader = SourceRecipeReader(OWNER, RUN, lambda kind, digest: self.recipes[kind, digest])
        task = asyncio.create_task(reader.resolve_async('history', self.history.sha256))
        for _ in range(20):
            await asyncio.sleep(0)
        self.assertTrue(reader._active)
        with self.assertRaises(RuntimeRefused):
            reader.retain(set())
        with self.assertRaises(RuntimeRefused):
            reader('series', self.series.sha256)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertFalse(reader._active)
        self.assertEqual(reader.cached_count, 0)
        first, second = await asyncio.gather(reader.resolve_async('mark', self.marks[0].sha256),
            reader.resolve_async('mark', self.marks[0].sha256))
        self.assertIs(first, second)

    async def test_cached_original_and_artifact_mutations_refuse(self):
        recipes = dict(self.recipes)
        reader = SourceRecipeReader(OWNER, RUN, lambda kind, digest: recipes[kind, digest])
        artifact = await reader.resolve_async('mark', self.marks[0].sha256)
        recipes['mark', artifact.sha256] += b' '
        with self.assertRaises(RuntimeRefused):
            await reader.resolve_async('mark', artifact.sha256)
        recipes['mark', artifact.sha256] = self.recipes['mark', artifact.sha256]
        expected = artifact.sha256
        object.__setattr__(artifact, '_wire', b'{}')
        with self.assertRaises(RuntimeRefused):
            reader('mark', expected)

    async def test_mutation_during_freeze_and_late_generator_error_are_not_hidden(self):
        mark = object.__new__(source.SourceMark)
        object.__setattr__(mark, '_wire', self.marks[0].wire)
        marks = (mark,)+self.marks[1:915]
        work = source.freeze_records_steps(marks, self.reference)
        for _ in range(100):
            next(work)
        object.__setattr__(mark, '_wire', b'{}')
        with self.assertRaises(acquisition.AcquisitionError):
            run_sync(work)
        malformed = object.__new__(source.SampledHistory)
        object.__setattr__(malformed, '_wire', b'{"x":true}')
        with self.assertRaises(acquisition.AcquisitionError):
            await run_async(source.derive_close_series_steps(malformed,
                expected_history_sha256=malformed.sha256))

    async def test_temporarily_changed_reference_cannot_poison_snapshot_result(self):
        reference = replace(self.reference)
        original_id = reference.seal_id
        row_started = False
        original_canonical = acquisition.canonical_steps
        def observed(value):
            nonlocal row_started
            if type(value) is dict and value.get('format') == source.SET_FORMAT:
                row_started = True
                yield
            return (yield from original_canonical(value))
        with patch.object(acquisition, 'canonical_steps', observed):
            work = source.freeze_records_steps(self.marks[:915], reference)
            next(work)
            object.__setattr__(reference, 'seal_id', str(UUID(int=999_777)))
            for _ in range(1_000_000):
                next(work)
                if row_started:
                    break
            self.assertTrue(row_started)
            object.__setattr__(reference, 'seal_id', original_id)
            frozen = run_sync(work)
        self.assertEqual(frozen.sha256,
            '132d1b22323230007ba8672f0292f409694691218f6b385ac4ca576de0619f67')

    async def test_transient_history_wire_does_not_retag_validated_close_series(self):
        history = object.__new__(source.SampledHistory)
        object.__setattr__(history, '_wire', self.history.wire)
        wire = history.wire
        original_bars, original_canonical = source._bars_steps, acquisition.canonical_steps
        def mutate_after_bars(*args):
            result = yield from original_bars(*args)
            object.__setattr__(history, '_wire', b'{}')
            return result
        def restore_at_output(value):
            if type(value) is dict and value.get('format') == source.CLOSE_SERIES_FORMAT:
                object.__setattr__(history, '_wire', wire)
            return (yield from original_canonical(value))
        with patch.object(source, '_bars_steps', mutate_after_bars), \
                patch.object(acquisition, 'canonical_steps', restore_at_output):
            series = await run_async(source.derive_close_series_steps(history,
                expected_history_sha256=self.history.sha256))
        self.assertEqual(series.wire, self.series.wire)
        self.assertEqual(series.to_dict()['history_sha256'], self.history.sha256)

    async def test_extension_uses_validated_snapshot_without_second_previous_decode(self):
        previous = object.__new__(source.SampledHistory)
        object.__setattr__(previous, '_wire', self.history.wire)
        original_dict = source.SampledHistory.to_dict_steps
        original_proof = source._derive_close_series_snapshot_steps
        original_canonical = acquisition.canonical_steps
        bad_value = self.history.to_dict()
        bad_value['minutes'][20]['price_decimal'] = 'bad'
        bad_wire = acquisition.canonical(bad_value)
        decodes = proofs = 0
        def poisoned_second_decode(item):
            nonlocal decodes
            if item is previous:
                decodes += 1
                if decodes == 2:
                    object.__setattr__(previous, '_wire', bad_wire)
            return (yield from original_dict(item))
        def counted_proof(*args, **kwargs):
            nonlocal proofs
            proofs += 1
            return (yield from original_proof(*args, **kwargs))
        def restore_at_output(value):
            if type(value) is dict and value.get('format') == source.HISTORY_FORMAT:
                object.__setattr__(previous, '_wire', self.history.wire)
            return (yield from original_canonical(value))
        with patch.object(source.SampledHistory, 'to_dict_steps', poisoned_second_decode), \
                patch.object(source, '_derive_close_series_snapshot_steps', counted_proof), \
                patch.object(acquisition, 'canonical_steps', restore_at_output):
            following, _ = await run_async(history_recipe_steps(self.marks[900:930],
                self.next_reference, previous=previous))
        self.assertEqual(following.wire, self.following.wire)
        self.assertEqual(proofs, 1)
        self.assertEqual(decodes, 0)

    async def test_recipe_inputs_keep_initial_mark_previous_and_history_digests(self):
        previous = object.__new__(source.SampledHistory)
        object.__setattr__(previous, '_wire', self.history.wire)
        mark = object.__new__(source.SourceMark)
        object.__setattr__(mark, '_wire', self.marks[900].wire)
        marks = (mark,)+self.marks[901:930]
        mark_wire, previous_wire = mark.wire, previous.wire
        original_history, original_canonical = source.derive_sampled_history_steps, acquisition.canonical_steps
        def mutate_after_history(*args, **kwargs):
            result = yield from original_history(*args, **kwargs)
            object.__setattr__(mark, '_wire', b'{}')
            object.__setattr__(previous, '_wire', b'{}')
            return result
        def restore_at_recipe(value):
            if type(value) is dict and value.get('format') == 'dashboard-prospective-source-recipe-v1':
                object.__setattr__(mark, '_wire', mark_wire)
                object.__setattr__(previous, '_wire', previous_wire)
            return (yield from original_canonical(value))
        with patch.object(source, 'derive_sampled_history_steps', mutate_after_history), \
                patch.object(acquisition, 'canonical_steps', restore_at_recipe):
            history, recipe = await run_async(history_recipe_steps(marks,
                self.next_reference, previous=previous))
        self.assertEqual(history.wire, self.following.wire)
        self.assertEqual(recipe.wire, self.recipes['history', self.following.sha256])
        original_series = source.derive_close_series_steps
        def mutate_after_series(*args, **kwargs):
            result = yield from original_series(*args, **kwargs)
            object.__setattr__(previous, '_wire', b'{}')
            return result
        with patch.object(source, 'derive_close_series_steps', mutate_after_series), \
                patch.object(acquisition, 'canonical_steps', restore_at_recipe):
            series, recipe = await run_async(series_recipe_steps(previous))
        self.assertEqual(series.wire, self.series.wire)
        self.assertEqual(recipe.wire, self.recipes['series', self.series.sha256])

    async def test_history_scope_clock_and_overlap_failures_remain_hard(self):
        with self.assertRaises(acquisition.AcquisitionError):
            await run_async(source.freeze_records_steps(self.marks[:915],
                replace(self.reference, recorder_package_sha256='c'*64)))
        with self.assertRaises(acquisition.AcquisitionError):
            await run_async(source.freeze_records_steps(self.marks[:915],
                replace(self.reference, through_ingest_sequence=914)))
        with self.assertRaises(acquisition.AcquisitionError):
            await run_async(history_recipe_steps(self.marks[899:929], self.next_reference,
                previous=self.history))


class CooperativeFeedRestoreTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    async def fixture(self):
        journal = SourceJournal()
        pairs = [literal_recipe(index) for index in range(3)]
        for mark, recipe in pairs:
            inputs = recipe.to_dict()['inputs']
            data = dict(inputs['binding'])
            data['endpoint_bindings'] = tuple(tuple(pair) for pair in data['endpoint_bindings'])
            binding = acquisition.IssuerBinding(**data)
            capsules = tuple(acquisition.decode_capsule(raw.encode(), binding) for raw in inputs['capsules'])
            reference = mark.to_dict()['reference']
            prepared = PreparedPacket(binding, *(capsule.to_dict()['record_id'] for capsule in capsules),
                reference['observation_id'], 1, 2)
            packet = SimpleNamespace(prepared=prepared, capsules=capsules,
                completed=True, failure_code=None, diagnostics=())
            wire = encode_packet(packet, acquisition.ClockBound(**_decoded(inputs['clock'])))
            journal.sources[reference['record_admission_id']] = {
                'packet_id': reference['record_admission_id'], 'wire': wire,
                'sha256': hashlib.sha256(wire).hexdigest(),
                'sequence': int(reference['ingest_sequence']),
                'accepted_at_us': int(reference['accepted_at_us']),
                'receipt_sha256': reference['native_record_receipt_sha256']}
            await journal.put_artifact('mark', mark.sha256, recipe.wire)
        store = SourceRecipeStore(journal, OWNER, RUN)
        feed = ProspectiveSourceFeed(binding, PACKAGE, journal, store,
            lambda: self.fail('provider must not be constructed'))
        self.addAsyncCleanup(feed.close)
        return journal, store, feed, pairs

    async def test_restore_prewarms_the_exact_store_reader_and_preserves_native_clocks(self):
        journal, store, feed, pairs = await self.fixture()
        resolver = store.reader
        await feed.restore()
        self.assertIs(store.reader, resolver)
        self.assertEqual(len(feed._marks), 3)
        for mark, _ in pairs:
            resolved = resolver('mark', mark.sha256)
            self.assertTrue(any(resolved is item for item in feed._marks))
            self.assertEqual(resolved.to_dict()['reference'], mark.to_dict()['reference'])
        self.assertTrue(feed._restored)
        self.assertFalse(feed._busy)
        self.assertEqual(journal.admits, 0)

    async def test_native_failure_and_cancellation_publish_no_partial_feed_fields(self):
        journal, store, feed, pairs = await self.fixture()
        original = next(iter(journal.sources.values()))
        original['accepted_at_us'] += 1
        sentinel = [pairs[-1][0]]
        feed._marks = sentinel
        with self.assertRaises(SourceFeedRefused):
            await feed.restore()
        self.assertIs(feed._marks, sentinel)
        self.assertFalse(feed._restored)
        self.assertFalse(feed._publications)
        self.assertFalse(feed._busy)
        original['accepted_at_us'] -= 1
        checks = 0
        def interrupt(**_):
            nonlocal checks
            checks += 1
            if checks == 60:
                raise asyncio.CancelledError()
        with patch.object(feed, '_restore_check', side_effect=interrupt):
            with self.assertRaises(asyncio.CancelledError):
                await feed.restore()
        self.assertIs(feed._marks, sentinel)
        self.assertFalse(feed._restored)
        self.assertFalse(feed._busy)
        self.assertFalse(store.reader._active)

    async def test_live_inner_parse_and_uncertain_persist_cancellation_keep_same_original(self):
        journal = SourceJournal()
        binding = provider_fixture.prepared().binding
        store = SourceRecipeStore(journal, binding.owner_id, binding.run_id)
        http = provider_fixture.FakeTransport(provider_fixture.reply)
        def factory():
            with patch.object(transport, '_transport', return_value=http):
                return transport.ProviderRecordedTransport(provider_fixture.KEY,
                    provider_fixture.RPC_URL, read_only_opt_in=True)
        feed = ProspectiveSourceFeed(binding, PACKAGE, journal, store, factory)
        self.addAsyncCleanup(feed.close)
        await feed.restore()
        entered = asyncio.Event()
        closed = False
        original_steps = feed_module.mark_recipe_steps
        def observed(*args):
            nonlocal closed
            work = original_steps(*args)
            try:
                for index in range(3):
                    next(work)
                    if index == 2:
                        entered.set()
                    yield
                return (yield from work)
            finally:
                work.close(); closed = True
        with patch.object(feed_module, 'mark_recipe_steps', observed):
            task = asyncio.create_task(feed.next_observation())
            await entered.wait()
            task.cancel()
            with self.assertRaises(SourceFeedRefused):
                await task
        pending = feed._pending
        native = dict(feed._pending_native)
        self.assertIsNotNone(pending)
        self.assertTrue(closed)
        self.assertFalse(feed._busy)
        self.assertFalse(feed._recipe_attempted)
        self.assertEqual((journal.admits, len(http.requests), http.closed), (1, 3, 0))
        original_persist = feed._persist
        async def uncertain(recipe):
            await original_persist(recipe)
            raise asyncio.CancelledError()
        with patch.object(feed, '_persist', uncertain):
            with self.assertRaises(SourceFeedRefused):
                await feed.next_observation()
        self.assertEqual(feed._pending, pending)
        self.assertEqual(feed._pending_native, native)
        self.assertTrue(feed._recipe_attempted)
        self.assertFalse(feed._busy)
        self.assertEqual((journal.admits, len(http.requests), http.closed), (1, 3, 0))
        self.assertEqual(len(journal.artifacts), 1)

    async def test_live_encoder_cancellation_is_delivered_after_exact_pending_latch(self):
        journal = SourceJournal()
        binding = provider_fixture.prepared().binding
        store = SourceRecipeStore(journal, binding.owner_id, binding.run_id)
        http = provider_fixture.FakeTransport(provider_fixture.reply)
        def factory():
            with patch.object(transport, '_transport', return_value=http):
                return transport.ProviderRecordedTransport(provider_fixture.KEY,
                    provider_fixture.RPC_URL, read_only_opt_in=True)
        feed = ProspectiveSourceFeed(binding, PACKAGE, journal, store, factory)
        self.addAsyncCleanup(feed.close)
        await feed.restore()
        submitted = []
        original_admit = journal.admit_source
        async def paused_admit(packet_id, wire):
            submitted.append((packet_id, wire))
            await asyncio.sleep(0)
            return await original_admit(packet_id, wire)
        journal.admit_source = paused_admit
        original_encode = feed_module.encode_packet_steps
        captured = {}
        def observed(result, clock):
            captured['prepared_wire'] = result.prepared.wire
            captured['clock'] = asdict(clock)
            work = original_encode(result, clock)
            try:
                while True:
                    try:
                        boundary = next(work)
                    except StopIteration as complete:
                        return complete.value
                    if 'scheduled' not in captured:
                        captured['scheduled'] = True
                        asyncio.get_running_loop().call_soon(asyncio.current_task().cancel)
                    yield boundary
            finally:
                work.close()
        with patch.object(feed_module, 'encode_packet_steps', observed):
            with self.assertRaises(SourceFeedRefused):
                await feed.next_observation()
        self.assertTrue(captured['scheduled'])
        self.assertIsNotNone(feed._pending)
        self.assertEqual(submitted, [feed._pending])
        _, prepared, clock, _ = feed_module.decode_packet(feed._pending[1])
        self.assertEqual(prepared.wire, captured['prepared_wire'])
        self.assertEqual(asdict(clock), captured['clock'])
        self.assertTrue(feed._admit_attempted)
        self.assertIsNone(feed._pending_native)
        self.assertFalse(feed._busy)
        self.assertEqual((journal.admits, len(http.requests), http.closed), (0, 3, 0))


class CooperativeRecipeRefusalTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        guard = deny_network(); guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    def test_sync_malformed_arguments_keep_public_refusal_types(self):
        reference = source.SealReference(OWNER, RUN, MARKET, str(UUID(int=700_003)),
            'a'*64, 1, START, END, END*1_000_000+source.COMPLETION_MARGIN_US, PACKAGE)
        for operation in (
            lambda: series_recipe(None),
            lambda: history_recipe((), None),
            lambda: history_recipe((object(),), reference),
            lambda: source.capture_mark(None, None, unexpected=True),
            lambda: source.validate_mark(None, expected_mark_sha256='a'*64, unexpected=True),
            lambda: source.derive_close_series(None, expected_history_sha256='a'*64, unexpected=True),
        ):
            with self.assertRaises(acquisition.AcquisitionError):
                operation()

    async def test_final_post_completion_budget_refusal_discards_new_cache(self):
        mark, recipe = literal_recipe()
        reader = SourceRecipeReader(OWNER, RUN, lambda *_: recipe.wire)
        def budget():
            if reader.cached_count:
                raise RuntimeRefused('late_budget')
        with self.assertRaisesRegex(RuntimeRefused, 'late_budget'):
            await reader.resolve_async('mark', mark.sha256, check=budget)
        self.assertFalse(reader._active)
        self.assertEqual(reader.cached_count, 0)


if __name__ == '__main__':
    unittest.main()
