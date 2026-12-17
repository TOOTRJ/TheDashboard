"""One public parser-CPU scheduling diagnostic; never mount the replay input."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import tempfile
import time
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = Path('/Users/redjester/Projects/Next/TheDashboard')
CODE = ROOT / 'ssl/paper18-recovery-quota-20261216-a1xmqkem/code'
OPERATOR_SHA = '182e4af62c609c5f88a1f6bb9b04ddc181ab7cecc05325f56f9970aec2402eec'


def main():
    source = HERE / 'resource_operator.py'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == OPERATOR_SHA
    spec = importlib.util.spec_from_file_location('reviewed_resource_operator', source)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    module.need(CODE.resolve() == CODE and set(p.name for p in CODE.iterdir()) == module.CODE_NAMES,
                'public_code_inventory')
    for name in module.CODE_NAMES:
        module.safe_file(CODE / name, 0o444, 131072)
        module.need(module.digest_file(CODE / name) == module.digest_file(HERE / name), 'frozen_public_code_changed')
    diagnostic = HERE / 'http_cpu_diagnostic.py'
    raw = diagnostic.read_bytes()
    module.need(0 < len(raw) <= 32768, 'diagnostic_code_bound')
    compile(raw, 'http_cpu_diagnostic.py', 'exec')
    outer = Path(tempfile.mkdtemp(prefix='paper18-http-cpu-scheduling-20261216-', dir=ROOT / 'ssl'))
    outer.chmod(0o700); module.safe_outer(outer)
    leaf = outer / 'diagnostic'; leaf.mkdir(mode=0o700)
    fd = os.open(leaf / 'http_cpu_diagnostic.py', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream: stream.write(raw)
    (leaf / 'http_cpu_diagnostic.py').chmod(0o444)
    reference = (HERE / 'http_diagnostic.py').read_bytes()
    module.need(hashlib.sha256(reference).hexdigest() == '2b264c47e3331004b528559cab6c9017ba052197afe619d7ed1df8851e29f3f1', 'public_http_reference_changed')
    fd = os.open(leaf / 'http_diagnostic.py', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream: stream.write(reference)
    (leaf / 'http_diagnostic.py').chmod(0o444); leaf.chmod(0o555)
    call = module.docker_context(outer); image = module.identity(call); token = uuid4().hex
    module.save(outer / 'attempt-original.json', {
        'format': 'dashboard-paper18-public-http-cpu-attempt-v1',
        'image': image, 'token': token, 'diagnostic_sha256': hashlib.sha256(raw).hexdigest(),
        'operator_sha256': module.digest_file(Path(__file__)), 'client_mode': 'same-loop',
        'public_reference_sha256': hashlib.sha256(reference).hexdigest(), 'reviewed_helper_sha256': OPERATOR_SHA,
        'public_code_sha256': {name: module.digest_file(CODE / name) for name in sorted(module.CODE_NAMES)},
        'private_input_mounted': False, 'private_originals_read': False,
        'dataset_replayed': False, 'service_none': True, 'retry': False,
        'host_deadline_seconds': 130, 'body_timeout_seconds': 75, 'cleanup_grace_seconds': 25})
    cid = None; started = time.monotonic(); call.deadline = started + 130
    success = False; reason = None
    try:
        args = module.flags(outer, token, CODE, leaf)
        args[args.index('--name')+1] = 'dashboard-paper18-http-cpu-' + token
        mount = args.index('type=bind,src=' + str(leaf) + ',dst=/trial-input,readonly')
        args[mount] = 'type=bind,src=' + str(leaf) + ',dst=/diagnostic,readonly'
        command = "import sys;sys.path.insert(0,'/trial-code');sys.path.insert(0,'/diagnostic');import http_cpu_diagnostic;http_cpu_diagnostic.main()"
        created = call(args + ['--env', 'PUBLIC_HTTP_CPU_CLIENT=same-loop', '--label', 'com.thedashboard.paper18-http-only=' + token,
            '--entrypoint', '/usr/local/bin/python', module.IMAGE, '-I', '-B', '-c', command]).stdout.decode().strip()
        module.need(re.fullmatch('[a-f0-9]{64}', created), 'diagnostic_container_id')
        cid = created; module.owned(call, cid, token)
        # A literal two-bind inventory also excludes the curated input mount.
        mounts = json.loads(call(['inspect', cid, '--format', '{{json .Mounts}}']).stdout)
        binds = {row['Destination']: row for row in mounts if row['Type'] == 'bind'}
        module.need(set(binds) == {'/trial-code', '/diagnostic'}
            and binds['/trial-code']['Source'] == str(CODE)
            and binds['/diagnostic']['Source'] == str(leaf)
            and all(not row['RW'] for row in binds.values()), 'diagnostic_mounts')
        module.save(outer / 'container-original.json', {'container_id': cid, 'token': token, 'private_input_mounted': False})
        result = call(['start', '--attach', cid], timeout=125, check=False, bound=131072)
        events = [json.loads(line) for line in result.stdout.splitlines()]
        module.need(len(events) <= 16, 'diagnostic_event_bound')
        module.save(outer / 'events-original.json', events)
        module.save(outer / 'process-original.json', {'exit_code': result.returncode,
            'stderr_bytes': len(result.stderr), 'stdout_bytes': len(result.stdout),
            'host_seconds': time.monotonic()-started})
        finals = [event for event in events if event.get('event') == 'result']
        module.need(len(finals) == 1, 'diagnostic_unique_result')
        module.need(time.monotonic()-started < 130, 'diagnostic_host_deadline')
        success = result.returncode == 0 and not result.stderr and finals[0].get('ok') is True
        client = finals[0].get('client')
        if success:
            success = (type(client) is dict and client.get('load_active_at_response') is True
                       and type(client.get('load_turns_during_request')) is int
                       and client['load_turns_during_request'] > 0)
            if not success:
                reason = 'response_not_proven_under_load'
                module.save(outer / 'failure-original.json', {'fixed_reason': reason,
                    'http_response_succeeded': True, 'under_load_responsiveness_accepted': False})
    except BaseException as error:
        reason = str(error) if type(error) is RuntimeError else 'http_cpu_diagnostic_failed'
        module.save(outer / 'failure-original.json', {'fixed_reason': reason, 'details_suppressed': True})
    finally:
        call.deadline = None
        if cid is None: cid = module.resolve_uncertain_create(call, token)
        module.save(outer / 'cleanup-original.json', module.cleanup(call, cid, token) if cid else
                    {'container_created': False, 'label_inventory_empty': True})
    print(json.dumps({'ok': success, 'receipt_directory': str(outer),
        'private_inputs_mounted': False, 'dataset_replayed': False, 'fixed_reason': reason,
        'retry': False}), flush=True)
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
