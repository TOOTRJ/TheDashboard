"""Replayable two-EMA paper transitions with an explicit durable journal boundary.

The mathematical kernel remains a pure calculation.  This controller advances
its owned model only after reading the exact original journal entry back.  The
caller supplies authenticated storage and immutable source-artifact readers;
this module never acquires credentials or treats a digest as authentication.
"""
from __future__ import annotations

from dataclasses import dataclass
from copy import deepcopy
import hashlib
from typing import Callable, Iterable, Protocol
from uuid import UUID

from ..market import provider_acquisition_v3 as acquisition
from ..market import prospective_source_v3 as source
from ..research import numeric_wire
from ..research import prospective_ga_v3_model as model
from ..research.prospective_ga_v3_policy import V3Config, V3Inputs, SourceBinding
from .cooperative_work import run_sync, run_async

FORMAT = 'dashboard-prospective-paper-journal-v1'
MAX_ENTRY_BYTES = 512 * 1024


class RuntimeRefused(RuntimeError):
    """Fixed diagnostics only; provider and database exception text stays private."""


class RuntimePending(RuntimeRefused):
    """The original append may have committed; reconcile its original identity."""


class JournalClosing(RuntimeRefused):
    """Native admission is closed; this alone never resolves a pending write."""


class JournalExcluded(RuntimeRefused):
    """Authenticated permanent exclusion of this exact ordinary original.

    Only the native protocol-18 transport may construct this after checking its
    immutable closing fence and independently looking up the original first.
    A missing ordinary getter, timeout or local Stop is not this proof.
    """
    def __init__(self, wire, closing_request_id, frozen_sequence, frozen_sha256):
        if type(wire) is not bytes or type(frozen_sequence) is not int or frozen_sequence < 0:
            raise RuntimeRefused('invalid_closed_original_proof')
        acquisition.uuid(closing_request_id)
        if frozen_sequence == 0:
            if frozen_sha256 is not None:
                raise RuntimeRefused('invalid_closed_original_proof')
        else:
            acquisition.digest(frozen_sha256)
        self.wire, self.closing_request_id = wire, closing_request_id
        self.frozen_sequence, self.frozen_sha256 = frozen_sequence, frozen_sha256
        super().__init__('original_permanently_excluded')


class JournalRejected(RuntimeRefused):
    """Authenticated immutable native rejection of this exact original entry.

    A negative lookup or ordinary SQL/network exception cannot construct this
    outcome in the transport. The original rejected wire is required so the
    controller can prove which retained candidate is permanently barred.
    """
    def __init__(self, wire: bytes, reason='stop_committed'):
        if type(wire) is not bytes or reason != 'stop_committed':
            raise RuntimeRefused('invalid_original_rejection')
        self.wire, self.reason = wire, reason
        super().__init__('original_transition_rejected_stop_committed')


def _require(condition):
    if not condition:
        raise RuntimeRefused('invalid_prospective_journal')


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _encoded(value):
    return acquisition.read_json(numeric_wire.encode(value), numeric_wire.MAX_BYTES, exact=True)


def _decoded(value):
    return run_sync(_decoded_steps(value))


def _decoded_steps(value):
    return (yield from numeric_wire.decode_steps((yield from acquisition.canonical_steps(value))))


def _inputs(value):
    return run_sync(_inputs_steps(value))


def _inputs_steps(value):
    row = yield from _decoded_steps(value)
    _require(type(row) is dict and set(row) == {'event_us', 'clock', 'ids', 'names'})
    return V3Inputs(acquisition.ClockBound(**row['clock']), row['event_us'],
        tuple(row['ids']), tuple(tuple(pair) for pair in row['names']))


@dataclass(frozen=True, slots=True)
class JournalEntry:
    wire: bytes

    def __post_init__(self):
        run_sync(self.validate_wire_steps(self.wire))

    @staticmethod
    def validate_wire_steps(wire):
        row = yield from acquisition.read_json_steps(wire, MAX_ENTRY_BYTES, exact=True)
        _require(type(row) is dict and set(row) == {'format', 'owner_id', 'run_id',
            'command_id', 'sequence', 'previous_sha256', 'witness', 'candidate_sha256',
            'candidate_wire'})
        _require(row['format'] == FORMAT)
        for field in ('owner_id', 'run_id', 'command_id'):
            acquisition.uuid(row[field])
        acquisition.counter(row['sequence'], minimum=1)
        if row['previous_sha256'] is not None:
            acquisition.digest(row['previous_sha256'])
        acquisition.digest(row['candidate_sha256'])
        candidate = row['candidate_wire'].encode('utf-8')
        _require(_digest(candidate) == row['candidate_sha256'])
        # The existing bounded numeric decoder independently validates the
        # original model command, including exact integer/binary64 encodings.
        yield from numeric_wire.decode_steps(candidate)
        _require(type(row['witness']) is dict)
        return row

    @classmethod
    def from_wire_steps(cls, wire):
        _require(cls is JournalEntry)
        yield from cls.validate_wire_steps(wire)
        # Construct only after the complete, shared original-byte proof.
        result = object.__new__(cls)
        object.__setattr__(result, 'wire', wire)
        return result

    @classmethod
    async def from_wire_async(cls, wire, *, check=None):
        return await run_async(cls.from_wire_steps(wire), check=check)

    @property
    def sha256(self):
        return _digest(self.wire)

    def to_dict(self):
        return run_sync(self.to_dict_steps())

    def to_dict_steps(self):
        return (yield from acquisition.read_json_steps(self.wire, MAX_ENTRY_BYTES, exact=True))


class TransitionJournal(Protocol):
    async def append(self, entry: JournalEntry, *, expected_sequence: int,
                     expected_sha256: str | None) -> JournalEntry: ...
    async def get(self, command_id: str) -> JournalEntry | None: ...


class SourceArtifacts(Protocol):
    """Resolve by original durable scope and digest, never from request DTOs."""
    def __call__(self, kind: str, sha256: str): ...


def _source(artifacts, kind, sha256):
    return run_sync(_source_steps(artifacts, kind, sha256))


def _source_steps(artifacts, kind, sha256):
    acquisition.digest(sha256)
    if hasattr(artifacts, 'resolve_steps'):
        artifact = yield from artifacts.resolve_steps(kind, sha256)
    else:
        # Existing callers may supply an already resolved, typed artifact map.
        yield None
        artifact = artifacts(kind, sha256)
    expected = {'mark': source.SourceMark, 'history': source.SampledHistory,
                'series': source.SampledCloseSeries}[kind]
    _require(type(artifact) is expected and artifact.sha256 == sha256)
    return artifact


def _witness(candidate):
    original = candidate._witness
    kind = original['kind']
    row = {'kind': kind, 'inputs': _encoded(original['inputs'].to_dict())}
    if kind == 'bootstrap':
        row['config'] = _encoded(original['config'].to_dict())
    elif kind == 'epoch_rollover':
        row['successor_binding'] = original['successor_binding'].to_dict()
    elif kind == 'control':
        row.update(action=original['action'], trip_id=original['trip_id'])
    if kind != 'epoch_rollover':
        for role in ('mark', 'history', 'series'):
            artifact = original.get(role)
            row[role + '_sha256'] = None if artifact is None else artifact.sha256
        _require(original.get('expected_mark_sha256') == row['mark_sha256']
            and original.get('expected_history_sha256') == row['history_sha256'])
    return row


def _replay(row, state, ledger, artifacts):
    return run_sync(_replay_steps(row, state, ledger, artifacts))


def _replay_steps(row, state, ledger, artifacts):
    detached = ledger._proof_snapshot()
    pinned_state = detached._owned_current if state is ledger._owned_current else None if state is None else state._proof_snapshot()
    return _replay_pinned_steps(deepcopy(row), pinned_state, detached, artifacts)


def _replay_pinned_steps(row, state, ledger, artifacts):
    witness = row['witness']
    kind = witness['kind']
    inputs = yield from _inputs_steps(witness['inputs'])
    common = {'kind', 'inputs'}
    if kind == 'epoch_rollover':
        _require(set(witness) == common | {'successor_binding'})
        return (yield from model._pinned_model_steps(model.prepare_epoch_rollover_steps, state,
            SourceBinding(**witness['successor_binding']), inputs, ledger=ledger))
    _require(kind in {'bootstrap', 'protective', 'decision', 'control'})
    allowed = common | {'mark_sha256', 'history_sha256', 'series_sha256'}
    allowed |= {'config'} if kind == 'bootstrap' else {'action', 'trip_id'} if kind == 'control' else set()
    _require(set(witness) == allowed)
    resolved = {}
    for role in ('mark', 'history', 'series'):
        resolved[role] = None if witness[role + '_sha256'] is None else (
            yield from _source_steps(artifacts, role, witness[role + '_sha256']))
    if kind == 'bootstrap':
        _require(state is None and resolved['mark'] is None)
        return (yield from model._pinned_model_steps(model.bootstrap_steps, V3Config.from_dict((yield from _decoded_steps(witness['config']))),
            resolved['history'], resolved['series'],
            expected_history_sha256=witness['history_sha256'], inputs=inputs, ledger=ledger))
    arguments = dict(expected_mark_sha256=witness['mark_sha256'], inputs=inputs, ledger=ledger)
    if kind == 'protective':
        _require(resolved['history'] is None and resolved['series'] is None)
        return (yield from model._pinned_model_steps(model.prepare_protective_steps, state, resolved['mark'], **arguments))
    arguments.update(history=resolved['history'], series=resolved['series'],
        expected_history_sha256=witness['history_sha256'])
    if kind == 'decision':
        return (yield from model._pinned_model_steps(model.prepare_decision_steps, state, resolved['mark'], **arguments))
    return (yield from model._pinned_model_steps(model.prepare_control_steps, state, witness['action'], mark=resolved['mark'],
        trip_id=witness['trip_id'], **arguments))


class ProspectiveRuntime:
    """One owner/run and one retained append; restart uses independent replay.

    The journal must enforce compare-and-swap, owner scope, immutable command
    identity, transactional history retention and fencing.  A network failure or
    absent readback never authorizes a fresh command or assumed rollback.
    """
    def __init__(self, owner_id, run_id, journal: TransitionJournal,
                 artifacts: SourceArtifacts):
        acquisition.uuid(owner_id); acquisition.uuid(run_id)
        self.owner_id, self.run_id = owner_id, run_id
        self._journal, self._artifacts = journal, artifacts
        self._ledger = model.OfflineLedger(owner_id, run_id)
        self._state = None
        self._sequence, self._head_sha256 = 0, None
        self._pending = None
        self._pending_rescue = None
        self._busy = False
        self._restoring = False

    @property
    def state(self):
        return self._state

    @property
    def sequence(self):
        return self._sequence

    @property
    def head_sha256(self):
        return self._head_sha256

    @property
    def pending(self):
        return self._pending is not None

    @property
    def history(self):
        return self._ledger.history

    def history_steps(self):
        return self._ledger.history_steps()

    async def history_async(self, *, check=None):
        return await run_async(self.history_steps(), check=check)

    def _idle(self):
        if self._pending is not None or self._busy:
            raise RuntimePending('original_transition_unresolved')

    def restore(self, entries: Iterable[JournalEntry]):
        """Replay a complete ordered original prefix before new work is allowed.

        A failed restore leaves this instance unusable; construct a fresh
        instance and re-read the exact durable prefix after correcting storage.
        """
        self.begin_restore()
        try:
            self.restore_page(entries)
        except BaseException:
            # Do not allow continuation from a partially inspected prefix.
            raise RuntimeRefused('restore_failed') from None
        else:
            self.finish_restore()
        return self._state

    def begin_restore(self):
        self._idle()
        _require(self._sequence == 0 and self._state is None)
        self._busy = self._restoring = True

    def restore_page(self, entries: Iterable[JournalEntry]):
        return run_sync(self.restore_page_steps(entries))

    def restore_page_steps(self, entries: Iterable[JournalEntry]):
        _require(self._restoring and self._busy)
        for entry in entries:
            yield from self._accept_steps(entry)

    async def restore_page_async(self, entries: Iterable[JournalEntry], *, check=None):
        # A cancelled/failed restore remains busy and cannot admit new work.
        # The service owns the private recovering runtime and final publication.
        return await run_async(self.restore_page_steps(entries), check=check)

    def finish_restore(self):
        _require(self._restoring and self._busy)
        self._busy = self._restoring = False
        return self._state

    def _accept(self, entry):
        return run_sync(self._accept_steps(entry))

    def _accept_steps(self, entry):
        _require(type(entry) is JournalEntry)
        wire = entry.wire
        previous_sequence, previous_head = self._sequence, self._head_sha256
        ledger = self._ledger._proof_snapshot()
        state = ledger._owned_current if self._state is self._ledger._owned_current else None if self._state is None else self._state._proof_snapshot()
        return self._accept_pinned_steps(entry, wire, state, ledger, previous_sequence, previous_head)

    def _accept_pinned_steps(self, entry, wire, state, ledger, previous_sequence, previous_head):
        row = yield from acquisition.read_json_steps(wire, MAX_ENTRY_BYTES, exact=True)
        _require((row['owner_id'], row['run_id']) == (ledger.owner_id, ledger.run_id)
            and acquisition.counter(row['sequence']) == previous_sequence + 1
            and row['previous_sha256'] == previous_head)
        candidate = yield from _replay_pinned_steps(row, state, ledger, self._artifacts)
        _require(candidate._wire == row['candidate_wire'].encode('utf-8'))
        current = (yield from candidate.state.to_dict_steps())['source']
        retained = {(kind, digest) for kind, digest in (
            ('history', current['history_sha256']), ('series', current['close_series_sha256']),
            ('mark', current['last_mark_sha256'])) if digest is not None}
        following_head = _digest(wire)
        def before_commit():
            _require(entry.wire == wire and self._sequence == previous_sequence
                and self._head_sha256 == previous_head
                and (self.owner_id, self.run_id) == (ledger.owner_id, ledger.run_id))
            # Cache maintenance may refuse while this same reader is resolving
            # another dependency. Complete it before the first economic write;
            # an eviction on a failed proof is harmless, a partial head is not.
            if hasattr(self._artifacts, 'retain'):
                self._artifacts.retain(retained)
        pins = {name: artifact.wire for name, artifact in candidate._witness.items()
                if name in ('mark', 'history', 'series') and artifact is not None}
        state = yield from self._ledger._accept_proof_steps(candidate, candidate,
            ledger, source_pins=pins, before_commit=before_commit)
        # No proof step or await is permitted from the first ledger mutation
        # above through this entire state/sequence/head publication tail.
        self._state = state
        # Native command identity/readback provides replay idempotency. Retain
        # only the current kernel memo, not every prior full sealed state. Used
        # identities, acquisition epochs and original assessment history remain.
        # The exact owned OfflineLedger type is required by the pinned kernel;
        # this is cache release, never a state import or economic modification.
        self._ledger._accepted = {candidate._wire: self._state}
        self._sequence += 1
        self._head_sha256 = following_head
        return self._state

    def prepare_bootstrap(self, config, history, series, *, inputs):
        self._idle()
        _require((config.owner_id, config.run_id) == (self.owner_id, self.run_id))
        return model.bootstrap(config, history, series,
            expected_history_sha256=history.sha256, inputs=inputs, ledger=self._ledger)

    def prepare_protective(self, mark, *, inputs):
        self._idle()
        return model.prepare_protective(self._state, mark,
            expected_mark_sha256=mark.sha256, inputs=inputs, ledger=self._ledger)

    def prepare_decision(self, mark, *, inputs, history=None, series=None):
        self._idle()
        return model.prepare_decision(self._state, mark, expected_mark_sha256=mark.sha256,
            inputs=inputs, ledger=self._ledger, history=history, series=series,
            expected_history_sha256=None if history is None else history.sha256)

    def prepare_observation(self, mark, *, inputs, history=None, series=None):
        """Prepare both paper phases at one genuine pre-I/O decision instant.

        A private shadow validates protection before computing the decision.
        The owned ledger is untouched until each original is durably accepted.
        The caller may discard the decision when Stop intervenes after the first
        append.  Database commit time remains separate from decision time; these
        are simulated reference-mark fills, never executable quotes.
        """
        self._idle()
        protective = self.prepare_protective(mark, inputs=inputs)
        shadow = deepcopy(self._ledger)
        protected = shadow.accept(protective)
        if protected.to_dict()['status'] == 'risk_halted':
            return protective, None
        decision = model.prepare_decision(protected, mark,
            expected_mark_sha256=mark.sha256, inputs=inputs, ledger=shadow,
            history=history, series=series,
            expected_history_sha256=None if history is None else history.sha256)
        return protective, decision

    def prepare_control(self, action, inputs, **arguments):
        self._idle()
        return model.prepare_control(self._state, action, inputs, ledger=self._ledger, **arguments)

    def prepare_epoch_rollover(self, binding, inputs):
        self._idle()
        return model.prepare_epoch_rollover(self._state, binding, inputs, ledger=self._ledger)

    async def submit(self, candidate, *, command_id, rescue_factory=None):
        self._idle()
        acquisition.uuid(command_id)
        _require(type(candidate) is model.V3Candidate)
        candidate.__post_init__()
        after = candidate.state.to_dict()
        _require((after['owner_id'], after['run_id']) == (self.owner_id, self.run_id))
        self._ledger.check(candidate.transition['before'], self.owner_id, self.run_id)
        row = {'format': FORMAT, 'owner_id': self.owner_id, 'run_id': self.run_id,
            'command_id': command_id, 'sequence': str(self._sequence + 1),
            'previous_sha256': self._head_sha256, 'witness': _witness(candidate),
            'candidate_sha256': _digest(candidate._wire),
            'candidate_wire': candidate._wire.decode('utf-8')}
        entry = JournalEntry(acquisition.canonical(row))
        # Prove that the independent original artifact reader can reproduce the
        # candidate before handing an immutable operation to storage.
        replay = _replay(row, self._state, self._ledger, self._artifacts)
        _require(replay._wire == candidate._wire)
        rescue = None
        if rescue_factory is not None:
            # This shadow accepts the genuine reproduced candidate, never its
            # JSON after-mirror. Prove a fitting conditional Stop BEFORE handing
            # either original to native storage; failure leaves the prior head
            # and its already retained Stop available.
            shadow = ProspectiveRuntime(self.owner_id, self.run_id, self._journal,
                lambda kind, digest: self._artifacts(kind, digest))
            shadow._ledger = deepcopy(self._ledger)
            shadow._state = shadow._ledger.accept(replay)
            shadow._ledger._accepted = {replay._wire: shadow._state}
            shadow._sequence, shadow._head_sha256 = self._sequence + 1, entry.sha256
            rescue = rescue_factory(shadow, entry)
            _require(type(rescue) is JournalEntry)
            rescue_row = rescue.to_dict()
            _require((rescue_row['owner_id'], rescue_row['run_id'], rescue_row['sequence'],
                rescue_row['previous_sha256'], rescue_row['witness']['kind'],
                rescue_row['witness'].get('action')) == (self.owner_id, self.run_id,
                    str(shadow.sequence + 1), entry.sha256, 'control', 'stop'))
            shadow._accept(rescue)
            _require(shadow.state.to_dict()['status'] == 'stopped')
        self._pending_rescue = rescue
        self._pending, self._busy = entry, True
        try:
            arguments = {'expected_sequence': self._sequence, 'expected_sha256': self._head_sha256}
            if rescue is not None:
                arguments.update(rescue_wire=rescue.wire, rescue_sha256=rescue.sha256)
            original = await self._journal.append(entry, **arguments)
            return self._finish(original)
        except JournalRejected as error:
            self._reject(error)
        except BaseException:
            # Preserve cancellation as well as unknown database acknowledgments.
            # The caller must reconcile this original command before continuing.
            raise RuntimePending('original_transition_unresolved') from None
        finally:
            self._busy = False

    def _finish(self, original):
        _require(type(original) is JournalEntry and original.wire == self._pending.wire)
        state = self._accept(original)
        self._pending = None
        self._pending_rescue = None
        return state

    def _reject(self, error):
        if (self._pending is None or error.wire != self._pending.wire
            or error.reason != 'stop_committed'):
            raise RuntimePending('original_rejection_mismatch') from None
        self._pending = None
        self._pending_rescue = None
        raise error

    def _exclude(self, error):
        if self._pending is None or error.wire != self._pending.wire:
            raise RuntimePending('original_exclusion_mismatch') from None
        row = self._pending.to_dict()
        if (UUID(row['command_id']).version != 4 or
            acquisition.counter(row['sequence']) - 1 > error.frozen_sequence):
            raise RuntimePending('original_exclusion_mismatch') from None
        self._pending = None
        self._pending_rescue = None
        raise error

    async def reconcile(self):
        if self._busy:
            raise RuntimePending('original_transition_busy')
        _require(self._pending is not None)
        self._busy = True
        try:
            # Protocol18 resolves by exact retained bytes, not an absence-only
            # getter. Legacy fixture journals keep their original get contract.
            if hasattr(self._journal, 'resolve'):
                arguments = {} if self._pending_rescue is None else {
                    'rescue_wire': self._pending_rescue.wire,
                    'rescue_sha256': self._pending_rescue.sha256}
                original = await self._journal.resolve(self._pending, **arguments)
            else:
                original = await self._journal.get(self._pending.to_dict()['command_id'])
            if original is None:
                raise RuntimePending('original_transition_not_observed')
            return self._finish(original)
        except JournalRejected as error:
            self._reject(error)
        except JournalExcluded as error:
            self._exclude(error)
        except BaseException:
            raise RuntimePending('original_transition_unresolved') from None
        finally:
            self._busy = False
