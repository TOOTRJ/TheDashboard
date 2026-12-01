"""Original-byte protocol18 fixture; never connects to a provider or database."""
from uuid import UUID

from tests.test_prospective_runtime import MemoryJournal
from tests.test_prospective_source_v3 import OWNER, RUN, END
from vonneumann.core.prospective_capacity import NORMAL_LIMIT_BYTES, TERMINAL_RESERVE_BYTES
from vonneumann.core.prospective_runtime import JournalClosing, JournalExcluded
from vonneumann.core.prospective_terminal import TerminalBundle
from vonneumann.core.prospective_runtime import JournalEntry

_HELD = None


async def genuine_held():
    global _HELD
    if _HELD is None:
        from tools.measure_prospective_capacity import genuine_held_prefix
        _HELD = await genuine_held_prefix(native_uuid4=True)
    return _HELD


class NativeJournal(MemoryJournal):
    def __init__(self, entries=()):
        super().__init__()
        self.rows = list(entries)
        self.by_id = {entry.to_dict()['command_id']: entry for entry in entries}
        self.controls, self.closing = [], None
        self.calls = {'begin': 0, 'prepare': 0, 'apply': 0, 'scan': 0}
        self.accounted = 512 + sum(len(entry.wire) + 512 for entry in entries)
        self.now_us = (END + 10) * 1_000_000
        self.expiry_us = self.now_us + 2 * 86400 * 1_000_000
        self.lose_prepare = self.lose_apply = False
        self.drop_prepare = self.drop_apply = False
        self.closed = False
        self.rescue = None
        self.rescue_hashes = {}

    async def head(self):
        return {'owner_id': OWNER, 'run_id': RUN, 'protocol': 18,
            'sequence': len(self.rows), 'sha256': self.rows[-1].sha256 if self.rows else None,
            'bytes': self.accounted, 'accounted_bytes': self.accounted,
            'normal_limit': NORMAL_LIMIT_BYTES, 'reserve_bytes': TERMINAL_RESERVE_BYTES,
            'phase': 'open' if self.closing is None else self.closing['phase'],
            'expires_at_us': self.expiry_us, 'db_now_us': self.now_us}

    async def control(self, request_id, action):
        for original in self.controls:
            if original['request_id'] == request_id:
                if original['action'] != action:
                    raise ValueError('control_conflict')
                return original
        if self.closing is not None:
            raise JournalClosing('native_closing')
        row = {'owner_id': OWNER, 'run_id': RUN, 'request_id': request_id,
            'action': action, 'sequence': len(self.controls) + 1}
        self.controls.append(row)
        self.accounted += 512
        if action == 'stop' and self.rows:
            self._fence(request_id, 'owner_stop')
        return row

    def _fence(self, request_id, reason):
        if self.closing is None:
            self.closing = {'owner_id': OWNER, 'run_id': RUN, 'protocol': 18,
                'request_id': request_id, 'reason': reason, 'phase': 'closing',
                'frozen_sequence': len(self.rows),
                'frozen_sha256': self.rows[-1].sha256 if self.rows else None,
                'bundle_wire': None, 'bundle_sha256': None}
            self.accounted += 1024
        return dict(self.closing)

    async def begin_close(self, request_id, reason):
        self.calls['begin'] += 1
        if self.closing is None:
            if not self.controls or self.controls[-1]['request_id'] != request_id:
                self.controls.append({'owner_id': OWNER, 'run_id': RUN, 'request_id': request_id,
                    'action': 'stop', 'sequence': len(self.controls) + 1})
                self.accounted += 512
            self._fence(request_id, reason)
        return dict(self.closing)

    async def get_closing(self):
        return None if self.closing is None else dict(self.closing)

    async def latest_control(self):
        return self.controls[-1] if self.controls else None

    async def append(self, entry, *, rescue_wire=None, rescue_sha256=None, **expected):
        if entry.to_dict()['command_id'] not in self.by_id and self.closing is not None:
            raise JournalClosing('native_closing')
        command_id = entry.to_dict()['command_id']
        if command_id in self.rescue_hashes and self.rescue_hashes[command_id] != rescue_sha256:
            raise ValueError('original_rescue_conflict')
        first = command_id not in self.by_id
        if rescue_wire is not None:
            rescue = JournalEntry(rescue_wire)
            if rescue.sha256 != rescue_sha256 or rescue.to_dict()['previous_sha256'] != entry.sha256:
                raise ValueError('invalid_rescue_original')
        original = await super().append(entry, **expected)
        if first:
            self.accounted += len(entry.wire) + 512
            if rescue_wire is not None:
                self.accounted += len(rescue_wire)+512 - (0 if self.rescue is None else len(self.rescue['wire'])+512)
                self.rescue_hashes[command_id] = rescue_sha256
                self.rescue = {'head_sequence': len(self.rows), 'head_sha256': entry.sha256,
                    'wire': rescue_wire, 'sha256': rescue_sha256}
        return original

    async def get_rescue(self):
        return None if self.rescue is None else dict(self.rescue)

    async def scan(self, after_sequence=0, limit=25):
        self.calls['scan'] += 1
        return self.rows[after_sequence:after_sequence + min(limit, 25)]

    async def resolve(self, entry, *, rescue_wire=None, rescue_sha256=None):
        original = await self.get(entry.to_dict()['command_id'])
        if original is not None:
            if original.wire != entry.wire:
                raise ValueError('original_conflict')
            if entry.to_dict()['command_id'] in self.rescue_hashes and self.rescue_hashes[
                    entry.to_dict()['command_id']] != rescue_sha256:
                raise ValueError('original_rescue_conflict')
            return original
        if self.closing is not None and UUID(entry.to_dict()['command_id']).version == 4:
            raise JournalExcluded(entry.wire, self.closing['request_id'],
                self.closing['frozen_sequence'], self.closing['frozen_sha256'])
        return None

    async def prepare_terminal(self, request_id, wire, digest):
        self.calls['prepare'] += 1
        bundle = TerminalBundle(wire)
        if self.closing is None or request_id != self.closing['request_id'] or bundle.sha256 != digest:
            raise ValueError('terminal_scope')
        if self.drop_prepare:
            raise TimeoutError()
        if self.closing['bundle_wire'] is None:
            self.closing.update(bundle_wire=wire, bundle_sha256=digest, phase='prepared')
            self.accounted += len(wire) + 512
        if self.lose_prepare:
            self.lose_prepare = False
            raise TimeoutError()
        return dict(self.closing)

    async def apply_terminal(self, request_id, digest):
        self.calls['apply'] += 1
        if self.closing is None or (request_id, digest) != (self.closing['request_id'], self.closing['bundle_sha256']):
            raise ValueError('terminal_original')
        if self.drop_apply:
            raise TimeoutError()
        if self.closing['phase'] != 'applied':
            bundle = TerminalBundle(self.closing['bundle_wire'])
            for entry in bundle.entries:
                await MemoryJournal.append(self, entry, expected_sequence=len(self.rows),
                    expected_sha256=self.rows[-1].sha256 if self.rows else None)
                self.accounted += len(entry.wire) + 512
            self.closing['phase'] = 'applied'
        if self.lose_apply:
            self.lose_apply = False
            raise TimeoutError()
        return dict(self.closing)

    async def close(self):
        self.closed = True
