"""One reviewed retained-recipe fresh-connection HTTP probe, with no economic replay."""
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

ROOT = Path('/Users/redjester/Projects/Next/TheDashboard')
HERE = Path(__file__).resolve().parent
ORIGINAL_OUTER = ROOT / 'ssl/paper18-recovery-quota-20261216-a1xmqkem'
CODE, INPUT = ORIGINAL_OUTER / 'code', ORIGINAL_OUTER / 'input'
HELPER_SHA = '182e4af62c609c5f88a1f6bb9b04ddc181ab7cecc05325f56f9970aec2402eec'
INPUT_SEAL = 'e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
SOURCE_PINS = {
    'recipe_fresh_http_diagnostic.py': 'e100e403c627224a7f67f32f5d24a518a78a7a753adbfd55be3a78864df003b9',
    'http_diagnostic.py': '2b264c47e3331004b528559cab6c9017ba052197afe619d7ed1df8851e29f3f1',
}


def main():
    helper = HERE / 'resource_operator.py'
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == HELPER_SHA
    spec = importlib.util.spec_from_file_location('held_resource_helper', helper)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.safe_outer(ORIGINAL_OUTER)
    m.need(CODE.resolve() == CODE and INPUT.resolve() == INPUT
           and set(p.name for p in CODE.iterdir()) == m.CODE_NAMES
           and set(p.name for p in INPUT.iterdir()) == m.PAYLOADS, 'held_leaf_inventory')
    maxima = {'originals.sqlite3': 134217728, 'descriptor.json': 65536,
              'terminal.bin': 1400000, 'rescue.bin': 524288, 'INPUT-MANIFEST.json': 16384}
    for name in m.CODE_NAMES:
        m.safe_file(CODE / name, 0o444, 131072)
        m.need(m.digest_file(CODE / name) == m.digest_file(HERE / name), 'frozen_code_changed')
    for name, maximum in maxima.items(): m.safe_file(INPUT / name, 0o444, maximum)
    m.need(m.digest_file(INPUT / 'INPUT-MANIFEST.json') == INPUT_SEAL, 'held_manifest_changed')
    selector_seal_path = ORIGINAL_OUTER / 'selector-seal.json'
    m.safe_file(selector_seal_path, 0o600, 65536)
    seal = json.loads(selector_seal_path.read_bytes())
    m.need(seal.get('format') == 'dashboard-paper18-input-selection-seal-v1'
           and seal.get('input_manifest_sha256') == INPUT_SEAL
           and seal.get('selector_sha256') == m.SELECTOR_SHA256
           and seal.get('public_replay_sha256') == m.PUBLIC_REPLAY_SHA256
           and seal.get('originals_modified') is False, 'held_selector_seal')
    raw_sources = {}
    for name, expected in SOURCE_PINS.items():
        path = HERE / name
        m.need(path.resolve() == path and path.is_file(), 'diagnostic_source_path')
        raw = path.read_bytes()
        m.need(0 < len(raw) <= 32768 and hashlib.sha256(raw).hexdigest() == expected, 'diagnostic_source_changed')
        compile(raw, name, 'exec'); raw_sources[name] = raw
    outer = Path(tempfile.mkdtemp(prefix='paper18-recipe-fresh-http-20261216-', dir=ROOT / 'ssl'))
    outer.chmod(0o700); m.safe_outer(outer)
    leaf = outer / 'diagnostic'; leaf.mkdir(mode=0o700)
    for name, raw in raw_sources.items():
        fd = os.open(leaf / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream: stream.write(raw)
        (leaf / name).chmod(0o444)
    leaf.chmod(0o555)
    call = m.docker_context(outer); image = m.identity(call); token = uuid4().hex
    m.save(outer / 'attempt-original.json', {
        'format': 'dashboard-paper18-retained-recipe-fresh-http-attempt-v1', 'image': image,
        'token': token, 'operator_sha256': m.digest_file(Path(__file__)),
        'reviewed_helper_sha256': HELPER_SHA, 'diagnostic_source_sha256': SOURCE_PINS,
        'input_manifest_sha256': INPUT_SEAL, 'selector_seal_sha256': m.digest_file(selector_seal_path),
        'private_read_scope': 'five previously curated sealed copies; whole-file integrity and recipe-only restoration',
        'feed_constructed': False, 'configuration_selected': False,
        'economic_replay': False, 'provider_calls': False, 'native_mutations': False,
        'retry': False, 'fixed_health_requests': 6, 'max_keepalive_connections': 0, 'persistent_client': True, 'body_limit_seconds': 150, 'host_limit_seconds': 200,
        'full_resource_acceptance_claim': False})
    cid = None; started = time.monotonic(); call.deadline = started + 200
    success = False; reason = None
    try:
        args = m.flags(outer, token, CODE, INPUT)
        args[args.index('--name')+1] = 'dashboard-paper18-recipe-fresh-http-' + token
        command = "import sys;sys.path.insert(0,'/trial-code');sys.path.insert(0,'/diagnostic');import recipe_fresh_http_diagnostic;recipe_fresh_http_diagnostic.main()"
        created = call(args + ['--mount', f'type=bind,src={leaf},dst=/diagnostic,readonly',
            '--label', 'com.thedashboard.paper18-recipe-only=' + token,
            '--env', 'TRIAL_INPUT_MANIFEST_SHA256=' + INPUT_SEAL,
            '--entrypoint', '/usr/local/bin/python', m.IMAGE, '-I', '-B', '-c', command]).stdout.decode().strip()
        m.need(re.fullmatch('[a-f0-9]{64}', created), 'diagnostic_container_id')
        cid = created; m.owned(call, cid, token)
        mounts = json.loads(call(['inspect', cid, '--format', '{{json .Mounts}}']).stdout)
        binds = {row['Destination']: row for row in mounts if row['Type'] == 'bind'}
        expected = {'/trial-code': CODE, '/trial-input': INPUT, '/diagnostic': leaf}
        m.need(set(binds) == set(expected) and all(not row['RW'] and row['Source'] == str(expected[name])
               for name, row in binds.items()), 'recipe_diagnostic_mounts')
        m.save(outer / 'container-original.json', {'container_id': cid, 'token': token,
            'mount_destinations': sorted(expected), 'parent_private_directory_mounted': False})
        result = call(['start', '--attach', cid], timeout=195, check=False, bound=131072)
        events = [json.loads(line) for line in result.stdout.splitlines()]
        m.need(len(events) <= 20, 'diagnostic_event_bound')
        m.save(outer / 'events-original.json', events)
        m.save(outer / 'process-original.json', {'exit_code': result.returncode,
            'stderr_bytes': len(result.stderr), 'stdout_bytes': len(result.stdout),
            'host_seconds': time.monotonic()-started})
        finals = [event for event in events if event.get('event') == 'result']
        m.need(len(finals) == 1 and time.monotonic()-started < 200, 'diagnostic_result_or_deadline')
        success = result.returncode == 0 and not result.stderr and finals[0].get('ok') is True
    except BaseException as error:
        reason = str(error) if type(error) is RuntimeError else 'retained_recipe_diagnostic_failed'
        m.save(outer / 'failure-original.json', {'fixed_reason': reason, 'details_suppressed': True})
    finally:
        call.deadline = None
        if cid is None: cid = m.resolve_uncertain_create(call, token)
        m.save(outer / 'cleanup-original.json', m.cleanup(call, cid, token) if cid else
               {'container_created': False, 'label_inventory_empty': True})
    print(json.dumps({'ok': success, 'receipt_directory': str(outer),
        'recipe_restore_only': True, 'economic_replay': False, 'retry': False,
        'fixed_reason': reason}), flush=True)
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
