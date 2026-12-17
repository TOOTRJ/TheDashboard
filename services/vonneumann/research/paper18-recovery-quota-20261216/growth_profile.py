"""One fixed, metadata-only read of the reviewed retained-prefix handoff.

No body SELECT, provider, service replay, credentials, or database mutation.
The frozen manifest is authenticated; the database content hash is deliberately
not recomputed because that would read every body. Counts and byte sums must
still match the independently published inventory. This is not wire validation.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import time


INPUT = Path('/Users/redjester/Projects/Next/TheDashboard/ssl/'
             'paper18-recovery-quota-20261216-a1xmqkem/input')
MANIFEST_SHA256 = 'e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
FILES = {'originals.sqlite3', 'descriptor.json', 'terminal.bin', 'rescue.bin', 'INPUT-MANIFEST.json'}
EXPECTED = {'sources': (2207, 16018825, 4226),
            'artifacts': (2178, 15583492, 4161), 'entries': (423, 68408229, 423)}
WIRE_MAX = {'sources': 1048576, 'artifacts': 8388608, 'entries': 524288}
BUCKETS = ((1, 1), (2, 239), (240, 240), (241, 241), (242, 422), (423, 423))
MAX_OUTPUT = 16384
# Current maintained policy, not proposed changes or physical-storage estimates.
RECOVERY_BYTES, COLLECTION_CUTOFF = 134217728, 102232064
NATIVE_BYTES, TERMINAL_RESERVE, FINAL_ACCOUNTED = 1073741824, 3145728, 103028955
ROW_CHARGE = 512
ROW_SQL = """SELECT category,sequence,length(wire),
 json_type(metadata,'$.size'),json_extract(metadata,'$.size'),
 CASE WHEN category IN ('sources','entries') THEN json_type(metadata,'$.accepted_at_us') END,
 CASE WHEN category IN ('sources','entries') THEN json_extract(metadata,'$.accepted_at_us') END
 FROM original_rows ORDER BY category,sequence LIMIT 4809"""


class Refused(RuntimeError):
    pass


def need(value, reason):
    if not value:
        raise Refused(reason)


def integer(value, *, minimum=0, maximum=2**63-1):
    need(type(value) is int and minimum <= value <= maximum, 'metadata_integer_refused')
    return value


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, 'manifest_duplicate_key')
        result[key] = value
    return result


def file_identity(path, *, maximum):
    need(path.resolve(strict=True) == path, 'input_path_refused')
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid == 501 and info.st_nlink == 1
         and stat.S_IMODE(info.st_mode) == 0o444 and 0 < info.st_size <= maximum,
         'input_file_metadata_refused')
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def verify_handoff():
    need(INPUT.resolve(strict=True) == INPUT, 'input_path_refused')
    info = INPUT.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == 501
         and stat.S_IMODE(info.st_mode) == 0o555, 'input_directory_refused')
    need({path.name for path in INPUT.iterdir()} == FILES, 'input_inventory_refused')
    manifest_path = INPUT/'INPUT-MANIFEST.json'
    before = file_identity(manifest_path, maximum=16384)
    descriptor = os.open(manifest_path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as stream:
        raw = stream.read(16385)
    need(file_identity(manifest_path, maximum=16384) == before and len(raw) <= 16384
         and hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256, 'manifest_seal_refused')
    try:
        manifest = json.loads(raw, object_pairs_hook=pairs)
    except Refused:
        raise
    except Exception:
        raise Refused('manifest_schema_refused') from None
    need(type(manifest) is dict and set(manifest) == {'format', 'files'}
         and manifest['format'] == 'dashboard-paper18-recovery-input-manifest-v1'
         and type(manifest['files']) is dict
         and set(manifest['files']) == FILES-{'INPUT-MANIFEST.json'}, 'manifest_schema_refused')
    database = INPUT/'originals.sqlite3'
    database_identity = file_identity(database, maximum=RECOVERY_BYTES)
    record = manifest['files']['originals.sqlite3']
    need(type(record) is dict and set(record) == {'bytes', 'sha256'}
         and integer(record['bytes'], minimum=1) == database_identity[2], 'database_size_refused')
    return database, database_identity, before


def authorize(action, first, second, database, trigger):
    if trigger is not None or database not in (None, 'main'):
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and first == 'original_rows' and second in (
            'category', 'sequence', 'wire', 'metadata'):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and (second or first or '').lower() in (
            'length', 'json_type', 'json_extract'):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def aggregate(rows):
    sizes = [row[2] for row in rows]
    clocks = [row[6] for row in rows if row[6] is not None]
    value = {'rows': len(rows), 'wire_bytes': sum(sizes),
             'wire_min_bytes': min(sizes), 'wire_max_bytes': max(sizes),
             'wire_plus_512B_per_row_lower_bound': sum(sizes)+len(rows)*ROW_CHARGE}
    if clocks:
        gaps = [later-earlier for earlier, later in zip(clocks, clocks[1:])]
        value['native_acceptance'] = {
            'min_us': min(clocks), 'max_us': max(clocks), 'span_us': max(clocks)-min(clocks),
            'adjacent_min_delta_us': min(gaps) if gaps else 0,
            'adjacent_max_delta_us': max(gaps) if gaps else 0,
            'negative_adjacent_deltas': sum(gap < 0 for gap in gaps),
            'adjacent_deltas_above_60s': sum(gap > 60000000 for gap in gaps),
        }
    return value


def analyze(rows):
    groups = {category: [] for category in EXPECTED}
    for row in rows:
        need(type(row) is tuple and len(row) == 7, 'metadata_shape_refused')
        category, sequence, size, size_type, metadata_size, clock_type, clock = row
        need(type(category) is str and category in groups, 'metadata_category_refused')
        previous = groups[category][-1][1] if groups[category] else 0
        integer(sequence, minimum=1)
        need(sequence > previous and (category != 'entries' or sequence == previous+1), 'metadata_sequence_refused')
        integer(size, minimum=1, maximum=WIRE_MAX[category])
        need(size_type == 'integer' and integer(metadata_size, minimum=1) == size, 'metadata_size_refused')
        if category == 'artifacts':
            need(clock_type is None and clock is None, 'artifact_clock_refused')
        else:
            need(clock_type == 'integer', 'metadata_clock_refused')
            integer(clock, minimum=1)
        groups[category].append(row)
        need(len(groups[category]) <= EXPECTED[category][0], 'metadata_row_bound')
    for category, selected in groups.items():
        need(selected and (len(selected), sum(row[2] for row in selected), selected[-1][1])
             == EXPECTED[category], 'published_inventory_mismatch')
    categories = {category: aggregate(selected) for category, selected in groups.items()}
    economic = groups['entries']
    intervals = {str(first)+'_'+str(last): aggregate([row for row in economic if first <= row[1] <= last])
                 for first, last in BUCKETS}
    raw_bytes = sum(item['wire_bytes'] for item in categories.values())
    count = sum(item['rows'] for item in categories.values())
    return {'format': 'dashboard-paper18-metadata-growth-v1', 'categories': categories,
            'economic_sequence_intervals': intervals,
            'totals': {'rows': count, 'wire_bytes': raw_bytes,
                       'wire_plus_512B_per_row_lower_bound': raw_bytes+count*ROW_CHARGE},
            'static_policy_bytes': {
                'full_recovery_limit': RECOVERY_BYTES, 'collection_cutoff': COLLECTION_CUTOFF,
                'final_native_accounted': FINAL_ACCOUNTED,
                'final_accounted_to_recovery_limit': RECOVERY_BYTES-FINAL_ACCOUNTED,
                'final_raw_wire_to_recovery_limit': RECOVERY_BYTES-raw_bytes,
                'final_accounted_above_collection_cutoff': FINAL_ACCOUNTED-COLLECTION_CUTOFF,
                'native_run_limit': NATIVE_BYTES, 'terminal_reserve': TERMINAL_RESERVE},
            'limitations': {'metadata_only': True, 'native_ingest_not_market_time': True,
                'source_span_includes_gaps_and_canary': True, 'artifact_acceptance_clock_available': False,
                'database_content_hash_revalidated': False, 'raw_wires_validated': False,
                'rate_or_duration_extrapolation': False, 'physical_table_index_toast_wal_measured': False}}


def main():
    started = time.monotonic()
    database, before, manifest_before = verify_handoff()
    connection = sqlite3.connect(database.as_uri()+'?mode=ro&immutable=1', uri=True,
                                 isolation_level=None)
    try:
        connection.enable_load_extension(False)
        connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 9*1024*1024)
        connection.execute('PRAGMA query_only=ON')
        connection.execute('PRAGMA trusted_schema=OFF')
        connection.set_authorizer(authorize)
        connection.set_progress_handler(lambda: int(time.monotonic()-started > 30), 1000)
        result = analyze(connection.execute(ROW_SQL))
    finally:
        connection.close()
    need(file_identity(database, maximum=RECOVERY_BYTES) == before
         and file_identity(INPUT/'INPUT-MANIFEST.json', maximum=16384) == manifest_before,
         'input_changed_during_read')
    need(time.monotonic()-started <= 30, 'metadata_read_deadline')
    output = canonical(result)
    need(len(output) <= MAX_OUTPUT, 'output_bound')
    print(output.decode('ascii'))


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        reason = str(error) if type(error) is Refused else 'metadata_analysis_refused'
        print(canonical({'ok': False, 'fixed_reason': reason}).decode('ascii'))
        raise SystemExit(1)
