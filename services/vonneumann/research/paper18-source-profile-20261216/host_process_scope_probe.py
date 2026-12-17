"""Fixed PID1/IPv4-loopback correlation only; no other PID or private data scan."""
import http.client
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys

TARGET = {'RAILWAY_PROJECT_ID': '38facb49-4de9-4d66-85aa-2861e0306dcf',
          'RAILWAY_ENVIRONMENT_ID': '9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
          'RAILWAY_SERVICE_ID': '8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
          'RAILWAY_DEPLOYMENT_ID': '60748965-98e6-45c2-80b0-d87f3718b8ba'}
SOURCE = '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
INSTANCE = 'b7633c3a-56d2-4f05-b81d-7c8b7db0cfa2'


def need(value):
    if not value: raise ValueError('scope_unavailable')


def read_bounded(path, maximum):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        need(stat.S_ISREG(os.fstat(stream.fileno()).st_mode)); raw = stream.read(maximum+1)
    need(len(raw) <= maximum); return raw


def integer(text):
    need(re.fullmatch(r'0|[1-9][0-9]{0,19}', text) is not None)
    value = int(text); need(value <= 2**64-1); return value


def pid1_status(raw):
    selected = {}
    for row in raw.decode('ascii').splitlines():
        name, _, tail = row.partition(':')
        if name not in ('Pid', 'Tgid', 'Uid', 'Gid'): continue
        need(name not in selected); selected[name] = [integer(item) for item in tail.split()]
    need(set(selected) == {'Pid', 'Tgid', 'Uid', 'Gid'} and selected['Pid'] == selected['Tgid'] == [1])
    need(len(selected['Uid']) == len(selected['Gid']) == 4)
    need(all(value < 2**32 for key in ('Uid', 'Gid') for value in selected[key]))
    return {'uid': selected['Uid'], 'gid': selected['Gid']}


def cgroup_v2(raw):
    rows = raw.decode('ascii').splitlines(); need(len(rows) == 1)
    fields = rows[0].split(':', 2); need(len(fields) == 3 and fields[:2] == ['0', ''])
    path = fields[2]; need(path.startswith('/') and len(path) <= 2048 and '\x00' not in path and '..' not in path.split('/'))
    return path  # Compared in memory only; never printed or hashed into output.


def listening_inodes(raw):
    selected = set()
    for row in raw.decode('ascii').splitlines()[1:]:
        fields = row.split()
        if len(fields) < 2 or not fields[1].endswith(':1F90'): continue
        need(len(fields) >= 4)
        if fields[3] != '0A': continue
        need(len(fields) >= 10 and re.fullmatch(r'[0-9A-F]{8}:1F90', fields[1]) is not None)
        need(fields[1].split(':')[0] in ('00000000', '0100007F'))
        inode = integer(fields[9]); need(inode > 0); selected.add(inode)
    return selected


def pid1_socket_inodes():
    inodes, count, closed = set(), 0, 0
    with os.scandir('/proc/1/fd') as entries:
        for entry in entries:
            count += 1; need(count <= 128 and re.fullmatch(r'[0-9]{1,10}', entry.name) is not None)
            try: target = os.readlink('/proc/1/fd/'+entry.name)
            except FileNotFoundError: closed += 1; continue
            need(len(target) <= 4096)
            match = re.fullmatch(r'socket:\[([0-9]{1,20})\]', target)
            if match: inodes.add(integer(match[1]))
    return inodes, count, closed


def health_matches(raw):
    def pairs(items):
        result = {}
        for key, value in items: need(key not in result); result[key] = value
        return result
    need(0 < len(raw) <= 4096)
    value = json.loads(raw, object_pairs_hook=pairs)
    need(type(value) is dict and set(value) == {'alive', 'version', 'runtime'})
    runtime = value['runtime']; need(type(runtime) is dict and set(runtime) == {'format', 'files', 'bytes', 'sha256', 'uid', 'python', 'instance_id'})
    return (value['alive'] is True and value['version'] == 'paper-service-v6'
        and runtime['format'] == 'dashboard-runtime-public-source-v1'
        and type(runtime['files']) is int and runtime['files'] == 142
        and type(runtime['bytes']) is int and runtime['bytes'] == 2113754
        and runtime['sha256'] == SOURCE and type(runtime['uid']) is int and runtime['uid'] == 10001
        and runtime['python'] == '3.12.14' and runtime['instance_id'] == INSTANCE)


def loopback_health():
    need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0))
    def expired(*_): raise TimeoutError('health_unavailable')
    previous = signal.signal(signal.SIGALRM, expired); connection = None
    try:
        signal.setitimer(signal.ITIMER_REAL, 5)
        connection = http.client.HTTPConnection('127.0.0.1', 8080, timeout=5)
        connection.request('GET', '/health', headers={'Connection': 'close'})
        response = connection.getresponse(); raw = response.read(4097)
        return response.status == 200 and response.getheader('Cache-Control') == 'no-store' and health_matches(raw)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0); signal.signal(signal.SIGALRM, previous)
        if connection is not None: connection.close()


def probe():
    stage = 'target_identity'
    try:
        need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.platform == 'linux' and Path.cwd() == Path('/app'))
        need(sys.version_info[:3] == (3, 12, 14))
        need(all(os.environ.get(name) == value for name, value in TARGET.items()))
        stage = 'fixed_pid1_metadata'
        identity = pid1_status(read_bounded('/proc/1/status', 16384))
        expected_comm = read_bounded('/proc/1/comm', 128).strip() in (b'python', b'python3', b'python3.12')
        same_group = cgroup_v2(read_bounded('/proc/1/cgroup', 4096)) == cgroup_v2(read_bounded('/proc/self/cgroup', 4096))
        stage = 'ipv4_listener'; listeners = listening_inodes(read_bounded('/proc/net/tcp', 65536))
        sockets, descriptors, closed = pid1_socket_inodes(); owns = len(listeners) == 1 and listeners <= sockets
        stage = 'loopback_health'; health = loopback_health()
        return {'format': 'dashboard-host-process-scope-v1', 'ok': True, 'target_matches': True,
            'pid1': {**identity, 'comm_python': expected_comm, 'fd_count': descriptors, 'closed_fd_links': closed},
            'console_uid': os.getuid(), 'same_visible_v2_cgroup': same_group,
            'ipv4_8080_listener_count': len(listeners), 'pid1_owns_unique_ipv4_listener': owns,
            'expected_health_matches': health, 'expected_source_sha256': SOURCE,
            'correlated_at_sample': same_group and owns and health and expected_comm and identity['uid'] == [10001]*4,
            'claims': {'ongoing_identity_proven': False, 'resource_trial_acceptance': False, 'native_authentication': False}}
    except Exception:
        return {'format': 'dashboard-host-process-scope-v1', 'ok': False, 'correlated_at_sample': False, 'failure': stage+'_unavailable'}


if __name__ == '__main__':
    try:
        raw = json.dumps(probe(), sort_keys=True, separators=(',', ':'), allow_nan=False); need(len(raw.encode()) <= 4096)
        print(raw, flush=True)
    except Exception:
        print('{"format":"dashboard-host-process-scope-v1","ok":false,"correlated_at_sample":false,"failure":"output_unavailable"}', flush=True)
