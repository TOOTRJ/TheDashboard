"""One separately reviewed observed full-profile attempt; never retry itself."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import tempfile
import time
from uuid import uuid4

ROOT = Path('/Users/redjester/Projects/Next/TheDashboard')
HERE = Path(__file__).resolve().parent
CURATED = ROOT / 'ssl/paper18-recovery-quota-20261216-a1xmqkem'
INPUT = CURATED / 'input'
HELPER_SHA = '182e4af62c609c5f88a1f6bb9b04ddc181ab7cecc05325f56f9970aec2402eec'
INPUT_SEAL = 'e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
OBSERVED_SHA = 'b291d4bebf3ed712bc0ea9c383c54d6a0f1c316753de49746793952d6cc52c32'
CODE_PINS = {'adapter.py': '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
             'runtime-manifest.json': '8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8'}


def finish_owned_attempt(m, call, outer, cid, token, samples, reason, started):
    call.deadline = None
    cleanup_result = None
    try:
        if cid is None: cid = m.resolve_uncertain_create(call, token)
        cleanup_result = m.cleanup(call, cid, token) if cid else {
            'container_created': False, 'label_inventory_empty': True}
    finally:
        # A metadata write failure must never bypass owned-container cleanup.
        m.save(outer / 'cgroup-samples-original.json', samples)
        if reason is not None:
            m.save(outer / 'failure-original.json', {'fixed_reason': reason, 'details_suppressed': True,
                                                   'host_seconds': time.monotonic()-started})
        if cleanup_result is not None:
            m.save(outer / 'cleanup-original.json', cleanup_result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-reviewed', action='store_true')
    args = parser.parse_args()
    if not args.run_reviewed:
        raise SystemExit('Explicit reviewed action required')
    helper = HERE / 'resource_operator.py'
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == HELPER_SHA
    spec = importlib.util.spec_from_file_location('held_observed_resource_helper', helper)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.need(re.fullmatch('[a-f0-9]{64}', OBSERVED_SHA), 'observed_source_review_pending')
    pins = {**CODE_PINS, 'trial_observed.py': OBSERVED_SHA}
    source_bytes = {}
    for name, expected in pins.items():
        path = HERE / name
        m.need(path.resolve() == path and path.is_file(), 'observed_source_path')
        raw = path.read_bytes()
        m.need(0 < len(raw) <= 131072 and hashlib.sha256(raw).hexdigest() == expected, 'observed_source_changed')
        if path.suffix == '.py': compile(raw, name, 'exec')
        source_bytes[name] = raw
    m.need(json.loads(source_bytes['runtime-manifest.json']) == m.runtime_manifest(), 'reviewed_runtime_changed')
    m.safe_outer(CURATED)
    m.need(INPUT.resolve() == INPUT and set(p.name for p in INPUT.iterdir()) == m.PAYLOADS,
           'curated_input_inventory')
    bounds = {'originals.sqlite3': 134217728, 'descriptor.json': 65536,
              'terminal.bin': 1400000, 'rescue.bin': 524288, 'INPUT-MANIFEST.json': 16384}
    for name, maximum in bounds.items(): m.safe_file(INPUT / name, 0o444, maximum)
    m.need(m.digest_file(INPUT / 'INPUT-MANIFEST.json') == INPUT_SEAL, 'curated_manifest_changed')
    seal_path = CURATED / 'selector-seal.json'; m.safe_file(seal_path, 0o600, 65536)
    seal = json.loads(seal_path.read_bytes())
    m.need(seal.get('format') == 'dashboard-paper18-input-selection-seal-v1'
           and seal.get('selector_sha256') == m.SELECTOR_SHA256
           and seal.get('public_replay_sha256') == m.PUBLIC_REPLAY_SHA256
           and seal.get('input_manifest_sha256') == INPUT_SEAL
           and seal.get('originals_modified') is False, 'curation_seal_profile')
    outer = Path(tempfile.mkdtemp(prefix='paper18-observed-recovery-20261216-', dir=ROOT / 'ssl'))
    outer.chmod(0o700); m.safe_outer(outer)
    code = outer / 'code'; code.mkdir(mode=0o700)
    for name, raw in source_bytes.items():
        fd = os.open(code / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream: stream.write(raw)
        (code / name).chmod(0o444)
    code.chmod(0o555)
    call = m.docker_context(outer); image = m.identity(call); token = uuid4().hex
    m.save(outer / 'attempt-original.json', {
        'format': 'dashboard-paper18-observed-full-resource-attempt-v1', 'image': image, 'token': token,
        'operator_sha256': m.digest_file(Path(__file__)), 'helper_sha256': HELPER_SHA,
        'code_sha256': pins, 'input_manifest_sha256': INPUT_SEAL,
        'selector_seal_sha256': m.digest_file(seal_path),
        'prior_negative_receipt_sha256': '10765ea8e93f33790baef4ebf69a94d81510d804b5a1c9d5fa812c7f0752e55d',
        'requested_memory_bytes': 500000000, 'effective_memory_bytes': 499998720,
        'cpu_quota': 0.5, 'swap_bytes': 0, 'body_limit_seconds': 900, 'host_limit_seconds': 1050,
        'host_system': platform.system(), 'host_machine': platform.machine(),
        'changes': 'observation only; no algorithm, transport, timeout, retry, policy or resource repair',
        'additional_observers': 'bounded health/read rings, artifact-page timer, event-loop lag, cgroup sampling helpers',
        'same_previously_sealed_input_copies': True, 'cold_cache_claim': False,
        'outside_vm_filesystem_cache_and_emulation_included': False,
        'baseline_memory_subtracted': False, 'automatic_retry': False, 'bug_fixed_claim': False})
    cid = None; started = time.monotonic(); call.deadline = started + 1050
    samples = []; events = []; success = False; reason = None
    try:
        flags = m.flags(outer, token, code, INPUT)
        flags[flags.index('--name')+1] = 'dashboard-paper18-observed-' + token
        command = "import sys;sys.path.insert(0,'/trial-code');import trial_observed;trial_observed.main()"
        created = call(flags + ['--label', 'com.thedashboard.paper18-observed=' + token,
            '--env', 'TRIAL_INPUT_MANIFEST_SHA256=' + INPUT_SEAL,
            '--entrypoint', '/usr/local/bin/python', m.IMAGE, '-I', '-B', '-c', command]).stdout.decode().strip()
        m.need(re.fullmatch('[a-f0-9]{64}', created), 'observed_container_id')
        cid = created; m.owned(call, cid, token)
        projection = '{"mounts":{{json .Mounts}},"network":{{json .HostConfig.NetworkMode}},"readonly":{{json .HostConfig.ReadonlyRootfs}},"ports":{{json .HostConfig.PortBindings}},"cpu":{{json .HostConfig.NanoCpus}},"memory":{{json .HostConfig.Memory}},"memory_swap":{{json .HostConfig.MemorySwap}},"pids":{{json .HostConfig.PidsLimit}},"user":{{json .Config.User}}}'
        profile = json.loads(call(['inspect', cid, '--format', projection]).stdout)
        binds = {row['Destination']: row for row in profile['mounts'] if row['Type'] == 'bind'}
        expected = {'/trial-code': code, '/trial-input': INPUT}
        m.need(set(binds) == set(expected) and all(not row['RW'] and row['Source'] == str(expected[name])
               for name, row in binds.items()) and profile['network'] == 'none'
               and profile['readonly'] and not profile['ports'] and profile['cpu'] == 500000000
               and profile['memory'] == profile['memory_swap'] == 500000000
               and profile['pids'] == 128 and profile['user'] == '10001:10001', 'observed_profile')
        m.save(outer / 'container-original.json', {'container_id': cid, 'token': token, 'profile': profile})
        call(['start', cid]); next_sample = started; last_notice = started
        while True:
            m.need(time.monotonic()-started < 1050, 'observed_host_deadline')
            state = json.loads(call(['inspect', cid, '--format', '{{json .State}}']).stdout)
            logs = call(['logs', cid], check=False, bound=262144)
            m.need(logs.returncode == 0 and len(logs.stdout)+len(logs.stderr) <= 262144, 'observed_output_bound')
            if state['Running'] and time.monotonic() >= next_sample:
                sample = call(['exec', cid, '/usr/local/bin/python', '-I', '-B', '-c', m.CGROUP],
                              timeout=12, check=False, bound=16384)
                if sample.returncode == 0:
                    samples.append({'host_elapsed_seconds': time.monotonic()-started, **json.loads(sample.stdout)})
                else:
                    samples.append({'host_elapsed_seconds': time.monotonic()-started,
                                    'sampler_exit_code': sample.returncode, 'sample_unavailable': True})
                next_sample = time.monotonic()+20
            if not state['Running']:
                m.save(outer / 'process-original.json', {'exit_code': state['ExitCode'],
                    'oom_killed': state['OOMKilled'], 'stdout_bytes': len(logs.stdout),
                    'stderr_bytes': len(logs.stderr), 'host_seconds': time.monotonic()-started})
                events = [json.loads(line) for line in logs.stdout.splitlines()]
                m.need(len(events) <= 512, 'observed_event_bound')
                m.save(outer / 'events-original.json', events)
                finals = [event for event in events if event.get('event') == 'result']
                m.need(len(finals) == 1, 'observed_unique_result')
                m.need(time.monotonic()-started < 1050, 'observed_host_deadline')
                elapsed = finals[0].get('elapsed_seconds')
                success = (state['ExitCode'] == 0 and not state['OOMKilled'] and not logs.stderr
                           and finals[0].get('ok') is True and type(elapsed) in (int, float)
                           and 0 <= elapsed <= 900)
                if not success: reason = 'observed_full_profile_refused'
                break
            if time.monotonic()-last_notice >= 55:
                print(json.dumps({'event': 'operator_progress', 'host_seconds': round(time.monotonic()-started),
                                  'running': True, 'resource_samples': len(samples)}), flush=True)
                last_notice = time.monotonic()
            time.sleep(2)
    except BaseException as error:
        reason = str(error) if type(error) is RuntimeError else 'observed_operator_failed'
    finally:
        finish_owned_attempt(m, call, outer, cid, token, samples, reason, started)
    print(json.dumps({'ok': success, 'receipt_directory': str(outer), 'fixed_reason': reason,
                      'automatic_retry': False, 'production_changes': 0}), flush=True)
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
