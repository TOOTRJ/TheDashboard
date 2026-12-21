"""Local ARM64 Linux resource profile. Only public, digest-pinned fixtures.

Use the dedicated offline image, no host mounts, no network, no credentials.
Container input is length-delimited and rechecked before running the proof.
"""
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import resource
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
WORKER = HERE.parents[1]
PROFILE = WORKER / 'research/paper-recovery-profile-20261220'
TRACES = {
    '5a79a8d9042aa4fc0b434bce8373fe878ab6296fcc3fab4cc0ed24239f162e19': 244,
    'f376ae27437d189fd0bc22b892f3cf6e91dd942d74365ecd59630e632aac45d3': 423,
}
IMAGE = 'sha256:b99ea5eafeb87a0cbc45ab321a0199e8c6a58157eec2768ac7d0250f06e0a5e6'
OWNER = '731b981c252546ef985ae69fadb3bdcb'
LABEL = 'com.thedashboard.offline-recovery-profile'
DOCKER = ['/opt/homebrew/bin/docker', '--host', 'unix:///Users/redjester/.colima/default/docker.sock']
ENV = {'HOME': '/var/empty', 'DOCKER_CONFIG': '/var/empty', 'PATH': '/usr/bin:/bin:/opt/homebrew/bin'}
LOCK = '35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'


def require(ok):
    if not ok:
        raise RuntimeError('offline_quota_invariant')


def read(path, limit=96*1024*1024):
    require(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= limit)
    return path.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def package(directory, expected):
    sys.path.insert(0, str(WORKER))
    from vonneumann.server.runtime_identity import REQUIRED, source_identity
    directory = directory.resolve(strict=True)
    require(directory.name.startswith('dashboard-public-replay-') and directory.stat().st_uid == os.getuid())
    sealed = read(directory/'manifest.json', 4096)
    manifest = sha(sealed)
    require(manifest in TRACES)
    reference = json.loads(sealed)
    items = {'fixture/manifest.json': sealed}
    for name in ('entries', 'trajectory', 'recipes'):
        raw = read(directory/name)
        require(sha(raw) == reference[name])
        if name == 'entries':
            # Stage framed rows instead of expanding the entire JSON array in the cgroup.
            rows = [row.encode() for row in json.loads(raw)]
            require(len(rows) == TRACES[manifest] and sha(b'\n'.join(rows)) == reference['entry_root'])
            raw = b''.join(len(row).to_bytes(4, 'big') + row for row in rows)
        items['fixture/'+name] = raw
    candidate = source_identity(WORKER)
    require(candidate['sha256'] == expected and sha(read(WORKER/'requirements.txt')) == LOCK)
    paths = [WORKER/item for item in REQUIRED] + sorted((WORKER/'vonneumann').rglob('*.py'))
    require(len(paths) == 143)
    paths += [WORKER/'tests'/(item+'.py') for item in (
        '__init__', 'security_support', 'test_exact_rehearsal', 'test_provider_contract',
        'test_prospective_ga_v3_model', 'test_prospective_source_v3', 'test_prospective_runtime')]
    paths += [PROFILE/name for name in ('generate.py', 'measure.py')]
    for path in paths:
        items['worker/'+str(path.relative_to(WORKER))] = read(path, 2*1024*1024)
    require(candidate == source_identity(WORKER))
    return candidate, manifest, items


def rows(path, count):
    with path.open('rb') as stream:
        for _ in range(count):
            size = int.from_bytes(stream.read(4), 'big')
            require(0 < size <= 512*1024)
            raw = stream.read(size)
            require(len(raw) == size)
            yield raw
        require(stream.read(1) == b'')


def open_fixture(directory, expected):
    from generate import root
    sealed = read(directory/'manifest.json', 4096)
    require(sha(sealed) == expected and expected in TRACES)
    reference = json.loads(sealed)
    count = TRACES[expected]
    trajectory = read(directory/'trajectory')
    recipes = read(directory/'recipes')
    require(sha(trajectory) == reference['trajectory'] and sha(recipes) == reference['recipes'])
    trajectory = json.loads(trajectory)
    require(len(trajectory) == count and trajectory[-1][1] == 'stop')
    require(root(s.encode() for s, _ in trajectory) == reference['state_root'])
    digest = hashlib.sha256()
    for i, raw in enumerate(rows(directory/'entries', count)):
        if i:
            digest.update(b'\n')
        digest.update(raw)
    require(digest.hexdigest() == reference['entry_root'])
    recipes = {(k, d): w.encode() for k, d, w in json.loads(recipes)}
    return reference, rows(directory/'entries', count), trajectory, recipes


def instrument_caller(meter, stack):
    from vonneumann.research import prospective_ga_v3_model as model
    original = model._json_steps

    def timed(value):
        label = 'emit_from_' + sys._getframe(1).f_code.co_name
        return meter.wrapper(original, label)(value)

    stack.enter_context(patch.object(model, '_json_steps', timed))
    if hasattr(model.OfflineLedger, '_check_wire_steps'):
        stack.enter_context(patch.object(model.OfflineLedger, '_check_wire_steps',
            meter.wrapper(model.OfflineLedger._check_wire_steps, 'ledger_wire')))


async def replay(directory, expected, profiler):
    from generate import oracle, digest
    from measure import Timings
    from tests.test_prospective_source_v3 import OWNER, RUN
    from tests.test_prospective_runtime import MemoryJournal
    from vonneumann.core.prospective_artifacts import SourceRecipeReader
    from vonneumann.core.prospective_runtime import JournalEntry, ProspectiveRuntime
    from vonneumann.core.prospective_recovery import RecoveryBudget, RecoveryPolicy
    from vonneumann.server.runtime_identity import source_identity

    runtime_id = source_identity(WORKER)
    fixture, entries, trajectory, recipes = open_fixture(directory, expected)
    meter = Timings()
    reader = SourceRecipeReader(OWNER, RUN, lambda k, d: recipes[k, d])
    runtime = ProspectiveRuntime(OWNER, RUN, MemoryJournal(), reader)
    budget = RecoveryBudget(RecoveryPolicy())
    # One logical, in-memory recipe inventory and one journal row per page.
    budget.check(bytes=sum(map(len, recipes.values())), pages=1)
    checkpoints = 0
    def check():
        nonlocal checkpoints
        checkpoints += 1
        budget.check()
    runtime.begin_restore()
    with ExitStack() as stack:
        meter.instrument(stack)
        instrument_caller(meter, stack)
        for i, (wire, (state_sha, kind)) in enumerate(zip(entries, trajectory, strict=True), 1):
            meter.seen.clear()
            start, cpu, calls = time.perf_counter_ns(), time.process_time_ns(), checkpoints
            budget.check(bytes=len(wire), pages=1, entries=1)
            with meter.measure('journal_decode'):
                entry = await JournalEntry.from_wire_async(wire, check=check)
            with meter.measure('runtime_restore'):
                await runtime.restore_page_async((entry,), check=check)
            wall, cpu = time.perf_counter_ns()-start, time.process_time_ns()-cpu
            require(runtime.sequence == i and runtime.head_sha256 == digest(wire))
            require(digest(runtime.state._V3State__wire) == state_sha and reader.cached_count <= 3)
            require(len(runtime._ledger._accepted) == 1 and entry.wire == wire)
            bucket = meter.kinds[kind]
            bucket.update(count=1, wall_ns=wall, cpu_ns=cpu, wire_bytes=len(wire), budget_checks=checkpoints-calls)
            bucket['max_ns'] = max(bucket['max_ns'], wall)
            if i == 1 or i % 10 == 0:
                print('observed', i, round(budget.to_dict()['elapsed_seconds'], 3), flush=True)
        runtime.finish_restore()
    require(oracle(runtime) == fixture['oracle'] and source_identity(WORKER) == runtime_id)
    state = runtime.state.to_dict()
    require(state['status'] == 'stopped' and state['engine']['generation'] == 1)
    require(len(state['accounts']) == 8)
    history = await runtime.history_async(check=check)
    completed = sum(a['status'] == 'completed' and a['selection_eligible']
                    for row in history for a in row['assessments'])
    aborted = sum(a['status'] == 'aborted' and not a['selection_eligible']
                  for row in history for a in row['assessments'])
    extended = TRACES[expected] == 423
    require(completed == aborted == len(history[-1]['assessments']) == 8)
    require(len(state['positions']) == (8 if extended else 0))
    require(not extended or trajectory[-2][1] == 'protective')
    require(meter.stats['first_model']['calls'] == meter.stats['second_model']['calls'] == len(trajectory))
    budget.check()
    return {'format': 'public-native-recovery-profile-v1', 'runtime': runtime_id, 'fixture_sha256': expected,
            'profiler_sha256': profiler, 'reference': fixture,
            'instrumented': True, 'machine': platform.machine(), 'python': platform.python_version(),
            'public_synthetic': True, 'network_denied': True, 'hosted_qualification': False,
            'every_state_and_head_matched': True, 'whole_history_and_identities_matched': True,
            'completed_eligible': completed, 'aborted_ineligible': aborted, 'held_at_stop': len(state['positions']),
            'generation': state['engine']['generation'], 'checkpoints': checkpoints,
            'budget': budget.to_dict(), 'by_kind': meter.kinds,
            'timings': meter.stats, 'resolver': meter.cache}


def inside():
    signal.alarm(900)
    require(platform.machine() == 'aarch64' and platform.python_version() == '3.12.14')
    base = Path('/tmp')
    group = Path('/sys/fs/cgroup')
    def integer(name):
        return int((group/name).read_text())
    def oom():
        return int(dict(line.split() for line in (group/'memory.events').read_text().splitlines())['oom_kill'])
    quota = (group/'cpu.max').read_text().strip()
    require(os.getuid() == 10001 and quota == '50000 100000' and integer('memory.max') == 499998720
            and integer('memory.swap.max') == 0 and oom() == 0)
    candidate, manifest, profiler, files = json.loads(sys.stdin.buffer.readline(65536))
    require(len(files) == 156 and manifest in TRACES)
    for name, count, expected in files:
        path = base/name
        require(not Path(name).is_absolute() and '..' not in path.parts and 0 <= count <= 96*1024*1024)
        path.parent.mkdir(exist_ok=True, parents=True)
        digest = hashlib.sha256()
        with path.open('xb') as stream:
            while count:
                data = sys.stdin.buffer.read(min(count, 256*1024))
                require(data)
                stream.write(data)
                digest.update(data)
                count -= len(data)
        require(digest.hexdigest() == expected)
    require(sys.stdin.buffer.read(1) == b'')
    sys.path[:0] = [str(base/'worker/research/paper-recovery-profile-20261220'), str(base/'worker')]
    lock = read(WORKER/'requirements.txt')
    require(sha(lock) == LOCK)
    pinned = dict(re.findall(r'^([\w.-]+)==([^\s]+)', lock.decode(), re.M))
    require(len(pinned) == 51 and all(importlib.metadata.version(k) == v for k, v in pinned.items()))
    import measure
    sys.addaudithook(measure.guard)
    from tests.security_support import deny_network
    with deny_network():
        from vonneumann.server.runtime_identity import source_identity
        require(source_identity(WORKER) == candidate)
        result = measure.asyncio.run(replay(base/'fixture', manifest, profiler))
    require(result['runtime'] == candidate and oom() == 0)
    result['local_quota'] = {'image': IMAGE, 'cpu_max': quota, 'memory_max': integer('memory.max'),
        'swap_max': integer('memory.swap.max'), 'memory_peak_including_public_tmpfs': integer('memory.peak'),
        'oom_kill': oom(), 'process_peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
        'pinned_dependencies': len(pinned), 'synthetic_tmpfs_bytes': sum(count for _, count, _ in files)}
    print(json.dumps(result, sort_keys=True, allow_nan=False), flush=True)


def docker(args, **kwargs):
    run = subprocess.run(DOCKER+args, capture_output=True, env=ENV, timeout=15, **kwargs)
    require(run.returncode == 0)
    return run.stdout.decode().strip()


def outside(directory, expected, output):
    fmt = '{{.Id}} {{.Architecture}} {{.Os}} {{.Config.User}} {{.Config.WorkingDir}} ' \
          '{{index .Config.Labels "com.thedashboard.profile-native"}}'
    require(docker(['image', 'inspect', '--format', fmt, IMAGE]) == f'{IMAGE} arm64 linux 10001:10001 /opt/dashboard-profile {OWNER}')
    candidate, manifest, items = package(directory, expected)
    source = read(Path(__file__).resolve())
    token = uuid4().hex
    name = 'dashboard-offline-profile-'+token
    header = json.dumps([candidate, manifest, sha(source), [(key, len(data), sha(data)) for key, data in items.items()]])
    require(len(header) < 65534 and len(items) == 156 and not output.exists())
    command = ['run', '--pull', 'never', '--rm', '-i', '--name', name, '--label', LABEL+'='+token,
        '--platform', 'linux/arm64', '--network', 'none', '--read-only', '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges', '--pids-limit', '128', '--cgroupns', 'private',
        '--cpus', '0.5', '--memory', '500000000', '--memory-swap', '500000000', '--user', '10001:10001',
        '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=100663296,mode=1777',
        '--env', 'PYTHON_DOTENV_DISABLED=1', '--env', 'VN_DOTENV_DISABLED=1', '--env', 'VN_SERVICE_MODE=closed',
        '--entrypoint', '/usr/local/bin/python', IMAGE, '-I', '-B', '-c',
        '__file__="/tmp/worker/research/paper-native-recovery-20261220/native.py"\n'
        + source.decode(), 'inside']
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
        samples = [line for line in result.stdout.splitlines()
                   if re.fullmatch(rb'observed [0-9]{1,3} [0-9.]{1,12}', line)]
        print('container exit', result.returncode, 'stderr bytes', len(result.stderr),
              'stderr digest', sha(result.stderr), 'last sample only', samples[-1:] or None)
        raise RuntimeError('local_quota_incomplete')
    require(not result.stderr and len(result.stdout) < 65536)
    data = json.loads(result.stdout.splitlines()[-1])
    require(data['runtime'] == candidate and data['fixture_sha256'] == manifest and data['profiler_sha256'] == sha(source))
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
        outside(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
