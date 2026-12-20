"""Forward copy of executed97b metadata probe; only closed deployment pin differs."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

APP = Path('/app')
TARGET = {'RAILWAY_PROJECT_ID': '38facb49-4de9-4d66-85aa-2861e0306dcf',
          'RAILWAY_ENVIRONMENT_ID': '9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
          'RAILWAY_SERVICE_ID': '8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
          'RAILWAY_DEPLOYMENT_ID': '6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
SOURCE = '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
LOCK = '35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'
BINARY = '4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3'
MODULE = '4484cc8f3f1c779b7fa23f70473b3d291db9a4d6f011b3802f98826a978b139d'
CREDENTIAL_NAMES = ('SUPABASE_SERVICE_ROLE_KEY', 'SUPABASE_SECRET_KEY', 'SUPABASE_PUBLISHABLE_KEY',
    'SUPABASE_ANON_KEY', 'RAILWAY_TOKEN', 'RAILWAY_API_TOKEN', 'JUPITER_API_KEY', 'JUP_API_KEY',
    'VN_SOLANA_RPC_URL', 'BIRDEYE_API_KEY', 'VN_PAPER_DB_LOGIN', 'VN_PAPER_DB_PASSWORD',
    'VN_DATABASE_CA_PEM', 'VN_ECONOMIC_LOGIN', 'VN_ECONOMIC_PASSWORD', 'VN_RELAY_LOGIN', 'VN_RELAY_PASSWORD')
MODES = ('closed', 'paper-v5', 'paper-v6', 'paper-v6-closed')
MEMORY_EVENTS = ('low', 'high', 'max', 'oom', 'oom_kill', 'oom_group_kill')
CPU_STATS = ('usage_usec', 'user_usec', 'system_usec', 'nr_periods', 'nr_throttled',
             'throttled_usec', 'nr_bursts', 'burst_usec')


def need(value):
    if not value: raise ValueError('metadata_unavailable')


def read_bounded(path, maximum):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        need(stat.S_ISREG(os.fstat(stream.fileno()).st_mode))
        raw = stream.read(maximum+1)
    need(len(raw) <= maximum)
    return raw


def integer(raw):
    need(type(raw) is str and re.fullmatch(r'0|[1-9][0-9]{0,19}', raw) is not None)
    value = int(raw); need(value <= 2**64-1)
    return value


def scalar(raw, unlimited=False):
    text = raw.decode('ascii').strip()
    if text == 'max' and unlimited: return {'state': 'unlimited', 'value': None}
    return {'state': 'value', 'value': integer(text)}


def cpu_max(raw):
    fields = raw.decode('ascii').split(); need(len(fields) == 2)
    quota = scalar(fields[0].encode(), unlimited=True); period = integer(fields[1]); need(period > 0)
    if quota['state'] == 'value': need(quota['value'] > 0)
    return {'quota': quota, 'period_us': period}


def counters(raw, allowlist):
    output, seen = {}, set()
    for line in raw.decode('ascii').splitlines():
        fields = line.split(); need(len(fields) == 2 and re.fullmatch(r'[a-z_]{1,40}', fields[0]) is not None)
        key, token = fields; need(key not in seen); seen.add(key); value = integer(token)
        if key in allowlist: output[key] = value
    need(bool(output)); return output


def environment_metadata(environment):
    names = frozenset(environment)  # os._Environ iteration decodes names only.
    mode = environment.get('VN_SERVICE_MODE')
    return {'service_mode': mode if mode in MODES else 'unset' if mode is None else 'unknown',
        'dotenv_disabled': {name: environment.get(name) == '1'
                            for name in ('PYTHON_DOTENV_DISABLED', 'VN_DOTENV_DISABLED')},
        'credential_name_present': {name: name in names for name in CREDENTIAL_NAMES},
        'credential_values_read': False, 'presence_does_not_prove_nonempty': True}


def cgroup_metadata():
    result = {'scope': 'console_namespace_root_not_correlated_to_app_pid', 'app_quota_proven': False}
    for leaf in ('cpu.max', 'cpu.stat', 'memory.max', 'memory.swap.max', 'memory.current', 'memory.peak', 'memory.events'):
        try:
            raw = read_bounded(Path('/sys/fs/cgroup')/leaf, 8192)
            if leaf == 'cpu.max': value = cpu_max(raw)
            elif leaf in ('cpu.stat', 'memory.events'): value = counters(raw, CPU_STATS if leaf == 'cpu.stat' else MEMORY_EVENTS)
            else: value = scalar(raw, unlimited=leaf in ('memory.max', 'memory.swap.max'))
            result[leaf] = {'available': True, 'data': value}
        except FileNotFoundError: result[leaf] = {'available': False, 'reason': 'missing'}
        except OSError: result[leaf] = {'available': False, 'reason': 'unreadable'}
        except Exception: result[leaf] = {'available': False, 'reason': 'invalid'}
    return result


def probe():
    stage = 'isolated_process'
    try:
        need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.platform == 'linux')
        stage = 'target_identity'; need(all(os.environ.get(name) == value for name, value in TARGET.items()))
        stage = 'public_app_source'; need(APP.resolve(strict=True) == APP and Path.cwd() == APP)
        need(not any(name == 'vonneumann' or name.startswith('vonneumann.') for name in sys.modules))
        for relative in ('vonneumann/__init__.py', 'vonneumann/server/__init__.py'):
            need(read_bounded(APP/relative, 1) == b'')
        need(hashlib.sha256(read_bounded(APP/'vonneumann/server/runtime_identity.py', 8192)).hexdigest() == MODULE)
        sys.path.insert(0, str(APP))
        from vonneumann.server.runtime_identity import source_identity
        identity = source_identity(APP)
        need(identity == {'format': 'dashboard-runtime-public-source-v1', 'files': 142, 'bytes': 2113754, 'sha256': SOURCE})
        stage = 'public_runtime_bytes'
        need(hashlib.sha256(read_bounded(APP/'requirements.txt', 2*1024*1024)).hexdigest() == LOCK)
        need(hashlib.sha256(read_bounded(Path(sys.executable).resolve(strict=True), 16*1024*1024)).hexdigest() == BINARY)
        need(sys.version_info[:3] == (3, 12, 14) and sys.implementation.name == 'cpython')
        stage = 'selected_metadata'; machine = os.uname().machine
        return {'format': 'dashboard-host-metadata-v1', 'ok': True, 'target': TARGET,
            'runtime': {**identity, 'lock_sha256': LOCK, 'python_executable_sha256': BINARY,
                        'python_version': [3, 12, 14], 'console_uid': os.getuid(), 'console_gid': os.getgid(),
                        'console_uid_matches_image_user': os.getuid() == 10001},
            'architecture': {'uname_machine': machine if machine in ('x86_64', 'aarch64', 'arm64') else 'other',
                             'coarse_only': True, 'absence_of_emulation_proven': False},
            'environment': environment_metadata(os.environ), 'cgroup': cgroup_metadata(),
            'claims': {'app_pid_cgroup_correlated': False, 'native_authentication': False,
                       'resource_acceptance': False, 'service_state_proven': False}}
    except Exception:
        return {'format': 'dashboard-host-metadata-v1', 'ok': False, 'failure': stage+'_unavailable'}


if __name__ == '__main__':
    try:
        raw = json.dumps(probe(), sort_keys=True, separators=(',', ':'), allow_nan=False)
        need(len(raw.encode('utf-8')) <= 16_384)
        print(raw, flush=True)
    except Exception:
        print('{"failure":"output_unavailable","format":"dashboard-host-metadata-v1","ok":false}', flush=True)
