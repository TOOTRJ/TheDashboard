"""Explicit one-attempt operator for the reviewed, offline protocol18 trial.

No credentials, cloud operations, image builds, context switches or retries.
The two mounted leaves are private through their host-owned 0700 ancestor.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import tempfile
import time
from uuid import uuid4

ROOT = Path('/Users/redjester/Projects/Next/TheDashboard')
HERE = Path(__file__).resolve().parent
WORKER = ROOT / 'services/vonneumann'
IMAGE = 'sha256:ff65dcc9a8d56f61b82aadc49f1d1b2fb354c7d7579cc16e9fe3d10dd9d15f33'
IMAGE_LABEL = 'com.thedashboard.paper08-closed-acceptance'
IMAGE_OWNER = '9a04f977-bd63-4b62-b851-2b95e4ca8ee4'
LABEL = 'com.thedashboard.paper18-resource-trial'
DOCKER = ['/opt/homebrew/bin/docker', '--host', 'unix:///Users/redjester/.colima/default/docker.sock']
PAYLOADS = {'originals.sqlite3', 'descriptor.json', 'terminal.bin', 'rescue.bin', 'INPUT-MANIFEST.json'}
CODE_NAMES = {'trial.py', 'adapter.py', 'runtime-manifest.json'}
MEMORY_MAX = 499998720
SELECTOR_SHA256 = 'eb4fcf31b8be646bf06c94764cbb9872fd4e2ef6e78786011fc74cd7bec82c52'
PUBLIC_REPLAY_SHA256 = '652631a56739fec98d17d94484f1817cc3afe7780fcf856cc5edfb9eea109ffa'


def need(condition, code):
    if not condition:
        raise RuntimeError(code)


def digest_file(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    need(len(raw) <= 1024 * 1024, 'receipt_bound')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)


def safe_file(path, mode, maximum):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
         and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == mode
         and 0 < info.st_size <= maximum and path.resolve() == path,
         'handoff_file_metadata_refused')
    return info


def safe_outer(path):
    need(path.is_absolute() and path.resolve() == path, 'outer_path_refused')
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
         and stat.S_IMODE(info.st_mode) == 0o700, 'outer_metadata_refused')
    # A macOS extended ACL can bypass ordinary 0700 mode; no ACL is allowed.
    reply = subprocess.run(['/bin/ls', '-lde', str(path)], capture_output=True,
                           env={'PATH': '/usr/bin:/bin'}, timeout=5, check=True)
    need(len(reply.stdout.splitlines()) == 1 and not reply.stderr, 'outer_acl_refused')


def runtime_manifest():
    required = ('requirements.txt', 'start-worker.sh', 'tools/native_tls_preflight.py',
                'tools/native_session_canary.py', 'tools/provider_read_canary.py',
                'tools/paper_controller_canary.py')
    names = sorted(set(required) | {str(p.relative_to(WORKER))
                                  for p in (WORKER / 'vonneumann').rglob('*.py')})
    records = []
    for name in names:
        path = WORKER / name
        need(path.resolve() == path and path.is_file(), 'runtime_source_path_refused')
        records.append({'path': name, 'bytes': path.stat().st_size, 'sha256': digest_file(path)})
    sha = hashlib.sha256(json.dumps(records, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    need(len(records) == 142 and sha == '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb',
         'reviewed_runtime_changed')
    raw_lock = (WORKER / 'requirements.txt').read_bytes()
    lock_sha = hashlib.sha256(raw_lock).hexdigest()
    need(lock_sha == '35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b', 'reviewed_lock_changed')
    required_versions = {re.sub(r'[-_.]+', '-', name).lower(): version for name, version in
                         re.findall(r'^([A-Za-z0-9_.-]+)==([^\s;\\]+)', raw_lock.decode(), re.M)}
    return {'records': records, 'runtime_sha256': sha, 'lock_sha256': lock_sha,
            'requirements': required_versions,
            'python_executable_sha256': '4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3'}


def docker_context(outer):
    config = outer / 'docker-config'
    config.mkdir(mode=0o700)
    env = {'PATH': '/usr/bin:/bin:/opt/homebrew/bin', 'DOCKER_CONFIG': str(config)}

    def call(args, timeout=15, check=True, bound=262144):
        # No unbounded output or raw subprocess errors are forwarded.
        if call.deadline is not None:
            remaining = call.deadline - time.monotonic()
            need(remaining > 0, 'host_trial_deadline')
            timeout = min(timeout, remaining)
        with tempfile.TemporaryFile(dir=outer) as stdout, tempfile.TemporaryFile(dir=outer) as stderr:
            child = subprocess.Popen(DOCKER + args, env=env, cwd=ROOT, stdout=stdout, stderr=stderr)
            limit = time.monotonic() + timeout
            while child.poll() is None:
                if time.monotonic() >= limit or os.fstat(stdout.fileno()).st_size > bound or os.fstat(stderr.fileno()).st_size > bound:
                    child.kill()
                    child.wait(timeout=5)
                    raise RuntimeError('docker_call_time_or_output_bound')
                time.sleep(0.05)
            stdout.seek(0); stderr.seek(0)
            out, err = stdout.read(bound + 1), stderr.read(bound + 1)
        need(len(out) <= bound and len(err) <= bound, 'docker_reply_bound')
        if check:
            if child.returncode != 0:
                categories = ('mounts denied', 'invalid mount config', 'permission denied',
                              'operation not permitted', 'no such file', 'not a directory',
                              'not shared', 'invalid argument', 'no space left', 'file exists',
                              'connection refused', 'cannot connect')
                lower = err.decode('utf-8', 'replace').lower()
                save(outer / ('docker-failure-' + uuid4().hex + '.json'),
                     {'operation': args[0], 'returncode': child.returncode,
                      'stderr_sha256': hashlib.sha256(err).hexdigest(),
                      'stdout_sha256': hashlib.sha256(out).hexdigest(),
                      'stderr_bytes': len(err), 'stdout_bytes': len(out),
                      'fixed_categories': [item for item in categories if item in lower]})
                # This is a private diagnostic, never echoed or included in a public receipt.
                fd = os.open(outer / ('docker-failure-stderr-' + uuid4().hex + '.bin'),
                             os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, 'wb') as failure:
                    failure.write(err)
                raise RuntimeError('owned_docker_operation_failed')
        return subprocess.CompletedProcess(args, child.returncode, out, err)
    call.deadline = None
    return call


def identity(call):
    fmt = '{"id":{{json .Id}},"os":{{json .Os}},"arch":{{json .Architecture}},"user":{{json .Config.User}},"workdir":{{json .Config.WorkingDir}},"owner":{{json (index .Config.Labels "' + IMAGE_LABEL + '")}}}'
    value = json.loads(call(['image', 'inspect', IMAGE, '--format', fmt]).stdout)
    need(value == {'id': IMAGE, 'os': 'linux', 'arch': 'amd64', 'user': '10001:10001',
                   'workdir': '/app', 'owner': IMAGE_OWNER}, 'image_identity_mismatch')
    return value


def flags(outer, token, code, inputs):
    return ['create', '--pull', 'never', '--name', 'dashboard-paper18-quota-' + token,
            '--label', LABEL + '=' + token, '--network', 'none', '--read-only',
            '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--pids-limit', '128',
            '--cgroupns', 'private', '--cpus', '0.5', '--memory', '500000000',
            '--memory-swap', '500000000', '--user', '10001:10001', '--workdir', '/app',
            '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=8388608,mode=1777',
            '--mount', f'type=bind,src={code},dst=/trial-code,readonly',
            '--mount', f'type=bind,src={inputs},dst=/trial-input,readonly',
            '--env', 'PYTHON_DOTENV_DISABLED=1', '--env', 'VN_DOTENV_DISABLED=1',
            '--env', 'PYTHONDONTWRITEBYTECODE=1', '--env', 'VN_SERVICE_MODE=closed']


def owned(call, cid, token):
    value = json.loads(call(['inspect', cid, '--format',
        '{"token":{{json (index .Config.Labels "' + LABEL + '")}},"image":{{json .Image}}}']).stdout)
    need(value == {'token': token, 'image': IMAGE}, 'container_owner_mismatch')


def resolve_uncertain_create(call, token):
    found = call(['ps', '--all', '--quiet', '--no-trunc', '--filter', 'label=' + LABEL + '=' + token]).stdout.decode().split()
    need(len(found) <= 1 and all(re.fullmatch('[a-f0-9]{64}', cid) for cid in found),
         'uncertain_create_inventory_refused')
    if found:
        owned(call, found[0], token)
        return found[0]
    return None


def cleanup(call, cid, token):
    owned(call, cid, token)
    state = json.loads(call(['inspect', cid, '--format', '{{json .State}}']).stdout)
    running_before_cleanup = state['Running']
    if state['Running']:
        stopped = call(['stop', '--time', '2', cid], timeout=7, check=False)
        if stopped.returncode != 0:
            owned(call, cid, token)
            call(['kill', cid], timeout=7)
        state = json.loads(call(['inspect', cid, '--format', '{{json .State}}']).stdout)
    result = {'exit_code': state['ExitCode'], 'oom_killed': state['OOMKilled'],
              'running_before_cleanup': running_before_cleanup,
              'stopped_before_removal': not state['Running']}
    need(not state['Running'], 'owned_stop_unverified')
    call(['rm', cid])
    absent = call(['inspect', cid], check=False)
    tagged = call(['ps', '--all', '--quiet', '--filter', 'label=' + LABEL + '=' + token]).stdout.strip()
    missing = absent.stderr.decode('utf-8', 'replace').lower()
    need(absent.returncode != 0 and ('no such object' in missing or 'no such container' in missing)
         and not tagged, 'owned_cleanup_unverified')
    return {**result, 'removed_exact_id': cid, 'owned_label_verified': True,
            'inspect_absence': True, 'label_inventory_empty': True}


PROBE = """
import json,os,stat
from pathlib import Path
assert os.getuid()==10001 and os.getgid()==10001
assert Path('/trial-input/dummy.txt').read_bytes()==b'public-handoff-probe\\n'
assert set(p.name for p in Path('/trial-input').iterdir())=={'dummy.txt'}
assert Path('/trial-code/dummy.txt').read_bytes()==b'public-handoff-probe\\n'
for p in [Path('/trial-input'),Path('/trial-code')]:
 assert stat.S_IMODE(p.stat().st_mode)==0o555
 assert stat.S_IMODE((p/'dummy.txt').stat().st_mode)==0o444
assert Path('/sys/fs/cgroup/cpu.max').read_text().split()==['50000','100000']
assert int(Path('/sys/fs/cgroup/memory.max').read_text())==499998720
assert int(Path('/sys/fs/cgroup/memory.swap.max').read_text())==0
print(json.dumps({'ok':True,'uid':os.getuid(),'gid':os.getgid(),'dummy_only':True,'actual_memory_max':499998720,'cpu_quota_us':50000,'cpu_period_us':100000,'swap_max':0}))
"""


def probe_handoff():
    # Colima exposes this existing /Users tree; /private/tmp is not shared.
    # Mount only the dedicated copied leaves, never the ssl parent itself.
    outer = Path(tempfile.mkdtemp(prefix='paper18-handoff-probe-20261216-', dir=ROOT / 'ssl'))
    outer.chmod(0o700); safe_outer(outer)
    for name in ('code', 'input'):
        leaf = outer / name; leaf.mkdir(mode=0o700)
        target = leaf / 'dummy.txt'; target.write_bytes(b'public-handoff-probe\n')
        target.chmod(0o444); leaf.chmod(0o555)
    call = docker_context(outer); image = identity(call)
    token = uuid4().hex; cid = None
    save(outer / 'attempt-original.json', {'kind': 'public-dummy-handoff-only', 'image': image,
         'operator_sha256': digest_file(Path(__file__)), 'token': token,
         'private_originals_read': False, 'recovery_trial': False})
    try:
        created = call(flags(outer, token, outer / 'code', outer / 'input') +
                   ['--entrypoint', '/usr/local/bin/python', IMAGE, '-I', '-B', '-c', PROBE]).stdout.decode().strip()
        need(re.fullmatch('[a-f0-9]{64}', created), 'container_id_refused')
        cid = created; owned(call, cid, token)
        result = call(['start', '--attach', cid], timeout=35, check=False)
        need(not result.stderr and result.returncode == 0, 'dummy_handoff_probe_refused')
        receipt = json.loads(result.stdout)
        need(receipt.get('ok') is True, 'dummy_handoff_read_refused')
        save(outer / 'handoff-original.json', receipt)
    finally:
        if cid is None:
            cid = resolve_uncertain_create(call, token)
        if cid is not None:
            save(outer / 'cleanup-original.json', cleanup(call, cid, token))
        else:
            save(outer / 'cleanup-original.json', {'container_created': False, 'label_inventory_empty': True})
    print(json.dumps({'ok': True, 'receipt_directory': str(outer), 'private_originals_read': False,
                      'recovery_trial': False, 'cross_uid_read_proven': True}))


CGROUP = """
import json
from pathlib import Path
p=Path('/sys/fs/cgroup')
def kv(name):return {k:int(v) for k,v in (line.split() for line in (p/name).read_text().splitlines())}
print(json.dumps({'memory_peak':int((p/'memory.peak').read_text()),'memory_current':int((p/'memory.current').read_text()),'memory_events':kv('memory.events'),'memory_stat':kv('memory.stat'),'cpu_stat':kv('cpu.stat')}))
"""


def run_trial(outer):
    safe_outer(outer)
    code, inputs = outer / 'code', outer / 'input'
    maxima = {'originals.sqlite3': 128 * 1024 * 1024, 'descriptor.json': 65536,
              'terminal.bin': 1400000, 'rescue.bin': 524288, 'INPUT-MANIFEST.json': 16384,
              'trial.py': 262144, 'adapter.py': 262144, 'runtime-manifest.json': 65536}
    for leaf, names in ((code, CODE_NAMES), (inputs, PAYLOADS)):
        need(leaf.resolve() == leaf and stat.S_IMODE(leaf.lstat().st_mode) == 0o555
             and leaf.stat().st_uid == os.getuid() and set(p.name for p in leaf.iterdir()) == names,
             'mount_leaf_refused')
        for name in names:
            safe_file(leaf / name, 0o444, maxima[name])
    public_manifest = runtime_manifest()
    need(json.loads((code / 'runtime-manifest.json').read_bytes()) == public_manifest,
         'runtime_manifest_changed')
    for name in ('adapter.py', 'trial.py'):
        need(digest_file(code / name) == digest_file(HERE / name), 'trial_code_changed')
    input_seal = digest_file(inputs / 'INPUT-MANIFEST.json')
    selector_seal_path = outer / 'selector-seal.json'
    safe_file(selector_seal_path, 0o600, 65536)
    def unique(pairs):
        value = {}
        for key, item in pairs:
            need(key not in value, 'selector_seal_duplicate_key')
            value[key] = item
        return value
    selector_seal = json.loads(selector_seal_path.read_bytes(), object_pairs_hook=unique)
    need(type(selector_seal) is dict and set(selector_seal) == {
         'format', 'selector_sha256', 'public_replay_sha256', 'input_manifest_sha256',
         'input_source_sha256', 'inventory', 'host_input_hashing_and_curation_before_trial',
         'cold_cache_claim', 'originals_modified'}, 'selector_seal_shape')
    need(selector_seal['format'] == 'dashboard-paper18-input-selection-seal-v1'
         and selector_seal['selector_sha256'] == SELECTOR_SHA256 == digest_file(HERE / 'selector.py')
         and selector_seal['public_replay_sha256'] == PUBLIC_REPLAY_SHA256
         and selector_seal['input_manifest_sha256'] == input_seal
         and selector_seal['host_input_hashing_and_curation_before_trial'] is True
         and selector_seal['cold_cache_claim'] is False
         and selector_seal['originals_modified'] is False, 'selector_seal_profile')
    source_hashes = selector_seal['input_source_sha256']
    need(type(source_hashes) is dict and set(source_hashes) == {'database', 'snapshot', 'getter_clock', 'terminal', 'rescue'}
         and all(type(v) is str and re.fullmatch('[a-f0-9]{64}', v) for v in source_hashes.values()),
         'selector_source_hash_shape')
    need(type(selector_seal['inventory']) is dict and set(selector_seal['inventory']) == {'sources', 'artifacts', 'entries'},
         'selector_inventory_shape')
    descriptor = json.loads((inputs / 'descriptor.json').read_bytes(), object_pairs_hook=unique)
    provenance = descriptor.get('provenance') if type(descriptor) is dict else None
    need(type(provenance) is dict and selector_seal['inventory'] == descriptor.get('inventory')
         and provenance.get('public_replay_sha256') == PUBLIC_REPLAY_SHA256
         and all(provenance.get(field) == source_hashes[category] for field, category in (
             ('snapshot_sha256', 'snapshot'), ('getter_clock_sha256', 'getter_clock'),
             ('terminal_source_sha256', 'terminal'), ('rescue_source_sha256', 'rescue'))),
         'selector_descriptor_provenance')
    selector_seal_sha = digest_file(selector_seal_path)
    code_seals = {name: {'bytes': (code / name).stat().st_size, 'sha256': digest_file(code / name)} for name in sorted(CODE_NAMES)}
    call = docker_context(outer); image = identity(call); token = uuid4().hex
    # Exclusive latch before dispatch. Calling this command again refuses even if create failed.
    save(outer / 'trial-attempt-original.json', {'format': 'dashboard-paper18-resource-attempt-v1',
         'image': image, 'token': token, 'operator_sha256': digest_file(Path(__file__)),
         'input_manifest_sha256': input_seal, 'code': code_seals,
         'selector_sha256': SELECTOR_SHA256, 'selector_seal_sha256': selector_seal_sha,
         'requested_cpu': 0.5, 'requested_memory_bytes': 500000000,
         'effective_memory_bytes': MEMORY_MAX, 'swap_max': 0,
         'host_deadline_seconds': 1050, 'dataset_open_to_settled_seconds': 900,
         'memory_scope': 'all_charges_to_trial_cgroup; outside_VM_filesystem_cache_and_emulation_excluded',
         'input_host_hashed_before_trial': True, 'cold_cache_claim': False,
         'host_system': platform.system(), 'host_machine': platform.machine(),
         'image_architecture': 'amd64',
         'host_monitor_cgroup_exec_helpers': True, 'no_automatic_retry': True})
    cid = None; started = time.monotonic(); final = None; reason = None
    call.deadline = started + 1050
    try:
        command = "import sys;sys.path.insert(0,'/trial-code');import trial;trial.main()"
        created = call(flags(outer, token, code, inputs) + ['--env', 'TRIAL_INPUT_MANIFEST_SHA256=' + input_seal,
                   '--entrypoint', '/usr/local/bin/python', IMAGE, '-I', '-B', '-c', command]).stdout.decode().strip()
        need(re.fullmatch('[a-f0-9]{64}', created), 'container_id_refused')
        cid = created; owned(call, cid, token)
        # Inspect only the newly owned object, with an explicit metadata projection.
        fmt = '{"image":{{json .Image}},"network":{{json .HostConfig.NetworkMode}},"readonly":{{json .HostConfig.ReadonlyRootfs}},"ports":{{json .HostConfig.PortBindings}},"mounts":{{json .Mounts}},"pids":{{json .HostConfig.PidsLimit}},"nano_cpus":{{json .HostConfig.NanoCpus}},"memory":{{json .HostConfig.Memory}},"memory_swap":{{json .HostConfig.MemorySwap}},"user":{{json .Config.User}}}'
        configured = json.loads(call(['inspect', cid, '--format', fmt]).stdout)
        need(configured['image'] == IMAGE and configured['network'] == 'none'
             and configured['readonly'] and not configured['ports'] and configured['pids'] == 128
             and configured['nano_cpus'] == 500000000 and configured['memory'] == 500000000
             and configured['memory_swap'] == 500000000 and configured['user'] == '10001:10001',
             'created_container_profile_refused')
        bind = {row['Destination']: row for row in configured['mounts'] if row['Type'] == 'bind'}
        need(set(bind) == {'/trial-code', '/trial-input'} and all(not row['RW'] for row in bind.values())
             and bind['/trial-code']['Source'] == str(code) and bind['/trial-input']['Source'] == str(inputs),
             'created_mounts_refused')
        save(outer / 'trial-container-original.json', {'container_id': cid, 'profile': configured, 'token': token})
        call(['start', cid]); samples = []; next_sample = started; last_notice = started
        while True:
            need(time.monotonic() - started < 1050, 'host_trial_deadline')
            state = json.loads(call(['inspect', cid, '--format', '{{json .State}}']).stdout)
            logs = call(['logs', cid], bound=262144, check=False)
            need(logs.returncode == 0 and len(logs.stdout) + len(logs.stderr) <= 262144, 'trial_output_bound')
            if time.monotonic() >= next_sample and state['Running']:
                sample = call(['exec', cid, '/usr/local/bin/python', '-I', '-B', '-c', CGROUP],
                              timeout=12, check=False, bound=16384)
                if sample.returncode == 0:
                    value = json.loads(sample.stdout)
                    samples.append({'host_elapsed_seconds': round(time.monotonic() - started, 3), **value})
                next_sample = time.monotonic() + 20
            if not state['Running']:
                save(outer / 'trial-process-original.json', {'exit_code': state['ExitCode'],
                     'oom_killed': state['OOMKilled'], 'stdout_bytes': len(logs.stdout),
                     'stderr_bytes': len(logs.stderr), 'stderr_suppressed': True,
                     'host_seconds': time.monotonic() - started})
                # JSON-only allowlisted trial events; never echo raw lines/errors.
                events = [json.loads(line) for line in logs.stdout.splitlines()]
                need(len(events) <= 512, 'trial_event_bound')
                save(outer / 'trial-events-original.json', events)
                save(outer / 'trial-cgroup-samples-original.json', samples)
                finals = [row for row in events if row.get('event') == 'result']
                need(len(finals) == 1, 'missing_unique_trial_result')
                final = finals[0]
                need(time.monotonic() - started < 1050, 'host_trial_deadline')
                need(state['ExitCode'] == 0 and not state['OOMKilled'] and not logs.stderr
                     and final.get('ok') is True, 'trial_process_refused')
                break
            if time.monotonic() - last_notice >= 55:
                print(json.dumps({'event': 'operator_progress', 'elapsed_seconds': round(time.monotonic() - started),
                                  'running': True, 'cgroup_samples': len(samples)}), flush=True)
                last_notice = time.monotonic()
            time.sleep(2)
    except BaseException as error:
        reason = str(error) if type(error) is RuntimeError else 'trial_operator_failed'
        save(outer / 'trial-failure-original.json', {'fixed_reason': reason, 'details_suppressed': True,
                                                   'host_seconds': time.monotonic() - started})
        # Samples remain useful on OOM, timeout and unreadable final cgroup.
        if 'samples' in locals() and not (outer / 'trial-cgroup-samples-original.json').exists():
            save(outer / 'trial-cgroup-samples-original.json', samples)
    finally:
        call.deadline = None  # Failed/finished trials still require bounded exact cleanup.
        if cid is None:
            cid = resolve_uncertain_create(call, token)
        if cid is not None:
            save(outer / 'trial-cleanup-original.json', cleanup(call, cid, token))
        else:
            save(outer / 'trial-cleanup-original.json', {'container_created': False, 'label_inventory_empty': True})
    print(json.dumps({'ok': reason is None and final is not None and final.get('ok') is True,
                      'receipt_directory': str(outer), 'fixed_reason': reason,
                      'input_manifest_sha256': input_seal, 'production_changes': 0,
                      'automatic_retry': False}), flush=True)
    return 0 if reason is None else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['probe-handoff', 'manifest', 'run'])
    parser.add_argument('--outer', type=Path)
    args = parser.parse_args()
    if args.action == 'probe-handoff':
        probe_handoff()
    elif args.action == 'manifest':
        print(json.dumps(runtime_manifest(), sort_keys=True, separators=(',', ':')))
    else:
        need(args.outer is not None, 'outer_required')
        raise SystemExit(run_trial(args.outer))


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except RuntimeError as error:
        print(json.dumps({'ok': False, 'fixed_reason': str(error), 'details_suppressed': True}), flush=True)
        raise SystemExit(1)
    except BaseException:
        print(json.dumps({'ok': False, 'fixed_reason': 'operator_failed', 'details_suppressed': True}), flush=True)
        raise SystemExit(1)
