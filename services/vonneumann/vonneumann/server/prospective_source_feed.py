"""Durable original-byte provider collection for the single-owner paper worker.

Only Price and read-only RPC requests are used. Native commit clocks and fresh
original readback provide the RecordReference; local packet clocks are sampled
once and retained unchanged. Restart never restamps an old provider response.
"""
from __future__ import annotations

import asyncio
from dataclasses import asdict
import hashlib
import time
from uuid import UUID, uuid4, uuid5

from ..core.prospective_artifacts import (
    MAX_RECIPE_BYTES, SourceRecipe, SourceRecipeReader, history_recipe, mark_recipe, series_recipe,
    history_recipe_steps, mark_recipe_steps, series_recipe_steps,
)
from ..core.prospective_runtime import _decoded, _encoded, JournalClosing
from ..core.cooperative_work import run_sync, run_async
from ..market import provider_acquisition_v3 as acquisition
from ..market import provider_derivation_v3 as derivation
from ..market import prospective_source_v3 as source
from ..market.provider_recorded_transport_v3 import PreparedPacket
from ..research.prospective_ga_v3_policy import SourceBinding

FORMAT = 'dashboard-paper-original-source-packet-v1'
MAX_PACKET_BYTES = 1024 * 1024
MARK_CACHE_WINDOW_US = (source.WARMUP_MINUTES * 60 + 2 * source.BAR_SECONDS + 60) * 1_000_000


class SourceFeedRefused(RuntimeError):
    """Fixed diagnostics prevent provider/database exception text leaking."""


def _require(condition, code='source_original_mismatch'):
    if not condition:
        raise SourceFeedRefused(code)


def _binding_dict(binding):
    value = asdict(binding)
    value['endpoint_bindings'] = [list(pair) for pair in binding.endpoint_bindings]
    return value


def _decode_binding(value):
    value = dict(value)
    value['endpoint_bindings'] = tuple(tuple(pair) for pair in value['endpoint_bindings'])
    return acquisition.IssuerBinding(**value)


def _clock(binding):
    # These are actual local UTC/monotonic observations, never a synthetic
    # history timestamp. Native acceptance and readback are separate DB clocks.
    wall = time.time_ns() // 1000
    monotonic = time.monotonic_ns() // 1000
    return acquisition.ClockBound(binding.owner_id, binding.run_id,
        binding.market_epoch, binding.acquisition_epoch, wall, wall, monotonic)


def encode_packet_steps(result, clock):
    prepared = result.prepared
    return (yield from acquisition.canonical_steps({'format': FORMAT, 'binding': _binding_dict(prepared.binding),
        'prepared_wire': prepared.wire.decode('utf-8'), 'clock': _encoded(asdict(clock)),
        'capsules': [capsule.wire.decode('utf-8') for capsule in result.capsules],
        'completed': result.completed, 'failure_code': result.failure_code,
        'diagnostics': [dict(item) for item in result.diagnostics]}))


def encode_packet(result, clock):
    return run_sync(encode_packet_steps(result, clock))


def decode_packet_steps(wire):
    value = yield from acquisition.read_json_steps(wire, MAX_PACKET_BYTES, exact=True)
    acquisition.fields(value, {'format', 'binding', 'prepared_wire', 'clock',
        'capsules', 'completed', 'failure_code', 'diagnostics'})
    _require(value['format'] == FORMAT and type(value['completed']) is bool)
    binding = _decode_binding(value['binding'])
    clock = acquisition.ClockBound(**_decoded(value['clock']))
    _require(all(getattr(binding, key) == getattr(clock, key)
        for key in ('owner_id', 'run_id', 'market_epoch', 'acquisition_epoch')))
    prepared = yield from acquisition.read_json_steps(value['prepared_wire'].encode('utf-8'), 16384, exact=True)
    original = PreparedPacket(binding, *(prepared[key] for key in (
        'price_record_id', 'genesis_record_id', 'block_time_record_id', 'observation_id')),
        int(prepared['genesis_rpc_id']), int(prepared['block_time_rpc_id']))
    _require(original.wire.decode('utf-8') == value['prepared_wire']
        and type(value['capsules']) is list and len(value['capsules']) <= 3)
    capsules = []
    for raw in value['capsules']:
        capsules.append((yield from acquisition.decode_capsule_steps(raw.encode('utf-8'), binding)))
        yield
    capsules = tuple(capsules)
    if value['completed']:
        _require(len(capsules) == 3 and value['failure_code'] is None)
        _require(tuple(item.to_dict()['record_id'] for item in capsules) == (
            original.price_record_id, original.genesis_record_id, original.block_time_record_id))
    return value, original, clock, capsules


def decode_packet(wire):
    return run_sync(decode_packet_steps(wire))


class ProspectiveSourceFeed:
    def __init__(self, binding, recorder_package_sha256, journal, source_store,
                 transport_factory, *, interval_seconds=20):
        _require(type(binding) is acquisition.IssuerBinding, 'invalid_source_configuration')
        binding.__post_init__(); acquisition.digest(recorder_package_sha256)
        _require(callable(transport_factory) and type(interval_seconds) is int
            and 20 <= interval_seconds <= 60, 'invalid_source_configuration')
        self.binding, self.package_sha256 = binding, recorder_package_sha256
        self.journal, self.store, self.transport_factory = journal, source_store, transport_factory
        self.current_binding = SourceBinding(binding.owner_id, binding.run_id, binding.market_epoch,
            binding.acquisition_epoch, binding.issuer_binding_id, recorder_package_sha256)
        self.interval_seconds = interval_seconds
        self._marks, self._history, self._series = [], None, None
        self._mark_clocks = {}
        self._publications, self._history_digests = [], []
        self._pending, self._pending_native, self._transport = None, None, None
        self._admit_attempted = False
        self._recipe_attempted = False
        self._next_monotonic = None
        self._history_gap = False
        self._closed, self._restored, self._busy = False, False, False
        self._sample_started_ns = None
        self._last_success_monotonic_us = None
        self._recovery_budget = None
        # Process counters reset on restart. Only counts, byte lengths and fixed
        # safe diagnostics enter status; no raw bodies, URLs, keys or exceptions.
        self._metrics = {'source_process_sample_attempts': 0,
            'source_process_samples_accepted': 0, 'source_process_samples_unavailable': 0,
            'source_process_failures': 0, 'source_process_reconciliations': 0,
            'source_last_provider_duration_us': None, 'source_last_native_retention_duration_us': None,
            'source_last_recipe_duration_us': None, 'source_last_sample_duration_us': None,
            'source_last_original_age_us': None, 'source_last_response_bytes': [],
            'source_last_request_count': 0, 'source_last_jupiter_remaining': None,
            'source_last_safe_error': None, 'source_last_success_at_us': None}

    def status(self):
        complete = set()
        for mark in self._marks:
            accepted, available = self._mark_clock(mark)
            minute = accepted // 60_000_000 * 60
            if minute * 1_000_000 < available <= (minute + 60) * 1_000_000:
                complete.add(minute)
        latest = max(complete, default=None)
        consecutive = 0
        while latest is not None and latest in complete and consecutive < source.WARMUP_MINUTES:
            consecutive += 1; latest -= 60
        return {'observed_minutes': consecutive, 'required_minutes': source.WARMUP_MINUTES,
            'source_records': len(self._marks), 'source_ready': self._history is not None,
            'source_original_pending': self._pending is not None,
            'history_gap': self._history_gap, **self._metrics,
            'source_microseconds_since_success': None if self._last_success_monotonic_us is None else
                max(0, time.monotonic_ns() // 1000 - self._last_success_monotonic_us)}

    async def _measure(self, field, operation):
        started = time.monotonic_ns()
        try:
            return await operation
        finally:
            self._metrics[field] = max(0, (time.monotonic_ns() - started) // 1000)

    def _sample_duration(self):
        if self._sample_started_ns is not None:
            self._metrics['source_last_sample_duration_us'] = max(0,
                (time.monotonic_ns() - self._sample_started_ns) // 1000)

    def _response_metrics(self, result):
        self._metrics['source_last_response_bytes'] = [len(item.raw_body) for item in result.capsules]
        identities = {item.to_dict()['record_id'] for item in result.capsules}
        identities.update(dict(item)['record_id'] for item in result.diagnostics
            if type(dict(item).get('record_id')) is str)
        self._metrics['source_last_request_count'] = min(3, len(identities))
        self._metrics['source_last_jupiter_remaining'] = None
        for item in result.capsules:
            row = item.to_dict()
            if row['provider_family'] == 'jupiter-price-v3':
                remaining = row['safe_response_metadata'].get('x_ratelimit_remaining')
                if type(remaining) is str and remaining.isascii() and remaining.isdecimal() and len(remaining) <= 12:
                    self._metrics['source_last_jupiter_remaining'] = int(remaining)

    def set_consumed_history_sha256(self, digest):
        """Advance publication only after the service's durable model readback."""
        if digest is None:
            return
        acquisition.digest(digest)
        _require(digest in self._history_digests, 'source_history_original_missing')
        position = self._history_digests.index(digest)
        consumed = set(self._history_digests[:position + 1])
        self._publications = [(history, series) for history, series in self._publications
            if history.sha256 not in consumed]

    ack_history = set_consumed_history_sha256

    def set_recovery_budget(self, budget):
        self._recovery_budget = budget

    def _restore_check(self, **charge):
        if self._recovery_budget is not None:
            self._recovery_budget.check(**charge)

    def _mark_clock(self, mark):
        # These immutable objects were constructed/replayed through the public
        # parser. Cache only bookkeeping clocks, bound to the identical object.
        # Revalidating thousands of full wires during status/trim ages the fresh
        # observation before model admission on the small production CPU.
        cached = self._mark_clocks.get(id(mark))
        if cached is None or cached[0] is not mark:
            reference = mark.to_dict()['reference']
            cached = (mark, int(reference['accepted_at_us']), int(reference['available_at_upper_us']))
            self._mark_clocks[id(mark)] = cached
        return cached[1:]

    def _trim_marks(self):
        if not self._marks:
            self._mark_clocks.clear()
            return
        latest = max(self._mark_clock(mark)[0] for mark in self._marks)
        cutoff = latest - MARK_CACHE_WINDOW_US
        self._marks = [mark for mark in self._marks
            if self._mark_clock(mark)[0] >= cutoff]
        self._mark_clocks = {id(mark): self._mark_clocks[id(mark)] for mark in self._marks}

    async def _persist(self, recipe):
        wire = recipe.wire
        value = await run_async(acquisition.read_json_steps(wire, MAX_RECIPE_BYTES, exact=True),
            check=self._restore_check)
        kind, digest = value['kind'], value['sha256']
        returned = await self.store.put(kind, digest, wire)
        _require(returned is None or returned == wire, 'source_recipe_write_mismatch')
        _require(await self.store.get(kind, digest) == wire and recipe.wire == wire,
            'source_recipe_readback_mismatch')

    def _check_receipt(self, receipt, packet_id, wire, *, require_read_clock=True):
        _require(type(receipt) is dict and receipt.get('packet_id') == packet_id
            and receipt.get('wire') == wire
            and receipt.get('sha256') == hashlib.sha256(wire).hexdigest())
        for field in ('sequence', 'accepted_at_us'):
            _require(type(receipt.get(field)) is int and receipt[field] > 0)
        acquisition.digest(receipt.get('receipt_sha256'))
        if require_read_clock:
            _require(type(receipt.get('available_at_upper_us')) is int
                and receipt['accepted_at_us'] <= receipt['available_at_upper_us'])
        return receipt

    async def _check_seal(self, reference):
        supplied_reference = reference
        reference_pin = asdict(reference)
        reference = source.SealReference(**reference_pin)
        self._restore_check()
        original = await self.journal.get_source(reference.seal_id)
        self._restore_check(pages=1, bytes=0 if original is None else len(original.get('wire', b'')))
        expected = acquisition.canonical({'kind': 'seal',
            'start_second': reference.start_second, 'end_second': reference.end_second,
            'records_sha256': reference.records_sha256,
            'through_ingest_sequence': reference.through_ingest_sequence})
        self._check_receipt(original, reference.seal_id, expected)
        _require(original['accepted_at_us'] == reference.sealed_at_us
            and asdict(supplied_reference) == reference_pin)

    async def restore(self):
        _require(not self._closed and not self._busy and self._pending is None, 'source_busy')
        self._busy = True
        try:
            await self._restore()
        finally:
            self._busy = False

    async def _restore(self):
        # Every field below is local until packet, native clock, seal, chain and
        # series proofs all finish. Failure/cancellation leaves live feed state
        # and owned pending intent untouched.
        cached, values = {}, {}
        reader = self.store.reader
        _require(type(reader) is SourceRecipeReader
            and (reader.owner_id, reader.run_id) == (self.binding.owner_id, self.binding.run_id))
        for kind in ('mark', 'history', 'series'):
            for digest, wire in await self.store.scan(kind):
                self._restore_check()
                recipe = await run_async(SourceRecipe.parse_steps(wire), check=self._restore_check)
                value = await run_async(recipe.to_dict_steps(), check=self._restore_check)
                _require((value['kind'], value['sha256']) == (kind, digest))
                cached[kind, digest] = wire
                if kind == 'history':
                    values[kind, digest] = value['inputs']['reference']
                elif kind == 'series':
                    values[kind, digest] = value['inputs']
        originals, after_sequence = {}, 0
        while True:
            self._restore_check()
            rows = await self.journal.source_inventory(after_sequence=after_sequence, limit=25)
            self._restore_check(pages=1, bytes=sum(len(row['wire']) for row in rows))
            if not rows:
                break
            for row in rows:
                _require(type(row.get('sequence')) is int and row['sequence'] > after_sequence)
                self._check_receipt(row, row.get('packet_id'), row.get('wire'), require_read_clock=False)
                _require(row['packet_id'] not in originals)
                original = {key: row[key] for key in ('packet_id', 'sequence', 'wire',
                    'sha256', 'accepted_at_us', 'receipt_sha256')}
                originals[original['packet_id']] = original
                after_sequence = original['sequence']
                self._restore_check()
                await asyncio.sleep(0)
        marks, mark_clocks, mark_sequences, artifact_pins = [], {}, {}, []
        for kind, digest in cached:
            if kind != 'mark':
                continue
            mark = await reader.resolve_async(kind, digest, check=self._restore_check)
            mark_wire = mark.wire
            _require(hashlib.sha256(mark_wire).hexdigest() == digest)
            artifact_pins.append((mark, mark_wire))
            value = await run_async(acquisition.read_json_steps(mark_wire, source.MAX_MARK_BYTES, exact=True),
                check=self._restore_check)
            reference = value['reference']
            _require(value['scope']['market_epoch'] == self.binding.market_epoch
                and reference['recorder_package_sha256'] == self.package_sha256)
            native = originals.get(reference['record_admission_id'])
            _require(type(native) is dict and type(native.get('wire')) is bytes)
            self._check_receipt(native, reference['record_admission_id'], native['wire'], require_read_clock=False)
            packet, prepared, clock, capsules = await run_async(
                decode_packet_steps(native['wire']), check=self._restore_check)
            _require(packet['completed'] and prepared.observation_id == reference['observation_id']
                and native['sequence'] == int(reference['ingest_sequence'])
                and native['accepted_at_us'] == int(reference['accepted_at_us'])
                and native['receipt_sha256'] == reference['native_record_receipt_sha256'])
            original, replay = await run_async(mark_recipe_steps(*capsules, prepared.binding, clock,
                source.RecordReference(**{key: int(value) if key in {
                    'ingest_sequence', 'accepted_at_us', 'available_at_upper_us'} else value
                    for key, value in reference.items()})), check=self._restore_check)
            _require(original.sha256 == digest and replay.wire == cached[kind, digest])
            marks.append(mark)
            mark_clocks[id(mark)] = (mark, int(reference['accepted_at_us']), int(reference['available_at_upper_us']))
            mark_sequences[id(mark)] = int(reference['ingest_sequence'])
        marks.sort(key=lambda mark: mark_sequences[id(mark)])
        _require(len(set(mark_sequences.values())) == len(marks))
        histories, history_values = [], {}
        for kind, digest in cached:
            if kind == 'history':
                history = await reader.resolve_async(kind, digest, check=self._restore_check)
                history_wire = history.wire
                _require(hashlib.sha256(history_wire).hexdigest() == digest)
                artifact_pins.append((history, history_wire))
                value = await run_async(acquisition.read_json_steps(history_wire, source.MAX_HISTORY_BYTES, exact=True),
                    check=self._restore_check)
                histories.append((digest, history))
                history_values[digest] = {
                    'end': int(value['range']['end']),
                    'previous': value['previous_history_sha256'],
                    'market_epoch': value['scope']['market_epoch']}
        histories.sort(key=lambda item: history_values[item[0]]['end'])
        for (previous, _), (current, _) in zip(histories, histories[1:]):
            _require(history_values[current]['previous'] == previous,
                'source_history_branch_or_gap')
        for (kind, _), value in values.items():
            if kind == 'history':
                reference = source.SealReference(**_decoded(value))
                await self._check_seal(reference)
        # Resolve from the canonical series recipe, avoiding a second derivation
        # solely to copy a private cache. This is exactly the runtime's resolver.
        series_by_history = {}
        for (kind, digest), value in values.items():
            if kind == 'series':
                inputs = value
                _require(type(inputs) is dict and set(inputs) == {'history_sha256'})
                acquisition.digest(inputs['history_sha256'])
                _require(inputs['history_sha256'] not in series_by_history)
                series_by_history[inputs['history_sha256']] = digest
        publications, history_digests = [], []
        for history_digest, history in histories:
            digest = series_by_history.get(history_digest)
            _require(digest is not None)
            series = await reader.resolve_async('series', digest, check=self._restore_check)
            series_wire = series.wire
            _require(hashlib.sha256(series_wire).hexdigest() == digest)
            artifact_pins.append((series, series_wire))
            publications.append((history, series)); history_digests.append(history_digest)
        history, series = publications[-1] if publications else (None, None)
        if history is not None:
            _require(history_values[history_digests[-1]]['market_epoch'] == self.binding.market_epoch)
        if marks:
            latest = max(mark_clocks[id(mark)][1] for mark in marks)
            marks = [mark for mark in marks if mark_clocks[id(mark)][1] >= latest-MARK_CACHE_WINDOW_US]
        mark_clocks = {id(mark): mark_clocks[id(mark)] for mark in marks}
        self._restore_check()
        _require(not self._closed, 'source_feed_closed')
        _require(all(artifact.wire == wire for artifact, wire in artifact_pins))
        self._publications, self._history_digests = publications, history_digests
        self._history, self._series = history, series
        self._marks, self._mark_clocks = marks, mark_clocks
        self._restored = True

    async def verify_provenance(self):
        """Verify a frozen native inventory without touching owned live intent.

        A remote winning append can add source dependencies after cold restore.
        A separate feed verification pass checks original native clocks, packets and seals
        before the service accepts that prefix. It never invokes the provider
        factory and leaves this feed's pending original/cadence/publication state
        untouched, including an uncertain packet caught by the closing fence.
        """
        verifier = ProspectiveSourceFeed(self.binding, self.package_sha256,
            self.journal, self.store, self.transport_factory,
            interval_seconds=self.interval_seconds)
        verifier.set_recovery_budget(self._recovery_budget)
        try:
            await verifier.restore()
        finally:
            await verifier.close()

    async def _retain_pending(self):
        packet_id, wire = self._pending
        if not self._admit_attempted:
            # This preallocated identity has never been dispatched by this feed.
            # Consume the latch before awaiting; uncertain returns reconcile by
            # getter on the next attempt rather than resubmitting blindly.
            self._admit_attempted = True
            acknowledged = await self.journal.admit_source(packet_id, wire)
            original = await self.journal.get_source(packet_id)
            self._check_receipt(acknowledged, packet_id, wire)
        else:
            self._metrics['source_process_reconciliations'] += 1
            original = await self.journal.get_source(packet_id)
            if original is None:
                # The owned transport serializes this getter after the admitted
                # transaction has ended. Only the same immutable ID/wire can be
                # retried after that independently observed absence.
                acknowledged = await self.journal.admit_source(packet_id, wire)
                original = await self.journal.get_source(packet_id)
                self._check_receipt(acknowledged, packet_id, wire)
        self._check_receipt(original, packet_id, wire)
        if self._pending_native is None:
            self._pending_native = {key: original[key] for key in ('packet_id', 'sequence',
                'sha256', 'wire', 'accepted_at_us', 'receipt_sha256', 'available_at_upper_us')}
        else:
            _require(all(original[key] == self._pending_native[key] for key in (
                'packet_id', 'sequence', 'sha256', 'wire', 'accepted_at_us', 'receipt_sha256')))
        # A retry of recipe persistence keeps the first independent read clock.
        return self._pending_native

    async def _complete_unavailable(self, reason):
        from .prospective_service import SourceBatch
        _require(self._pending is not None and self._pending_native is not None
            and not self._recipe_attempted, 'source_original_or_artifact_unresolved')
        # Cleanup belongs to this original. A failed/cancelled close must retain
        # its latch; collecting a replacement while cleanup is unknown is unsafe.
        if self._transport is not None:
            await self._transport.close()
            self._transport = None
        self._pending, self._pending_native = None, None
        self._admit_attempted = False
        self._metrics['source_process_samples_unavailable'] += 1
        self._metrics['source_last_safe_error'] = reason
        self._sample_duration()
        return SourceBatch(None, safe_error='provider_sample_unavailable')

    async def _history_update(self, now_us):
        previous = self._history
        previous_wire = None if previous is None else previous.wire
        if previous is None:
            end = ((now_us - source.COMPLETION_MARGIN_US) // 1_000_000 // source.BAR_SECONDS) * source.BAR_SECONDS
            start = end - source.WARMUP_MINUTES * 60
        else:
            previous_value = await run_async(acquisition.read_json_steps(previous_wire,
                source.MAX_HISTORY_BYTES, exact=True), check=self._restore_check)
            previous_end = int(previous_value['range']['end'])
            start, end = previous_end - source.BAR_SECONDS, previous_end + source.BAR_SECONDS
            if now_us < end * 1_000_000 + source.COMPLETION_MARGIN_US:
                return None, None
        marks = tuple(mark for mark in self._marks
            if start * 1_000_000 <= self._mark_clock(mark)[0] < end * 1_000_000)
        if not marks or len(marks) > source.MAX_RECORDS:
            return None, None
        minutes = {self._mark_clock(mark)[0] // 60_000_000 * 60
            for mark in marks if self._mark_clock(mark)[1] <=
                (self._mark_clock(mark)[0] // 60_000_000 + 1) * 60_000_000}
        if any(minute not in minutes for minute in range(start, end, 60)):
            self._history_gap = self._history is not None
            return None, None
        digest = await run_async(source.record_set_digest_steps(marks), check=self._restore_check)
        # The immutable native original supplies the seal clock. Deterministic
        # identity reconciles an uncertain seal without making a replacement.
        seal_id = str(uuid5(UUID(self.binding.run_id), f'{start}:{end}:{digest}'))
        through = 0
        for mark in marks:
            value = await run_async(mark.to_dict_steps(), check=self._restore_check)
            through = max(through, int(value['reference']['ingest_sequence']))
        await self.journal.seal_sources(seal_id, start, end, digest, through)
        native = await self.journal.get_source(seal_id)
        _require(type(native) is dict and native.get('packet_id') == seal_id
            and type(native.get('sealed_at_us', native.get('accepted_at_us'))) is int)
        sealed = native.get('sealed_at_us', native['accepted_at_us'])
        reference = source.SealReference(self.binding.owner_id, self.binding.run_id,
            self.binding.market_epoch, seal_id, digest, through, start, end, sealed, self.package_sha256)
        await self._check_seal(reference)
        _require(self._history is previous and (previous is None or previous.wire == previous_wire))
        history, history_original = await run_async(
            history_recipe_steps(marks, reference, previous=previous), check=self._restore_check)
        series, series_original = await run_async(series_recipe_steps(history), check=self._restore_check)
        await self._persist(history_original); await self._persist(series_original)
        self._history, self._series = history, series
        self._history_gap = False
        # Retain only the rolling model window plus the current unsealed period.
        # Every original remains in the native source journal and recipe store.
        keep_from = (end - source.WARMUP_MINUTES * 60) * 1_000_000
        self._marks = [mark for mark in self._marks
            if self._mark_clock(mark)[0] >= keep_from]
        self._mark_clocks = {id(mark): self._mark_clocks[id(mark)] for mark in self._marks}
        return history, series

    async def next_observation(self):
        from .prospective_service import SourceBatch
        _require(not self._closed and self._restored and not self._busy, 'source_feed_not_ready')
        self._busy = True
        try:
            if self._pending is None:
                # History reconstruction may parse thousands of originals and
                # write several native artifacts. Finish it before collecting
                # the fresh mark that the model must consume within five seconds.
                if not self._publications and self._marks:
                    history, series = await self._history_update(time.time_ns() // 1000)
                    if history is not None:
                        self._publications.append((history, series))
                        self._history_digests.append(history.sha256)
                if self._next_monotonic is not None:
                    await asyncio.sleep(max(0, self._next_monotonic - time.monotonic()))
                _require(not self._closed, 'source_feed_closed')
                self._next_monotonic = time.monotonic() + self.interval_seconds
                prepared = PreparedPacket(self.binding, *(str(uuid4()) for _ in range(4)), 1, 2)
                self._sample_started_ns = time.monotonic_ns()
                self._metrics['source_process_sample_attempts'] += 1
                self._transport = self.transport_factory()
                result = await self._measure('source_last_provider_duration_us', self._transport.collect(prepared))
                self._response_metrics(result)
                clock = _clock(self.binding)
                # Preserve the returned provider result before another task can
                # cancel or Stop this collection. Exact bounded C serialization
                # and this pending latch are one deliberate no-await unit.
                packet_wire = encode_packet(result, clock)
                _require(len(packet_wire) <= MAX_PACKET_BYTES, 'source_packet_too_large')
                self._pending = (str(uuid4()), packet_wire)
                self._admit_attempted = False
                self._recipe_attempted = False
            native = await self._measure('source_last_native_retention_duration_us', self._retain_pending())
            packet_id, wire = self._pending
            packet, prepared, clock, capsules = await run_async(
                decode_packet_steps(wire), check=self._restore_check)
            if not packet['completed']:
                # A known failed read is safe to try again on a later tick only
                # after this exact attempt's retained original is independently
                # observed. Uncertain database outcomes keep the pending ID.
                return await self._complete_unavailable('provider_sample_unavailable')
            try:
                # Only pure parsing/mark construction may classify a retained
                # sample as permanently unavailable. No artifact call is inside
                # this catch, and an earlier uncertain write keeps its latch.
                observed = derivation.derive_observation(*capsules, prepared.binding, clock,
                    observation_id=prepared.observation_id)
                reference = source.RecordReference(self.binding.owner_id, self.binding.run_id,
                    self.binding.market_epoch, prepared.binding.acquisition_epoch, prepared.observation_id,
                    observed.sha256, packet_id, native['sequence'], native['accepted_at_us'],
                    native['available_at_upper_us'], prepared.binding.issuer_binding_id,
                    self.package_sha256, native['receipt_sha256'])
                mark, recipe = await run_async(
                    mark_recipe_steps(*capsules, prepared.binding, clock, reference), check=self._restore_check)
            except acquisition.SampleUnavailable as error:
                return await self._complete_unavailable(error.reason)
            self._recipe_attempted = True
            await self._measure('source_last_recipe_duration_us', self._persist(recipe))
            if self._transport is not None:
                await self._transport.close()
                self._transport = None
            self._marks.append(mark)
            self._trim_marks()
            self._pending, self._pending_native = None, None
            self._admit_attempted = False
            self._recipe_attempted = False
            self._metrics['source_process_samples_accepted'] += 1
            self._metrics['source_last_safe_error'] = None
            self._metrics['source_last_success_at_us'] = native['accepted_at_us']
            self._last_success_monotonic_us = time.monotonic_ns() // 1000
            self._metrics['source_last_original_age_us'] = max(0, self._last_success_monotonic_us -
                min(int(item.to_dict()['received_monotonic_us']) for item in capsules))
            self._sample_duration()
            history, series = self._publications[0] if self._publications else (None, None)
            return SourceBatch(mark, history, series)
        except JournalClosing:
            # The transport verified a permanent native fence. Preserve this
            # exact pending source/artifact and let the controller finish Stop;
            # never relabel a generic SQL failure as this known outcome.
            self._metrics['source_process_failures'] += 1
            self._metrics['source_last_safe_error'] = 'source_collection_closed'
            self._sample_duration()
            raise
        except (Exception, asyncio.CancelledError):
            # The owning service stops on this fixed diagnostic. Pending bytes
            # stay available for exact same-ID reconciliation in this process.
            self._metrics['source_process_failures'] += 1
            self._metrics['source_last_safe_error'] = 'source_collection_failed_or_pending'
            self._sample_duration()
            raise SourceFeedRefused('source_collection_failed_or_pending') from None
        finally:
            self._busy = False

    async def close(self):
        self._closed = True
        if self._transport is not None:
            await self._transport.close(); self._transport = None
