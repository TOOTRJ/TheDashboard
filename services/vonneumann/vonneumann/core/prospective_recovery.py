"""Explicit resource limits for full original-byte verification and replay.

These limits do not authenticate a checkpoint or permit a partial state import.
Exhaustion closes native admission and requires an operator-owned continuation
or new-run succession; no missing market observation is recreated.
"""
from __future__ import annotations

from dataclasses import dataclass
import time


class RecoveryLimit(RuntimeError):
    def __init__(self, reason):
        if reason not in ('recovery_time_limit', 'recovery_byte_limit',
                'recovery_page_limit', 'recovery_entry_limit'):
            raise ValueError('invalid_recovery_limit')
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True, slots=True)
class RecoveryPolicy:
    max_seconds: int = 900
    max_bytes: int = 128 * 1024 * 1024
    max_pages: int = 4096
    max_entries: int = 1024

    def __post_init__(self):
        for value in (self.max_seconds, self.max_bytes, self.max_pages, self.max_entries):
            if type(value) is not int:
                raise ValueError('invalid_recovery_policy')
        if not (1 <= self.max_seconds <= 1800 and 1024 <= self.max_bytes <= 1024**3
                and 1 <= self.max_pages <= 100_000 and 2 <= self.max_entries <= 100_000):
            raise ValueError('invalid_recovery_policy')

    def to_dict(self):
        return {'method': 'full_original_verification_and_replay',
            'checkpoint_import': False, 'max_seconds': self.max_seconds,
            'max_bytes': self.max_bytes, 'max_pages': self.max_pages,
            'max_entries': self.max_entries}


class RecoveryBudget:
    def __init__(self, policy, *, monotonic=time.monotonic):
        if type(policy) is not RecoveryPolicy:
            raise ValueError('invalid_recovery_policy')
        self.policy, self.monotonic = policy, monotonic
        self.started = monotonic()
        self.bytes = self.pages = self.entries = 0
        self.reason = None

    def check(self, *, bytes=0, pages=0, entries=0):
        for value in (bytes, pages, entries):
            if type(value) is not int or value < 0:
                raise ValueError('invalid_recovery_measurement')
        self.bytes += bytes
        self.pages += pages
        self.entries += entries
        checks = ((self.monotonic() - self.started > self.policy.max_seconds, 'recovery_time_limit'),
            (self.bytes > self.policy.max_bytes, 'recovery_byte_limit'),
            (self.pages > self.policy.max_pages, 'recovery_page_limit'),
            (self.entries > self.policy.max_entries, 'recovery_entry_limit'))
        for exhausted, reason in checks:
            if exhausted:
                self.reason = reason
                raise RecoveryLimit(reason)

    def to_dict(self):
        return {**self.policy.to_dict(), 'elapsed_seconds': max(0, self.monotonic() - self.started),
            'fetched_wire_bytes': self.bytes, 'pages': self.pages,
            'replayed_entries': self.entries, 'limit_reason': self.reason}
