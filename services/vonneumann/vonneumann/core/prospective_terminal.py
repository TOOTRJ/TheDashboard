"""Original terminal bundles for the native protocol-18 closing fence.

A bundle is a pure, replayable continuation from one verified frozen head. It
contains no provider operation or state-import authority. Native storage pins
one immutable prepared original and applies its zero, one or two entries in a
single transaction; restart consumes those same clocks and bytes.
"""
from __future__ import annotations

import base64
from copy import deepcopy
from dataclasses import dataclass
import hashlib
from uuid import UUID

from . import prospective_runtime as core
from ..market import provider_acquisition_v3 as acquisition
from ..research import numeric_wire, prospective_ga_v3_model as model
from ..research.prospective_ga_v3_policy import SourceBinding, V3Inputs

FORMAT = 'dashboard-paper-terminal-bundle-v1'
MAX_BUNDLE_BYTES = 1_400_000


def _require(value):
    if not value:
        raise core.RuntimeRefused('invalid_terminal_bundle')


def terminal_id(owner_id, run_id, closing_request_id, slot):
    for value in (owner_id, run_id, closing_request_id):
        acquisition.uuid(value)
    _require(slot in ('rollover', 'stop'))
    raw = bytearray(hashlib.sha256(('dashboard-paper-terminal-v1/' + owner_id + '/' +
        run_id + '/' + closing_request_id + '/' + slot).encode('utf-8')).digest()[:16])
    raw[6] = (raw[6] & 15) | 128
    raw[8] = (raw[8] & 63) | 128
    return str(UUID(bytes=bytes(raw)))


def rescue_id(owner_id, run_id, head_sha256):
    for value in (owner_id, run_id):
        acquisition.uuid(value)
    acquisition.digest(head_sha256)
    raw = bytearray(hashlib.sha256(('dashboard-paper-rescue-v1/' + owner_id + '/' +
        run_id + '/' + head_sha256 + '/stop').encode('utf-8')).digest()[:16])
    raw[6] = (raw[6] & 15) | 128
    raw[8] = (raw[8] & 63) | 128
    return str(UUID(bytes=bytes(raw)))


def _entry(candidate, owner_id, run_id, command_id, sequence, previous_sha256):
    return core.JournalEntry(acquisition.canonical({
        'format': core.FORMAT, 'owner_id': owner_id, 'run_id': run_id,
        'command_id': command_id, 'sequence': str(sequence),
        'previous_sha256': previous_sha256, 'witness': core._witness(candidate),
        'candidate_sha256': hashlib.sha256(candidate._wire).hexdigest(),
        'candidate_wire': candidate._wire.decode('utf-8')}))


@dataclass(frozen=True, slots=True)
class TerminalBundle:
    wire: bytes

    def __post_init__(self):
        value = acquisition.read_json(self.wire, MAX_BUNDLE_BYTES, exact=True, numeric=True)
        acquisition.fields(value, {'format', 'owner_id', 'run_id', 'closing_request_id',
            'frozen_sequence', 'frozen_sha256', 'entries'})
        _require(value['format'] == FORMAT)
        for field in ('owner_id', 'run_id', 'closing_request_id'):
            acquisition.uuid(value[field])
        sequence = value['frozen_sequence']
        _require(type(sequence) is int and 0 <= sequence <= 2**63 - 1)
        previous = value['frozen_sha256']
        if sequence == 0:
            _require(previous is None)
        else:
            acquisition.digest(previous)
        _require(type(value['entries']) is list and len(value['entries']) <= 2
            and (len(value['entries']) > 0) == (sequence > 0))
        for index, encoded in enumerate(value['entries']):
            _require(type(encoded) is str)
            original = core.JournalEntry(base64.b64decode(encoded, validate=True))
            row = original.to_dict()
            _require((row['owner_id'], row['run_id']) == (value['owner_id'], value['run_id'])
                and row['sequence'] == str(sequence + 1) and row['previous_sha256'] == previous)
            last = index == len(value['entries']) - 1
            cached_stop = len(value['entries']) == 1 and sequence > 0 and row['command_id'] == rescue_id(
                value['owner_id'], value['run_id'], value['frozen_sha256'])
            _require(row['witness']['kind'] == ('control' if last else 'epoch_rollover')
                and (cached_stop or row['command_id'] == terminal_id(value['owner_id'], value['run_id'],
                    value['closing_request_id'], 'stop' if last else 'rollover')))
            if last:
                _require(row['witness']['action'] == 'stop')
                _require(numeric_wire.decode(row['candidate_wire'].encode('utf-8'))[
                    'transition']['after']['status'] == 'stopped')
            sequence, previous = sequence + 1, original.sha256

    @property
    def sha256(self):
        return hashlib.sha256(self.wire).hexdigest()

    def to_dict(self):
        return acquisition.read_json(self.wire, MAX_BUNDLE_BYTES, exact=True, numeric=True)

    @property
    def entries(self):
        return tuple(core.JournalEntry(base64.b64decode(value, validate=True))
            for value in self.to_dict()['entries'])


def prepare_terminal(runtime, closing_request_id, binding, *, rollover_inputs=None, stop_inputs=None):
    """Prepare genuine supplied clocks against an independently verified head.

    The caller first acquires the native closing fence and reconciles any pending
    ordinary original. Only a shadow ledger changes during this pure operation.
    """
    runtime._idle()
    _require(not runtime._restoring and type(binding) is SourceBinding)
    acquisition.uuid(closing_request_id)
    _require((binding.owner_id, binding.run_id) == (runtime.owner_id, runtime.run_id))
    entries = []
    if runtime.state is not None:
        _require(runtime.state.to_dict()['status'] != 'stopped' and type(stop_inputs) is V3Inputs)
        ledger, state = deepcopy(runtime._ledger), runtime.state
        sequence, previous = runtime.sequence, runtime.head_sha256
        current = SourceBinding(**state.to_dict()['source']['current_binding'])
        if current != binding:
            _require(type(rollover_inputs) is V3Inputs)
            candidate = model.prepare_epoch_rollover(state, binding, rollover_inputs, ledger=ledger)
            original = _entry(candidate, runtime.owner_id, runtime.run_id,
                terminal_id(runtime.owner_id, runtime.run_id, closing_request_id, 'rollover'),
                sequence + 1, previous)
            entries.append(original)
            state = ledger.accept(candidate)
            sequence, previous = sequence + 1, original.sha256
        else:
            _require(rollover_inputs is None)
        candidate = model.prepare_control(state, 'stop', stop_inputs, ledger=ledger)
        entries.append(_entry(candidate, runtime.owner_id, runtime.run_id,
            terminal_id(runtime.owner_id, runtime.run_id, closing_request_id, 'stop'),
            sequence + 1, previous))
    else:
        _require(runtime.sequence == 0 and runtime.head_sha256 is None
            and rollover_inputs is None and stop_inputs is None)
    return TerminalBundle(acquisition.canonical({'format': FORMAT,
        'owner_id': runtime.owner_id, 'run_id': runtime.run_id,
        'closing_request_id': closing_request_id, 'frozen_sequence': runtime.sequence,
        'frozen_sha256': runtime.head_sha256,
        'entries': [base64.b64encode(item.wire).decode('ascii') for item in entries]}))


def prepare_rescue(runtime, inputs):
    """One genuine conditional Stop for this exact admitted after-head.

    Its clock is the actual preparation time, not a claim about a future owner
    request. The later native Stop/fence retains its own genuine request time.
    No newer acquisition epoch or market observation is needed to apply this
    original after a process restart.
    """
    runtime._idle()
    _require(runtime.state is not None and runtime.state.to_dict()['status'] != 'stopped')
    candidate = runtime.prepare_control('stop', inputs)
    return _entry(candidate, runtime.owner_id, runtime.run_id,
        rescue_id(runtime.owner_id, runtime.run_id, runtime.head_sha256),
        runtime.sequence + 1, runtime.head_sha256)


def terminal_from_rescue(runtime, closing_request_id, rescue):
    """Wrap exact retained Stop bytes without making a new model command."""
    runtime._idle()
    _require(type(rescue) is core.JournalEntry and runtime.state is not None)
    acquisition.uuid(closing_request_id)
    row = rescue.to_dict()
    _require(row['command_id'] == rescue_id(runtime.owner_id, runtime.run_id, runtime.head_sha256)
        and (row['owner_id'], row['run_id'], row['sequence'], row['previous_sha256']) ==
        (runtime.owner_id, runtime.run_id, str(runtime.sequence + 1), runtime.head_sha256))
    return TerminalBundle(acquisition.canonical({'format': FORMAT,
        'owner_id': runtime.owner_id, 'run_id': runtime.run_id,
        'closing_request_id': closing_request_id, 'frozen_sequence': runtime.sequence,
        'frozen_sha256': runtime.head_sha256,
        'entries': [base64.b64encode(rescue.wire).decode('ascii')]}))


def verify_terminal(runtime, bundle):
    """Validate all original entries before replacing the owned runtime.

    No state dictionary is imported. A corrupt second entry leaves the original
    runtime untouched, and original identities/history remain in the shadow.
    """
    runtime._idle()
    _require(type(bundle) is TerminalBundle and not runtime._restoring)
    value = bundle.to_dict()
    _require((value['owner_id'], value['run_id'], value['frozen_sequence'], value['frozen_sha256']) ==
        (runtime.owner_id, runtime.run_id, runtime.sequence, runtime.head_sha256))
    following = core.ProspectiveRuntime(runtime.owner_id, runtime.run_id,
        runtime._journal, runtime._artifacts)
    following._ledger = deepcopy(runtime._ledger)
    following._state = runtime.state
    following._sequence, following._head_sha256 = runtime.sequence, runtime.head_sha256
    for original in bundle.entries:
        following._accept(original)
    _require(following.state is None or following.state.to_dict()['status'] == 'stopped')
    return following
