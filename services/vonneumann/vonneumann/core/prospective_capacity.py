"""Independent logical capacity calculations; never storage authorization.

The native dispatcher must enforce these charges atomically under its run lock.
Fixed row charges are a policy budget, not PostgreSQL/index/TOAST size estimates.
Representative projections cannot replace exact admission or terminal fencing.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib

MIB = 1024 * 1024
RUN_LIMIT_BYTES = 1024 * MIB
ROW_BYTES = 512
CLOSING_BYTES = 1024
PREPARED_ROW_BYTES = 512
MAX_ENTRY_BYTES = 512 * 1024
MAX_SOURCE_BYTES = MIB
MAX_ARTIFACT_BYTES = 8 * MIB
MAX_PREPARED_BYTES = 1_400_000
MAX_TERMINAL_ENTRIES = 1
MAX_RESCUE_CHARGE = MAX_ENTRY_BYTES + ROW_BYTES
TERMINAL_RESERVE_BYTES = 3 * MIB
DERIVED_TERMINAL_BYTES = (MAX_PREPARED_BYTES + PREPARED_ROW_BYTES + CLOSING_BYTES
    + ROW_BYTES + MAX_TERMINAL_ENTRIES * (MAX_ENTRY_BYTES + ROW_BYTES) + MAX_RESCUE_CHARGE)
NORMAL_LIMIT_BYTES = RUN_LIMIT_BYTES - TERMINAL_RESERVE_BYTES
# One seal, history/series recipes, provider packet and mark recipe. This is a
# bound on one currently maintained feed pipeline, not permission to finish it
# after a native closing fence. Economic preparation adds at most two entries.
MAX_COLLECTION_BYTES = 2 * MAX_SOURCE_BYTES + 3 * MAX_ARTIFACT_BYTES + 5 * ROW_BYTES
MAX_ITERATION_BYTES = MAX_COLLECTION_BYTES + 2 * (MAX_ENTRY_BYTES + ROW_BYTES) + MAX_RESCUE_CHARGE
KINDS = {'entries': MAX_ENTRY_BYTES, 'rejections': MAX_ENTRY_BYTES,
    'sources': MAX_SOURCE_BYTES, 'artifacts': MAX_ARTIFACT_BYTES}


class CapacityRefused(ValueError):
    pass


def _int(value, *, maximum=RUN_LIMIT_BYTES, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise CapacityRefused('invalid_capacity_integer')
    return value


def insert_charge(kind, wire_bytes=0):
    """Full logical charge of one NEW row; duplicate readback is not insertion."""
    if kind == 'controls':
        if wire_bytes != 0 or type(wire_bytes) is not int:
            raise CapacityRefused('control_has_no_wire_charge')
        return ROW_BYTES
    if kind not in KINDS:
        raise CapacityRefused('unknown_capacity_kind')
    return _int(wire_bytes, maximum=KINDS[kind], minimum=1) + ROW_BYTES


@dataclass(frozen=True, slots=True)
class WireTotals:
    rows: int
    wire_bytes: int

    def validate(self, maximum):
        _int(self.rows); _int(self.wire_bytes)
        if (self.rows == 0) != (self.wire_bytes == 0) or not self.rows <= self.wire_bytes <= self.rows * maximum:
            raise CapacityRefused('inconsistent_wire_inventory')
        return self.wire_bytes + self.rows * ROW_BYTES


@dataclass(frozen=True, slots=True)
class Inventory:
    entries: WireTotals
    rejections: WireTotals
    sources: WireTotals
    artifacts: WireTotals
    controls: int
    closing: bool = False
    prepared_bytes: int = 0
    rescue_bytes: int = 0

    def reconcile(self, *, stored_accounted_bytes, stored_raw_bytes=None):
        """Compare an independent original-row aggregate with native accounting.

        Caller must obtain one consistent authorized snapshot. These values do
        not attest scope, freshness, absence of other writers or database state.
        V18's native bytes means accounted bytes. A historical raw-wire receipt
        can be compared separately; raw bytes are always independently derived.
        """
        _int(self.controls)
        if type(self.closing) is not bool:
            raise CapacityRefused('invalid_closing_flag')
        _int(self.prepared_bytes, maximum=MAX_PREPARED_BYTES)
        _int(self.rescue_bytes, maximum=MAX_ENTRY_BYTES)
        if self.prepared_bytes and not self.closing:
            raise CapacityRefused('prepared_requires_closing')
        raw = 0; accounted = ROW_BYTES + self.controls * ROW_BYTES
        for kind, maximum in KINDS.items():
            value = getattr(self, kind)
            if type(value) is not WireTotals:
                raise CapacityRefused('typed_wire_totals_required')
            accounted += value.validate(maximum); raw += value.wire_bytes
        accounted += CLOSING_BYTES if self.closing else 0
        accounted += self.prepared_bytes + PREPARED_ROW_BYTES if self.prepared_bytes else 0
        accounted += self.rescue_bytes + ROW_BYTES if self.rescue_bytes else 0
        _int(raw); _int(accounted)
        if ((stored_raw_bytes is not None and raw != _int(stored_raw_bytes))
            or accounted != _int(stored_accounted_bytes)):
            raise CapacityRefused('native_capacity_counter_mismatch')
        return {'raw_bytes': raw, 'accounted_bytes': accounted,
            'normal_limit_bytes': NORMAL_LIMIT_BYTES,
            'normal_remaining_bytes': max(0, NORMAL_LIMIT_BYTES-accounted),
            'terminal_reserve_bytes': TERMINAL_RESERVE_BYTES,
            'physical_storage_verified': False}


def ordinary_fits(accounted_bytes, kind, wire_bytes=0, *, phase):
    _int(accounted_bytes)
    if phase not in ('open', 'closing', 'prepared', 'applied'):
        raise CapacityRefused('unknown_capacity_phase')
    charge = insert_charge(kind, wire_bytes)
    return phase == 'open' and accounted_bytes + charge <= NORMAL_LIMIT_BYTES


def collection_capacity(head, *, required_authority_us):
    """Conservative preflight for one bounded pipeline, not native permission.

    The journal separately verifies scope/body hash. Native post-lock admission
    remains authoritative, including under concurrent control or data writes.
    A supplied closing-time window is an operating policy, not a promise that
    network or database service will be available before credential expiry.
    """
    if type(head) is not dict or type(head.get('protocol')) is not int or head['protocol'] != 18:
        raise CapacityRefused('matched_native_capacity_protocol_required')
    if head.get('phase') not in ('open', 'closing', 'prepared', 'applied'):
        raise CapacityRefused('unknown_capacity_phase')
    accounted = _int(head.get('accounted_bytes'))
    if (_int(head.get('normal_limit')) != NORMAL_LIMIT_BYTES
        or _int(head.get('reserve_bytes')) != TERMINAL_RESERVE_BYTES):
        raise CapacityRefused('native_capacity_policy_mismatch')
    expiry = _int(head.get('expires_at_us'), maximum=2**63-1, minimum=1)
    clock = _int(head.get('db_now_us'), maximum=2**63-1)
    required = _int(required_authority_us, maximum=7*86400*1_000_000, minimum=1)
    remaining = max(0, NORMAL_LIMIT_BYTES-accounted)
    authority = max(0, expiry-clock)
    reason = ('native_closing' if head['phase'] != 'open' else
        'credential_deadline' if authority < required else
        'normal_capacity' if remaining < MAX_ITERATION_BYTES else 'within_envelope')
    return {'can_collect': reason == 'within_envelope', 'reason': reason,
        'normal_remaining_bytes': remaining, 'authority_remaining_us': authority}


def terminal_charge(entry_wire_bytes, prepared_wire_bytes, *, cached_rescue_bytes):
    """Total bounded closing allocation INCLUDING the already charged cache.

    Production v18 admits one cached Stop, not a newly prepared rollover pair.
    A cache charged below the normal cap is not charged again by terminal writes.
    """
    if type(entry_wire_bytes) is not tuple or not 0 <= len(entry_wire_bytes) <= MAX_TERMINAL_ENTRIES:
        raise CapacityRefused('one_cached_terminal_entry_required')
    charge = (_int(prepared_wire_bytes, maximum=MAX_PREPARED_BYTES, minimum=1)
        + PREPARED_ROW_BYTES + CLOSING_BYTES + ROW_BYTES)
    charge += sum(insert_charge('entries', value) for value in entry_wire_bytes)
    cached = _int(cached_rescue_bytes, maximum=MAX_ENTRY_BYTES)
    if (len(entry_wire_bytes) == 0 and cached != 0) or (len(entry_wire_bytes) == 1
        and cached != entry_wire_bytes[0]):
        raise CapacityRefused('terminal_must_reuse_exact_cached_wire')
    charge += cached+ROW_BYTES if cached else 0
    if charge > DERIVED_TERMINAL_BYTES or DERIVED_TERMINAL_BYTES > TERMINAL_RESERVE_BYTES:
        raise CapacityRefused('terminal_reserve_exceeded')
    return charge


def rescue_append_delta(entry_wire_bytes, *, old_rescue_bytes, new_rescue_bytes):
    """Atomic accounting delta; only a superseded DERIVED cache is reclaimed."""
    old = _int(old_rescue_bytes, maximum=MAX_ENTRY_BYTES)
    new = _int(new_rescue_bytes, maximum=MAX_ENTRY_BYTES, minimum=1)
    return insert_charge('entries', entry_wire_bytes) + new-old + (ROW_BYTES if old == 0 else 0)


def rescue_append_fits(accounted_bytes, entry_wire_bytes, *, old_rescue_bytes,
        new_rescue_bytes, phase):
    _int(accounted_bytes)
    if phase not in ('open', 'closing', 'prepared', 'applied'):
        raise CapacityRefused('unknown_capacity_phase')
    delta = rescue_append_delta(entry_wire_bytes, old_rescue_bytes=old_rescue_bytes,
        new_rescue_bytes=new_rescue_bytes)
    return phase == 'open' and 0 <= accounted_bytes+delta <= NORMAL_LIMIT_BYTES


def append_identity(entry_wire, rescue_wire):
    """The immutable hash pair native idempotency retains after cache replacement.

    These are commitments to exact original bytes, not authentication or a new
    server-request-hash spelling. Scope/head/command IDs are inside those wires.
    """
    if (type(entry_wire) is not bytes or type(rescue_wire) is not bytes
        or not 1 <= len(entry_wire) <= MAX_ENTRY_BYTES
        or not 1 <= len(rescue_wire) <= MAX_ENTRY_BYTES):
        raise CapacityRefused('bounded_original_wires_required')
    return {'entry_sha256': hashlib.sha256(entry_wire).hexdigest(),
        'rescue_sha256': hashlib.sha256(rescue_wire).hexdigest()}


def representative_projection(*, sample_seconds, source_bytes_per_sample,
        economic_bytes_per_sample, warmup_minutes=915, evaluation_minutes=60):
    """Exact-rational planning only; caller supplies measured representative sizes.

    Sampling attempts, failures, history recipes, CPU time and physical storage
    are not invented by this arithmetic. Include their charges in the supplied
    measurements or report them separately. This is not a worst-case guarantee.
    """
    _int(sample_seconds, maximum=3600, minimum=1)
    _int(source_bytes_per_sample, maximum=MAX_COLLECTION_BYTES, minimum=1)
    _int(economic_bytes_per_sample, maximum=2*(MAX_ENTRY_BYTES+ROW_BYTES), minimum=1)
    _int(warmup_minutes, maximum=10080, minimum=915)
    _int(evaluation_minutes, maximum=10080, minimum=60)
    samples_warmup = Fraction(warmup_minutes*60, sample_seconds)
    samples_evaluation = Fraction(evaluation_minutes*60, sample_seconds)
    bytes_to_first = ((samples_warmup+samples_evaluation)*source_bytes_per_sample
        + samples_evaluation*economic_bytes_per_sample)
    hourly = Fraction(3600, sample_seconds)*(source_bytes_per_sample+economic_bytes_per_sample)
    def ratio(value): return {'numerator': value.numerator, 'denominator': value.denominator}
    return {'sample_seconds': sample_seconds, 'seeded_bytes_per_hour': ratio(hourly),
        'bytes_to_first_evaluation': ratio(bytes_to_first),
        'qualifying_minutes': warmup_minutes+evaluation_minutes,
        'representative_only': True, 'hosted_cadence_verified': False,
        'physical_storage_verified': False, 'admission_authorized': False}
