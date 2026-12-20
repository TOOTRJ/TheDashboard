"""Read-only fixed receipt hashes/metadata; no receipt contents or trial verdict."""
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import signal
import stat
import sys

STAGING = Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
TARGET = {'RAILWAY_PROJECT_ID': '38facb49-4de9-4d66-85aa-2861e0306dcf',
          'RAILWAY_ENVIRONMENT_ID': '9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
          'RAILWAY_SERVICE_ID': '8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
          'RAILWAY_DEPLOYMENT_ID': '6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
FILES = {name: 1048576 for name in ('hosted-attempt-original.json', 'hosted-cleanup-original.json',
    'hosted-process-original.json', 'hosted-events-original.json', 'hosted-samples-original.json')}
FILES.update({'hosted-stdout-private.bin': 262144, 'hosted-stderr-private.bin': 262144})
SOURCE = '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
INSTANCE = 'cc27b941-bbfd-4fa4-9e01-2c3c37eb49a6'


def need(value):
    if not value: raise ValueError('receipt_metadata_unavailable')


def identity(info):
    return (info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def metadata(info):
    return {'uid': info.st_uid, 'gid': info.st_gid, 'mode': stat.S_IMODE(info.st_mode),
            'nlink': info.st_nlink, 'bytes': info.st_size, 'regular': stat.S_ISREG(info.st_mode)}


def file_metadata(name, maximum):
    path = STAGING/name
    try:
        before = path.lstat(); selected = metadata(before)
        valid = (selected['regular'] and selected['uid'] == selected['gid'] == 10001
            and selected['mode'] == 0o600 and selected['nlink'] == 1 and 0 <= selected['bytes'] <= maximum
            and (name.endswith('.bin') or selected['bytes'] > 0))
        selected.update(status='invalid_metadata', expected_metadata_matches=valid, maximum_bytes=maximum)
        if not valid: return selected
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, 'rb') as stream:
            need(identity(os.fstat(stream.fileno())) == identity(before))
            hashed, count = hashlib.sha256(), 0
            while True:
                chunk = stream.read(min(65536, maximum+1-count))
                if not chunk: break
                count += len(chunk); need(count <= maximum); hashed.update(chunk)
            stable = count == before.st_size and identity(before) == identity(os.fstat(stream.fileno())) == identity(path.lstat())
        selected['status'] = 'stable' if stable else 'changed'
        if stable: selected['sha256'] = hashed.hexdigest()
        return selected
    except FileNotFoundError: return {'status': 'missing'}
    except OSError: return {'status': 'unreadable'}
    except Exception: return {'status': 'changed_or_invalid'}


def unique(items):
    output = {}
    for key, value in items: need(key not in output); output[key] = value
    return output


def selected_json(name, inventory):
    row = inventory[name]; need(row['status'] == 'stable')
    path = STAGING/name; descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        before = os.fstat(stream.fileno())
        need(all(metadata(before)[key] == row[key] for key in metadata(before)))
        raw = stream.read(FILES[name]+1); after = os.fstat(stream.fileno())
    need(len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
         and identity(before) == identity(after) == identity(path.lstat()))
    return json.loads(raw, object_pairs_hook=unique)


def finite(value, maximum=100000):
    need(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= maximum); return value


def receipt_summary(inventory):
    result = {}
    for label, name in (('cleanup', 'hosted-cleanup-original.json'), ('process', 'hosted-process-original.json'),
                        ('events', 'hosted-events-original.json')):
        try:
            value = selected_json(name, inventory)
            if label == 'cleanup':
                need(type(value) is dict)
                selected = {key: value.get(key) for key in ('child_created', 'reaped', 'group_absent', 'forced_kill')}
                need(all(item is None or type(item) is bool for item in selected.values()))
                for key in ('child_pid', 'returncode'):
                    item = value.get(key); need(item is None or type(item) is int and -255 <= item <= 2**31-1)
                    selected[key] = item
            elif label == 'process':
                need(type(value) is dict)
                reason = value.get('reason')
                reasons = {'operator_interrupted', 'whole_deadline', 'child_deadline', 'deadline_at_exit',
                    'stream_bound', 'event_count', 'event_line_or_lifecycle', 'event_schema', 'event_elapsed',
                    'progress_count', 'actual_cgroup_profile', 'cgroup_read_bound', 'hosted_operator_failed',
                    'duplicate_event_key', 'unterminated_final_event', 'stdout_bound'}
                selected = {'reason': reason if reason is None or type(reason) is str and reason in reasons else 'other',
                    'stdout_bytes': finite(value.get('stdout_bytes'), 262144),
                    'stderr_bytes': finite(value.get('stderr_bytes'), 262144),
                    'whole_seconds': finite(value.get('whole_seconds'))}
            else:
                need(type(value) is list and len(value) <= 512 and all(type(row) is dict for row in value))
                need(all(row.get('event') in ('progress', 'result') for row in value))
                for row in value: finite(row.get('elapsed_seconds'))
                last = value[-1] if value else {}
                stages = {'setup', 'input_validation', 'canonical_construction', 'service_recovery',
                    'final_verification', 'complete', 'health_request_begin', 'health_request_complete'}
                count = last.get('validated_counts', {}).get('verified_entries', 0)
                need(type(count) is int and 0 <= count <= 423)
                selected = {'count': len(value), 'result_count': sum(row['event'] == 'result' for row in value),
                    'last_stage': last.get('stage') if last.get('stage') in stages else 'other',
                    'last_elapsed_seconds': None if not value else last['elapsed_seconds'], 'last_verified_entries': count}
            result[label] = {'available': True, **selected}
        except Exception: result[label] = {'available': False}
    return result


def health_identity(raw):
    need(0 < len(raw) <= 4096)
    value = json.loads(raw, object_pairs_hook=unique); runtime = value.get('runtime', {})
    return (value.get('alive') is True and value.get('version') == 'paper-service-v6'
        and runtime.get('format') == 'dashboard-runtime-public-source-v1'
        and type(runtime.get('bytes')) is int and runtime['bytes'] == 2113754
        and runtime.get('sha256') == SOURCE and type(runtime.get('uid')) is int and runtime['uid'] == 10001
        and type(runtime.get('files')) is int and runtime['files'] == 142
        and runtime.get('python') == '3.12.14' and runtime.get('instance_id') == INSTANCE)


def health_metadata():
    connection, previous = None, None
    try:
        need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0))
        def expired(*_): raise TimeoutError('health_unavailable')
        previous = signal.signal(signal.SIGALRM, expired); signal.setitimer(signal.ITIMER_REAL, 5)
        connection = http.client.HTTPConnection('127.0.0.1', 8080, timeout=5)
        connection.request('GET', '/health', headers={'Connection': 'close'})
        response = connection.getresponse(); raw = response.read(4097)
        return {'available': True, 'status_200': response.status == 200,
            'expected_identity_matches': response.status == 200 and response.getheader('Cache-Control') == 'no-store' and health_identity(raw),
            'closed_mode_proven_by_health': False}
    except Exception:
        return {'available': False, 'closed_mode_proven_by_health': False}
    finally:
        if previous is not None: signal.setitimer(signal.ITIMER_REAL, 0); signal.signal(signal.SIGALRM, previous)
        if connection is not None: connection.close()


def probe():
    need(os.getpid() > 1 and sys.flags.isolated and sys.dont_write_bytecode
         and sys.version_info[:3] == (3, 12, 14) and sys.platform == 'linux')
    need(all(os.environ.get(name) == value for name, value in TARGET.items()))
    need(Path.cwd() == Path('/app') and STAGING.resolve(strict=True) == STAGING)
    outer = STAGING.lstat()
    need(stat.S_ISDIR(outer.st_mode) and outer.st_uid == outer.st_gid == 10001
         and stat.S_IMODE(outer.st_mode) == 0o700)
    files = {name: file_metadata(name, maximum) for name, maximum in FILES.items()}
    return {'format': 'dashboard-posttrial-receipt-metadata-v1', 'ok': True, 'files': files,
            'all_seven_stable': all(row['status'] == 'stable' for row in files.values()),
            'selected_receipts': receipt_summary(files),
            'health': health_metadata(), 'receipt_bodies_published': False,
            'acceptance_established': False, 'parent_final_console_verdict_required': True}


if __name__ == '__main__':
    try:
        result = probe(); raw = json.dumps(result, sort_keys=True, separators=(',', ':'), allow_nan=False)
        need(len(raw.encode()) <= 8192); print(raw, flush=True)
    except BaseException:
        print('{"format":"dashboard-posttrial-receipt-metadata-v1","ok":false,"acceptance_established":false,"failure":"metadata_unavailable"}', flush=True)
