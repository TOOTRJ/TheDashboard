"""Run the synthetic trace in the existing offline Dashboard Colima image only.

No host mounts, provider input, published ports, network, image pulls or services.
Only reviewed public source, test helpers and the digest-pinned synthetic fixture
travel via stdin to a fresh, isolated tmpfs. Never use this to replay private data.
"""
from pathlib import Path
from uuid import uuid4
import hashlib
import json
import os
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
WORKER = HERE.parents[1]
MANIFEST = '5a79a8d9042aa4fc0b434bce8373fe878ab6296fcc3fab4cc0ed24239f162e19'
IMAGE = 'sha256:ff65dcc9a8d56f61b82aadc49f1d1b2fb354c7d7579cc16e9fe3d10dd9d15f33'
OWNER = '9a04f977-bd63-4b62-b851-2b95e4ca8ee4'
LABEL = 'com.thedashboard.offline-recovery-profile'
DOCKER = ['/opt/homebrew/bin/docker', '--host', 'unix:///Users/redjester/.colima/default/docker.sock']
ENV = {'HOME': '/var/empty', 'DOCKER_CONFIG': '/var/empty', 'PATH': '/usr/bin:/bin:/opt/homebrew/bin'}


def require(ok):
    if not ok:
        raise RuntimeError('offline_quota_invariant')


def read(path):
    require(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= 64*1024*1024)
    return path.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def package(directory):
    sys.path.insert(0, str(WORKER))
    from vonneumann.server.runtime_identity import REQUIRED, source_identity
    directory = directory.resolve(strict=True)
    require(directory.name.startswith('dashboard-public-replay-') and directory.stat().st_uid == os.getuid())
    sealed = read(directory/'manifest.json')
    require(sha(sealed) == MANIFEST)
    reference = json.loads(sealed)
    items = {'dashboard-public-replay-local/manifest.json': sealed}
    for name in ('entries', 'trajectory', 'recipes'):
        raw = read(directory/name)
        require(sha(raw) == reference[name])
        items['dashboard-public-replay-local/'+name] = raw
    candidate = source_identity(WORKER)
    require(candidate == json.loads(read(HERE/'repaired.json'))['runtime'])
    paths = [WORKER/item for item in REQUIRED] + sorted((WORKER/'vonneumann').rglob('*.py'))
    require(len(paths) == 143)
    paths += [WORKER/'tests'/(item+'.py') for item in (
        '__init__', 'security_support', 'test_exact_rehearsal', 'test_provider_contract',
        'test_prospective_ga_v3_model', 'test_prospective_source_v3', 'test_prospective_runtime')]
    paths += [HERE/name for name in ('generate.py', 'measure.py', 'dense_fixture.py')]
    for path in paths:
        items['worker/'+str(path.relative_to(WORKER))] = read(path)
    return candidate, items


def inside():
    base = Path('/tmp')
    group = Path('/sys/fs/cgroup')
    def integer(name):
        return int((group/name).read_text())
    def oom():
        return int(dict(line.split() for line in (group/'memory.events').read_text().splitlines())['oom_kill'])
    quota = (group/'cpu.max').read_text().strip()
    require(os.getuid() == 10001 and quota == '50000 100000' and integer('memory.max') == 499998720
            and integer('memory.swap.max') == 0 and oom() == 0)
    signal.alarm(900)
    candidate, manifest, files = json.loads(sys.stdin.buffer.readline(65536))
    require(len(files) == 157 and manifest == MANIFEST)
    for name, count, expected in files:
        path = base/name
        require(path.is_relative_to(base) and '..' not in path.parts and 0 <= count <= 64*1024*1024)
        path.parent.mkdir(exist_ok=True, parents=True)
        data = sys.stdin.buffer.read(count)
        require(sha(data) == expected)
        with path.open('xb') as stream:
            stream.write(data)
        del data
    require(sys.stdin.buffer.read(1) == b'')
    sys.path[:0] = [str(base/'worker/research/paper-recovery-profile-20261220'), str(base/'worker')]
    import measure
    sys.addaudithook(measure.guard)
    from tests.security_support import deny_network
    with deny_network():
        result = measure.asyncio.run(measure.replay(base/'dashboard-public-replay-local', MANIFEST, True))
    require(result['runtime'] == candidate and oom() == 0)
    result['local_quota'] = {'image': IMAGE, 'cpu_max': quota, 'memory_max': integer('memory.max'),
        'swap_max': integer('memory.swap.max'), 'memory_peak_including_public_tmpfs': integer('memory.peak'),
        'oom_kill': oom(), 'synthetic_tmpfs_bytes': sum(count for _, count, _ in files)}
    print(json.dumps(result, sort_keys=True, allow_nan=False), flush=True)


def docker(args, **kwargs):
    run = subprocess.run(DOCKER+args, capture_output=True, env=ENV, timeout=15, **kwargs)
    require(run.returncode == 0)
    return run.stdout.decode().strip()


def outside(directory, output):
    fmt = '{{.Id}} {{.Architecture}} {{.Os}} {{.Config.User}} {{.Config.WorkingDir}} ' \
          '{{index .Config.Labels "com.thedashboard.paper08-closed-acceptance"}}'
    require(docker(['image', 'inspect', '--format', fmt, IMAGE]) == f'{IMAGE} amd64 linux 10001:10001 /app {OWNER}')
    candidate, items = package(directory)
    token = uuid4().hex
    name = 'dashboard-offline-profile-'+token
    header = json.dumps([candidate, MANIFEST, [(key, len(data), sha(data)) for key, data in items.items()]])
    require(len(header) < 65534 and len(items) == 157 and not output.exists())
    command = ['run', '--pull', 'never', '--rm', '-i', '--name', name, '--label', LABEL+'='+token,
        '--platform', 'linux/amd64', '--network', 'none', '--read-only', '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges', '--pids-limit', '128', '--cgroupns', 'private',
        '--cpus', '0.5', '--memory', '500000000', '--memory-swap', '500000000', '--user', '10001:10001',
        '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=100663296,mode=1777',
        '--env', 'PYTHON_DOTENV_DISABLED=1', '--env', 'VN_DOTENV_DISABLED=1', '--env', 'VN_SERVICE_MODE=closed',
        '--entrypoint', '/usr/local/bin/python', IMAGE, '-I', '-B', '-c',
        '__file__="/tmp/worker/research/paper-recovery-profile-20261220/local_quota.py"\n'
        + Path(__file__).read_text(), 'inside']
    start = time.monotonic()
    try:
        result = subprocess.run(DOCKER+command, env=ENV, capture_output=True, timeout=960,
            input=header.encode()+b'\n'+b''.join(items.values()))
    finally:
        ids = docker(['ps', '-aq', '--no-trunc', '--filter', 'label='+LABEL+'='+token]).splitlines()
        if ids:
            require(len(ids) == 1)
            check = '{{.Name}} {{.Image}} {{index .Config.Labels "'+LABEL+'"}}'
            require(docker(['inspect', '--format', check, ids[0]]) == f'/{name} {IMAGE} {token}')
            docker(['rm', '--force', ids[0]])
        require(not docker(['ps', '-aq', '--filter', 'label='+LABEL+'='+token]))
    if result.returncode:
        print('container exit', result.returncode, 'stderr bytes', len(result.stderr),
              'stderr digest', sha(result.stderr), 'last observed', result.stdout.splitlines()[-1:][0][:50]
              if result.stdout.startswith(b'observed ') else None)
        for line in result.stderr.decode(errors='replace').splitlines():
            if line.strip().startswith('File '):
                print(line[:145])
        raise RuntimeError('local_quota_incomplete')
    require(not result.stderr and len(result.stdout) < 65536)
    data = json.loads(result.stdout.splitlines()[-1])
    require(data['runtime'] == candidate and data['fixture_sha256'] == MANIFEST)
    data['local_quota'].update(cleanup_verified=True, outer_seconds=time.monotonic()-start)
    with output.open('x') as stream:
        json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print('replayed', data['budget']['replayed_entries'], 'seconds', data['budget']['elapsed_seconds'])


if __name__ == '__main__':
    require(sys.flags.isolated and sys.dont_write_bytecode)
    if sys.argv[1:] == ['inside']:
        inside()
    else:
        outside(Path(sys.argv[1]), Path(sys.argv[2]))
