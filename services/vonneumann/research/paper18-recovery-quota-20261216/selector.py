"""Reviewed-source candidate for one private, offline protocol18 input curation.

Importing this module reads no files, imports no worker code and starts nothing.
The CLI's private-input path must not be invoked before root source review.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import tempfile
from uuid import UUID

ROOT = Path('/Users/redjester/Projects/Next/TheDashboard')
PRIVATE = ROOT / 'ssl/paper-v6-pilot-originals/postmortem-20261209'
OWNER = '51406818-2224-4300-91ff-83fe73af40bd'
RUN = '730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5'
RPC_BODY_SHA256 = '68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a'
PUBLIC_REPLAY_SHA256 = '652631a56739fec98d17d94484f1817cc3afe7780fcf856cc5edfb9eea109ffa'
FINAL_HEAD = '0fc9afb3b78331e750f276efe2d90489cba421e0563ae6f94c8cb7b31e02c113'
EXPECTED_INVENTORY = {
    'sources': {'rows': 2207, 'raw_bytes': 16018825, 'through_sequence': 4226,
        'original_root': '6a90fba69b1a9c8ac6d6d41b7a379b58c05e58559f7edd9a32bdd41b6e0ffc22'},
    'artifacts': {'rows': 2178, 'raw_bytes': 15583492, 'through_sequence': 4161,
        'original_root': '468d21f97b5e603d42a3b0cc14d7b864fc0d3382cb9f8a31015f163ef24012e6'},
    'entries': {'rows': 423, 'raw_bytes': 68408229, 'through_sequence': 423,
        'original_root': 'd34de730bc0bae27fe71c4b2f9419faa05ef036f63e5cb3e3f568f71a0ab7de9'},
}
CATEGORIES = ('sources', 'artifacts', 'entries')
HASH_FIELDS = {
    'sources': ('sequence', 'packet_id', 'sha256', 'size', 'accepted_at_us', 'receipt_sha256'),
    'artifacts': ('sequence', 'kind', 'sha256', 'size'),
    'entries': ('sequence', 'command_id', 'sha256', 'size', 'accepted_at_us'),
}
METADATA_FIELDS = {key: fields + ('wire_sha256', 'metadata_sha256')
    for key, fields in HASH_FIELDS.items()}
WIRE_CAPS = {'sources': 1024**2, 'artifacts': 8*1024**2, 'entries': 512*1024}
MAX_DATABASE_BYTES = 128*1024**2
MAX_METADATA_BYTES = 4096
MAX_JSON_BYTES = 65536
MAX_INT = 2**63-1
INPUT_NAMES = ('originals.sqlite3', 'descriptor.json', 'terminal.bin', 'rescue.bin',
    'INPUT-MANIFEST.json')
INPUT_PATHS = {
    'database': PRIVATE/'originals-paced.sqlite3',
    'snapshot': PRIVATE/'paced-snapshot-after.json',
    'getter_clock': PRIVATE/'paced-snapshot-after-getter-clock-original.json',
    'terminal': PRIVATE/'native-terminal-wire.bin',
    'rescue': PRIVATE/'native-rescue-wire.bin',
}


class Refused(RuntimeError):
    """Only a fixed, reviewed reason may escape the private selection boundary."""
    def __init__(self, reason):
        if type(reason) is not str or re.fullmatch('[a-z_]{1,80}', reason) is None:
            reason = 'input_selection_refused'
        self.reason = reason
        super().__init__(reason)


def need(value, reason):
    if not value:
        raise Refused(reason)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
        ensure_ascii=True, allow_nan=False).encode('ascii')


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        need(key not in value, 'duplicate_json_key')
        value[key] = item
    return value


def parse_json(raw, *, maximum=MAX_JSON_BYTES):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, 'json_size_refused')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_pairs,
            parse_constant=lambda unused: (_ for _ in ()).throw(Refused('json_number_refused')))
    except Refused:
        raise
    except (ValueError, UnicodeError, RecursionError):
        raise Refused('json_shape_refused') from None


def _integer(value, *, maximum=MAX_INT, minimum=1):
    need(type(value) is int and minimum <= value <= maximum, 'integer_refused')
    return value


def _digest(value):
    need(type(value) is str and re.fullmatch('[a-f0-9]{64}', value) is not None,
        'digest_refused')
    return value


def _uuid(value):
    try:
        need(type(value) is str and str(UUID(value)) == value, 'uuid_refused')
    except ValueError:
        raise Refused('uuid_refused') from None
    return value


def metadata_hash(category, metadata):
    need(category in HASH_FIELDS and type(metadata) is dict, 'metadata_category_refused')
    need(all(field in metadata for field in HASH_FIELDS[category]), 'metadata_field_missing')
    return sha256(':'.join(str(metadata[key]) for key in HASH_FIELDS[category]).encode('ascii'))


def validate_metadata(category, sequence, metadata, wire):
    """Return only the original approved fields; extras never enter the handoff."""
    need(category in METADATA_FIELDS and type(metadata) is dict, 'metadata_shape_refused')
    need(all(field in metadata for field in METADATA_FIELDS[category]), 'metadata_field_missing')
    selected = {field: metadata[field] for field in METADATA_FIELDS[category]}
    _integer(sequence)
    need(_integer(selected['sequence']) == sequence, 'metadata_sequence_mismatch')
    size = _integer(selected['size'], maximum=WIRE_CAPS[category])
    need(type(wire) is bytes and len(wire) == size, 'wire_size_mismatch')
    for field in ('sha256', 'wire_sha256', 'metadata_sha256'):
        _digest(selected[field])
    need(sha256(wire) == selected['wire_sha256'], 'wire_digest_mismatch')
    if category != 'artifacts':
        need(selected['sha256'] == selected['wire_sha256'], 'native_digest_mismatch')
        _integer(selected['accepted_at_us'])
        _uuid(selected['packet_id' if category == 'sources' else 'command_id'])
    else:
        need(selected['kind'] in ('mark', 'history', 'series'), 'recipe_kind_refused')
    if category == 'sources':
        _digest(selected['receipt_sha256'])
    need(metadata_hash(category, selected) == selected['metadata_sha256'], 'metadata_digest_mismatch')
    need(len(canonical(selected)) <= MAX_METADATA_BYTES, 'metadata_size_refused')
    return selected


def _inventory(value):
    need(type(value) is dict and set(value) == set(CATEGORIES), 'inventory_shape_refused')
    result = {}
    for category in CATEGORIES:
        row = value[category]
        need(type(row) is dict and set(row) == {'rows', 'raw_bytes', 'through_sequence',
            'original_root'}, 'inventory_shape_refused')
        result[category] = {'rows': _integer(row['rows'], maximum=5000),
            'raw_bytes': _integer(row['raw_bytes'], maximum=MAX_DATABASE_BYTES),
            'through_sequence': _integer(row['through_sequence']),
            'original_root': _digest(row['original_root'])}
    need(sum(row['raw_bytes'] for row in result.values()) <= MAX_DATABASE_BYTES,
        'inventory_byte_limit')
    return result


def curate_rows(source, destination, expected_inventory):
    """Pure fixture seam. The real CLI always supplies EXPECTED_INVENTORY.

    Neither connection is opened here. The caller owns transaction/cleanup and
    the fixed CLI controls all paths; no caller-selected profile is a CLI option.
    """
    expected = _inventory(expected_inventory)
    need(source.execute("SELECT value FROM export_state WHERE name='complete'").fetchone()
        == ('true',), 'export_incomplete')
    categories = {row[0] for row in source.execute('SELECT DISTINCT category FROM original_rows')}
    need(categories == set(CATEGORIES), 'database_category_refused')
    destination.execute('CREATE TABLE original_rows(category TEXT NOT NULL,sequence INTEGER NOT NULL,'
        'metadata TEXT NOT NULL,wire BLOB NOT NULL,PRIMARY KEY(category,sequence))')
    destination.execute('CREATE TABLE export_state(name TEXT PRIMARY KEY,value TEXT NOT NULL)')
    result = {}
    for category in CATEGORIES:
        previous = count = raw_bytes = 0
        ordered = hashlib.sha256()
        identities = set()
        for sequence, text, wire in source.execute('SELECT sequence,metadata,wire FROM original_rows '
                'WHERE category=? ORDER BY sequence LIMIT ?', (category, expected[category]['rows']+1)):
            count += 1
            need(count <= expected[category]['rows'], 'inventory_row_limit')
            need(type(text) is str and len(text.encode('utf-8')) <= MAX_METADATA_BYTES,
                'metadata_size_refused')
            row = validate_metadata(category, sequence, parse_json(text.encode('utf-8'),
                maximum=MAX_METADATA_BYTES), wire)
            identity = (row['kind'], row['sha256']) if category == 'artifacts' else row[
                'packet_id' if category == 'sources' else 'command_id']
            need(identity not in identities, 'duplicate_original_identity')
            identities.add(identity)
            need(sequence > previous and (category != 'entries' or sequence == previous+1),
                'original_sequence_gap_or_regression')
            raw_bytes += len(wire)
            need(raw_bytes <= expected[category]['raw_bytes'], 'inventory_byte_limit')
            if count > 1:
                ordered.update(b',')
            ordered.update(f"{sequence}:{row['wire_sha256']}:{row['metadata_sha256']}".encode('ascii'))
            destination.execute('INSERT INTO original_rows VALUES(?,?,?,?)',
                (category, sequence, canonical(row).decode('ascii'), wire))
            previous = sequence
        actual = {'rows': count, 'raw_bytes': raw_bytes, 'through_sequence': previous,
            'original_root': ordered.hexdigest()}
        need(actual == expected[category], 'inventory_root_or_count_mismatch')
        result[category] = actual
    destination.execute("INSERT INTO export_state VALUES('complete','true')")
    return result


def _file_metadata(path, maximum):
    need(path.is_absolute() and path.resolve() == path, 'input_path_refused')
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == 501
        and stat.S_IMODE(info.st_mode) == 0o600 and 0 < info.st_size <= maximum,
        'private_file_metadata_refused')
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read_private(path, maximum):
    before = _file_metadata(path, maximum)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        need((opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns,
            opened.st_ctime_ns) == before, 'private_file_changed')
        raw = stream.read(maximum+1)
        after = os.fstat(stream.fileno())
        need((after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns,
            after.st_ctime_ns) == before, 'private_file_changed')
    need(len(raw) == before[2] and 0 < len(raw) <= maximum
        and _file_metadata(path, maximum) == before,
        'private_file_changed')
    return raw


def _write_exclusive(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _check_outer(path):
    need(path.is_absolute() and path.resolve() == path, 'handoff_privacy_refused')
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == 501
        and stat.S_IMODE(info.st_mode) == 0o700, 'handoff_privacy_refused')
    reply = subprocess.run(['/bin/ls', '-lde', str(path)], capture_output=True,
        env={'PATH': '/usr/bin:/bin'}, timeout=5, check=False)
    need(reply.returncode == 0 and len(reply.stdout) <= 8192
        and len(reply.stdout.splitlines()) == 1 and not reply.stderr,
        'handoff_acl_refused')


def _file_sha(path):
    value = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == 501 and 0 < before.st_size <= MAX_DATABASE_BYTES,
            'hashed_file_metadata_refused')
        for block in iter(lambda: stream.read(1024*1024), b''):
            value.update(block)
        after = os.fstat(stream.fileno())
        need((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
            before.st_ctime_ns) == (after.st_dev, after.st_ino, after.st_size,
            after.st_mtime_ns, after.st_ctime_ns), 'hashed_file_changed')
    return value.hexdigest()


def _epoch_us(value):
    need(type(value) is str and 20 <= len(value) <= 40, 'original_expiry_refused')
    try:
        parsed = datetime.fromisoformat(value)
        need(parsed.tzinfo is not None and parsed.utcoffset().total_seconds() == 0,
            'original_expiry_refused')
        delta = parsed-datetime(1970, 1, 1, tzinfo=timezone.utc)
        return _integer((delta.days*86400+delta.seconds)*1000000+delta.microseconds)
    except (ValueError, OverflowError):
        raise Refused('original_expiry_refused') from None


def build_descriptor(snapshot_raw, clock_raw, terminal, rescue, final_wire):
    """Literal structured selection; no environment/plan/config dictionary."""
    snapshot, clock = parse_json(snapshot_raw), parse_json(clock_raw)
    need(type(snapshot) is dict and type(clock) is dict, 'descriptor_source_refused')
    need(clock.get('owner_id') == OWNER and clock.get('run_id') == RUN
        and clock.get('snapshot_after_sha256') == sha256(snapshot_raw)
        and clock.get('clock_source') == 'actual database clock_timestamp SELECT'
        and clock.get('historical_observation_and_recipe_clocks_unchanged') is True,
        'original_getter_clock_refused')
    upper = _integer(clock.get('available_at_upper_us'))
    need(snapshot.get('rpc_body') == RPC_BODY_SHA256
        and type(snapshot.get('rejection_count')) is int
        and snapshot['rejection_count'] == 0, 'original_native_scope_refused')
    binding, run, controls = snapshot.get('binding'), snapshot.get('run'), snapshot.get('controls')
    need(type(binding) is dict and type(run) is dict and type(controls) is list
        and len(controls) == 4, 'original_descriptor_shape_refused')
    need(type(binding.get('oid')) is int and binding['oid'] == 90273
        and binding.get('active') is False, 'original_binding_refused')
    expiry = _epoch_us(binding.get('expires_at'))
    need(expiry == _epoch_us(binding.get('role_valid_until')) and expiry <= upper,
        'original_expiry_mismatch')
    need(type(run.get('protocol')) is int and run['protocol'] == 18
        and run.get('phase') == 'applied' and run.get('reason') == 'recovery'
        and type(run.get('revision')) is int and run['revision'] == 423
        and type(run.get('frozen_revision')) is int and run['frozen_revision'] == 422
        and run.get('head') == FINAL_HEAD and type(run.get('bytes')) is int
        and run['bytes'] == 103028955, 'original_final_head_refused')
    frozen_head, request_id = _digest(run.get('frozen_head')), _uuid(run.get('request_id'))
    need(type(terminal) is bytes and 0 < len(terminal) <= 1400000
        and type(rescue) is bytes and 0 < len(rescue) <= WIRE_CAPS['entries'],
        'original_terminal_size_refused')
    need(run.get('terminal_bytes') == len(terminal) and run.get('rescue_bytes') == len(rescue)
        and run.get('terminal_sha256') == sha256(terminal)
        and run.get('rescue_sha256') == sha256(rescue) == FINAL_HEAD
        and rescue == final_wire, 'original_terminal_digest_mismatch')
    bundle = parse_json(terminal, maximum=1400000)
    need(type(bundle) is dict and set(bundle) == {'format', 'owner_id', 'run_id',
        'closing_request_id', 'frozen_sequence', 'frozen_sha256', 'entries'}
        and bundle['format'] == 'dashboard-paper-terminal-bundle-v1'
        and (bundle['owner_id'], bundle['run_id'], bundle['closing_request_id'])
            == (OWNER, RUN, request_id)
        and type(bundle['frozen_sequence']) is int and bundle['frozen_sequence'] == 422
        and bundle['frozen_sha256'] == frozen_head and type(bundle['entries']) is list
        and len(bundle['entries']) == 1 and type(bundle['entries'][0]) is str,
        'original_terminal_bundle_refused')
    try:
        need(base64.b64decode(bundle['entries'][0], validate=True) == rescue,
            'original_terminal_entry_mismatch')
    except ValueError:
        raise Refused('original_terminal_entry_mismatch') from None
    entry = parse_json(rescue, maximum=WIRE_CAPS['entries'])
    need(type(entry) is dict and (entry.get('owner_id'), entry.get('run_id')) == (OWNER, RUN)
        and entry.get('sequence') == '423' and entry.get('previous_sha256') == frozen_head
        and type(entry.get('witness')) is dict and entry['witness'].get('kind') == 'control'
        and entry['witness'].get('action') == 'stop', 'original_rescue_binding_refused')
    inventory = _inventory(snapshot.get('inventory'))
    need(inventory == EXPECTED_INVENTORY, 'original_inventory_mismatch')
    last_sequence, latest = 0, None
    for row in controls:
        need(type(row) is dict, 'original_control_refused')
        sequence = _integer(row.get('sequence'))
        need(sequence > last_sequence and row.get('action') in ('start', 'stop')
            and _integer(row.get('accepted_at_us')) <= upper, 'original_control_refused')
        latest = {'sequence': sequence, 'request_id': _uuid(row.get('request_id')),
            'action': row['action']}
        last_sequence = sequence
    need(controls[2]['sequence'] == 9
        and controls[2]['request_id'] == '1bdd36ad-a5c7-41de-927d-10d98ef68abf'
        and controls[3]['sequence'] == 10
        and controls[3]['request_id'] == 'e7339802-29d5-448b-b270-cb56e54e5180',
        'original_control_identity_mismatch')
    logical = (sum(item['raw_bytes'] for item in inventory.values())
        + (sum(item['rows'] for item in inventory.values())+len(controls)+1)*512
        + len(rescue)+512+1024+len(terminal)+512)
    need(logical == run['bytes'], 'original_logical_accounting_mismatch')
    return {'format': 'dashboard-paper18-recovery-descriptor-v1', 'owner_id': OWNER,
        'run_id': RUN, 'rpc_body_sha256': RPC_BODY_SHA256,
        'native_head': {'sequence': 423, 'sha256': FINAL_HEAD,
            'accounted_bytes': run['bytes'], 'expires_at_us': expiry, 'db_now_us': upper},
        'closing': {'request_id': request_id, 'reason': 'recovery', 'phase': 'applied',
            'frozen_sequence': 422, 'frozen_sha256': frozen_head,
            'bundle_sha256': sha256(terminal)},
        'latest_control': latest, 'archive_read_clock_us': upper, 'inventory': inventory,
        'provenance': {'public_replay_sha256': PUBLIC_REPLAY_SHA256,
            'snapshot_sha256': sha256(snapshot_raw), 'getter_clock_sha256': sha256(clock_raw),
            'terminal_source_sha256': sha256(terminal), 'rescue_source_sha256': sha256(rescue)}}


def _open_source(path):
    _file_metadata(path, MAX_DATABASE_BYTES)
    need(not any(os.path.lexists(str(path)+suffix) for suffix in ('-wal', '-shm', '-journal')),
        'sqlite_sidecar_refused')
    db = sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True)
    try:
        db.enable_load_extension(False)
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA trusted_schema=OFF')
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, WIRE_CAPS['artifacts']+MAX_METADATA_BYTES+1024)
        db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 65536)
        objects = db.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_autoindex_%'").fetchall()
        need({row[:3] for row in objects} == {('table', 'original_rows', 'original_rows'),
            ('table', 'export_state', 'export_state')}, 'sqlite_schema_refused')
        need(all(type(row[3]) is str and row[3].lstrip().upper().startswith('CREATE TABLE ')
            for row in objects), 'sqlite_schema_refused')
        original_columns = db.execute('PRAGMA table_xinfo(original_rows)').fetchall()
        state_columns = db.execute('PRAGMA table_xinfo(export_state)').fetchall()
        need(all(row[6] == 0 for row in original_columns+state_columns)
            and [(row[1], row[2]) for row in original_columns]
            == [('category', 'TEXT'), ('sequence', 'INTEGER'), ('metadata', 'TEXT'), ('wire', 'BLOB')]
            and [(row[1], row[2]) for row in state_columns]
            == [('name', 'TEXT'), ('value', 'TEXT')], 'sqlite_columns_refused')
        def authorize(action, name, unused, database, origin):
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and name in ('original_rows', 'export_state') and database == 'main' and origin is None:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        db.set_authorizer(authorize)
        return db
    except BaseException:
        db.close()
        raise


def curate():
    """One fixed-source curation, invoked only after the source review gate."""
    need(os.getuid() == 501 and ROOT.resolve() == ROOT, 'host_context_refused')
    public = ROOT/'supabase/audits/2026-12-09-paper-pilot-replay.json'
    need(public.resolve() == public and sha256(public.read_bytes()) == PUBLIC_REPLAY_SHA256,
        'public_receipt_changed')
    parent = ROOT/'ssl'
    need(parent.resolve() == parent and parent.is_dir(), 'handoff_parent_refused')
    old_umask = os.umask(0o077)
    outer = Path(tempfile.mkdtemp(prefix='paper18-recovery-quota-20261216-', dir=parent))
    try:
        _check_outer(outer)
        leaf = outer/'input'
        leaf.mkdir(mode=0o700)
        _write_exclusive(outer/'selector-attempt.json', canonical({
            'format': 'dashboard-paper18-input-selection-attempt-v1',
            'selector_sha256': _file_sha(Path(__file__).resolve()),
            'public_replay_sha256': PUBLIC_REPLAY_SHA256, 'owner_id': OWNER, 'run_id': RUN})+b'\n')
        source_stats = {key: _file_metadata(path, MAX_DATABASE_BYTES if key == 'database'
            else 1400000 if key == 'terminal' else WIRE_CAPS['entries'] if key == 'rescue'
            else MAX_JSON_BYTES) for key, path in INPUT_PATHS.items()}
        snapshot_raw = _read_private(INPUT_PATHS['snapshot'], MAX_JSON_BYTES)
        clock_raw = _read_private(INPUT_PATHS['getter_clock'], MAX_JSON_BYTES)
        terminal = _read_private(INPUT_PATHS['terminal'], 1400000)
        rescue = _read_private(INPUT_PATHS['rescue'], WIRE_CAPS['entries'])
        source = _open_source(INPUT_PATHS['database'])
        target = leaf/'originals.sqlite3'
        _write_exclusive(target, b'')
        destination = sqlite3.connect(target)
        try:
            destination.enable_load_extension(False)
            destination.execute('PRAGMA journal_mode=DELETE')
            destination.execute('PRAGMA synchronous=FULL')
            with destination:
                inventory = curate_rows(source, destination, EXPECTED_INVENTORY)
            row = source.execute("SELECT wire FROM original_rows WHERE category='entries' AND sequence=423").fetchone()
            need(row is not None and type(row[0]) is bytes, 'final_original_missing')
            descriptor = build_descriptor(snapshot_raw, clock_raw, terminal, rescue, row[0])
        finally:
            destination.close()
            source.close()
        _write_exclusive(leaf/'descriptor.json', canonical(descriptor)+b'\n')
        _write_exclusive(leaf/'terminal.bin', terminal)
        _write_exclusive(leaf/'rescue.bin', rescue)
        payloads = {name: {'bytes': (leaf/name).stat().st_size, 'sha256': _file_sha(leaf/name)}
            for name in INPUT_NAMES[:-1]}
        need(payloads['originals.sqlite3']['bytes'] <= MAX_DATABASE_BYTES, 'curated_database_size_refused')
        manifest = {'format': 'dashboard-paper18-recovery-input-manifest-v1', 'files': payloads}
        _write_exclusive(leaf/'INPUT-MANIFEST.json', canonical(manifest)+b'\n')
        need({path.name for path in leaf.iterdir()} == set(INPUT_NAMES), 'handoff_inventory_refused')
        for key, path in INPUT_PATHS.items():
            maximum = MAX_DATABASE_BYTES if key == 'database' else 1400000 if key == 'terminal' else WIRE_CAPS['entries'] if key == 'rescue' else MAX_JSON_BYTES
            need(_file_metadata(path, maximum) == source_stats[key], 'source_original_changed')
        input_source_hashes = {'database': _file_sha(INPUT_PATHS['database']),
            'snapshot': sha256(snapshot_raw), 'getter_clock': sha256(clock_raw),
            'terminal': sha256(terminal), 'rescue': sha256(rescue)}
        need(_file_metadata(INPUT_PATHS['database'], MAX_DATABASE_BYTES) == source_stats['database'],
            'source_original_changed')
        seal = {'format': 'dashboard-paper18-input-selection-seal-v1',
            'selector_sha256': _file_sha(Path(__file__).resolve()),
            'public_replay_sha256': PUBLIC_REPLAY_SHA256,
            'input_manifest_sha256': _file_sha(leaf/'INPUT-MANIFEST.json'),
            'input_source_sha256': input_source_hashes, 'inventory': inventory,
            'host_input_hashing_and_curation_before_trial': True,
            'cold_cache_claim': False, 'originals_modified': False}
        # Only new copied payloads become readable beneath the private ancestor.
        for path in leaf.iterdir():
            need(path.lstat().st_nlink == 1 and stat.S_ISREG(path.lstat().st_mode)
                and path.lstat().st_uid == 501, 'handoff_file_metadata_refused')
            path.chmod(0o444)
        leaf.chmod(0o555)
        _write_exclusive(outer/'selector-seal.json', canonical(seal)+b'\n')
        return {'format': 'dashboard-paper18-input-selection-result-v1',
            'outer': str(outer), 'input_manifest_sha256': seal['input_manifest_sha256'],
            'rows': sum(row['rows'] for row in inventory.values()),
            'raw_bytes': sum(row['raw_bytes'] for row in inventory.values()),
            'originals_modified': False}
    except Exception as error:
        try:
            _write_exclusive(outer/'selector-failure.json', canonical({
                'format': 'dashboard-paper18-input-selection-failure-v1',
                'fixed_reason': error.reason if isinstance(error, Refused)
                    else 'input_selection_refused', 'details_suppressed': True})+b'\n')
        except Exception:
            pass
        raise
    finally:
        os.umask(old_umask)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--curate-reviewed', action='store_true',
        help='Execute fixed private selectors after root reviews this source.')
    args = parser.parse_args()
    need(args.curate_reviewed, 'explicit_curate_action_required')
    return curate()


if __name__ == '__main__':
    try:
        print(json.dumps(main(), sort_keys=True))
    except Exception as error:
        print(json.dumps({'refused': True, 'fixed_reason': error.reason
            if isinstance(error, Refused) else 'input_selection_refused',
            'details_suppressed': True}, sort_keys=True))
        raise SystemExit(1)
