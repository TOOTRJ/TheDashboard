"""Rebuild the public delivery offline. No credentials, dispatch or trial actions."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import ModuleType


HERE = Path(__file__).resolve().parent
WORKER = HERE.parents[1]
FROZEN = HERE.parent/'paper-cooperative-hosted-quota-20261219'
DIAGNOSTICS = HERE.parent/'paper-recovery-profile-20261220'
MANIFEST = '54aa7bac77925ce840ef441f65f9ba390382f60a7bc4286fa6e17bc05f9295b4'
PACKAGE = 'candidate-public-package.json'
CHILD = {'PATH': os.defpath, 'LANG': 'C.UTF-8', 'PYTHON_DOTENV_DISABLED': '1', 'VN_DOTENV_DISABLED': '1'}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, digest, limit=131072):
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
         and info.st_nlink == 1 and 0 < info.st_size <= limit, 'public_member')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
        raw = stream.read(limit+1)
    need(len(raw) == info.st_size and sha(raw) == digest, 'public_digest')
    return raw


def load(path, digest):
    # Only reviewed preparation tools are executed. Never import the worker or trial.
    mod = ModuleType(path.stem)
    mod.__file__ = str(path)
    exec(compile(checked(path, digest), str(path), 'exec'), mod.__dict__)
    return mod


def manifest():
    return json.loads(checked(HERE/'manifest.json', MANIFEST))


def inventory(folder, pins):
    need({p.name for p in folder.iterdir()} == set(pins), 'helper_inventory')
    for name, digest in pins.items():
        compile(checked(folder/name, digest), name, 'exec')


def assemble(folder):
    data = manifest()
    profile = load(DIAGNOSTICS/'prepare_diagnostics.py', data['prepare_diagnostics_sha256'])
    original = profile.assemble(folder)
    for name, digest in data['before'].items():
        if name not in original:
            with (folder/name).open('xb') as stream:
                stream.write(checked(FROZEN/name, digest))
    inventory(folder, data['before'])
    subprocess.run(['git', 'apply', '--whitespace=error', '-'], cwd=folder,
                   input=checked(HERE/'package.patch', data['patch_sha256']),
                   env={**CHILD, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                        'GIT_CEILING_DIRECTORIES': str(folder.parent)}, timeout=10, check=True)
    inventory(folder, data['after'])
    return data


def verify(folder, *, runtime=WORKER):
    data = manifest()
    pins = data['after']
    inventory(folder, pins)

    def helper(name):
        return load(folder/name, pins[name])

    builder = helper('build_candidate_package.py')
    builder.WORKER = runtime
    builder.LEGACY = HERE.parent/'paper18-recovery-quota-20261216/runtime-manifest.json'
    built = builder.build()
    raw = checked(HERE/PACKAGE, data['package_sha256'], data['package_bytes'])
    need(built['package.json'] == raw and len(raw) == data['package_bytes'], 'transport_bytes')
    stage = helper('hosted_staging.py')
    parent = helper('hosted_operator.py')
    reader = helper('hosted_receipts.py')
    verifier = helper('verify_receipts.py')
    parent.ready_pins()
    verifier.ready_pins()
    need(sha(raw) == stage.PACKAGE_SHA256 == parent.PACKAGE_SHA256 == verifier.PACKAGE,
         'envelope_binding')
    members = dict(stage.parse_package(raw, expected_sha256=stage.PACKAGE_SHA256))
    code = {k[5:]: sha(v) for k,v in members.items() if k.startswith('code/')}
    need(len(members) == data['members'] == 147 and len(code) == 4
         and data['runtime_files'] == stage.RUNTIME_FILES == 143
         and data['runtime_bytes'] == stage.RUNTIME_BYTES == 2164880, 'public_inventory')
    need(code == stage.CODE_SHA256 == parent.PINS == verifier.PINS
         and code['runtime-manifest.json'] == sha(built['runtime-manifest.json'])
         == data['runtime_manifest_sha256']
         and sha(built['package-manifest.json']) == verifier.PACKAGE_MANIFEST
         == data['package_manifest_sha256'], 'code_binding')
    need(stage.SOURCE == parent.SOURCE == verifier.SOURCE == data['runtime_sha256']
         and stage.APP_SOURCE == parent.APP_SOURCE == verifier.APP_SOURCE == reader.SOURCE
         and stage.SOURCE != reader.SOURCE and stage.LOCK == parent.LOCK == verifier.LOCK
         and parent.PYTHON_SHA == stage.BINARY and parent.INPUT_SEAL == verifier.SEAL, 'source_binding')
    need(stage.TARGET == parent.TARGET == reader.TARGET == verifier.TARGET
         and stage.CLOSED == parent.CLOSED and stage.FORBIDDEN == parent.FORBIDDEN == reader.FORBIDDEN
         and stage.NEW == parent.STAGING == reader.NEW and stage.INPUT == parent.INPUT
         and str(stage.PACKAGE) == str(parent.PACKAGE) == data['remote_package']
         and str(reader.ATTEMPT) == str(parent.ATTEMPT) == data['attempt']
         and parent.ATTEMPT != parent.PREVIOUS, 'target_binding')
    need(parent.REVIEWED_HEAD == verifier.REVIEWED_HEAD == data['reviewed_head']
         and parent.REVIEWED_CI_RUN == verifier.REVIEWED_CI_RUN == data['runtime_ci']
         and verifier.OPERATOR == pins['hosted_operator.py']
         and verifier.PARENT_OPERATOR == parent.PARENT_OPERATOR_SHA256
         and verifier.PRIOR == parent.PRIOR_INVENTORIES == data['prior_inventory_sha256']
         and set(verifier.PRIOR) == {'first', 'attempt02', 'cooperative01'}, 'review_binding')
    checked(FROZEN/'hosted_operator.py', verifier.PARENT_OPERATOR)
    checked(FROZEN/'verify_receipts.py', verifier.PARENT_VERIFIER)
    need((parent.CHILD_SECONDS, parent.WHOLE_SECONDS, verifier.CAP) == (900, 1050, 499998720)
         and verifier.MAXIMUM == reader.MAXIMUM
         and set(verifier.SEVEN) == set(parent.RECEIPT_MAX), 'bounds')
    inventory(folder, pins)
    return raw


def tests(folder):
    # Isolated interpreter and only synthetic fixtures. A partial discovery fails.
    code = """import sys, unittest
sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.discover(sys.path[0])
result = unittest.TextTestRunner().run(suite)
sys.exit(not (result.wasSuccessful() and result.testsRun == 73 and not result.skipped))
"""
    subprocess.run([sys.executable, '-I', '-B', '-c', code, str(folder)], check=True, cwd=folder,
                   timeout=90, env=CHILD)


def check(root, *, export):
    folder = root/'tools'
    assemble(folder)
    raw = verify(folder)
    tests(folder)
    inventory(folder, manifest()['after'])
    report = {'package_bytes': len(raw), 'package_sha256': sha(raw), 'synthetic_tests': 73,
              'hosted_trial_run': False, 'resource_qualified': False}
    if export:
        outgoing = root/'incoming'
        outgoing.mkdir(mode=0o700)
        path = outgoing/PACKAGE
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        checked(path, sha(raw), len(raw))
        report.update(public_package=str(path), local_tools=str(folder))
    return report


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode, 'use_python_I_B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true', help='Leave a fresh local delivery under /private/tmp')
    args = parser.parse_args()
    if args.prepare:
        root = Path(tempfile.mkdtemp(prefix='dashboard-bounded-public-upload-20261221-', dir='/private/tmp'))
        result = check(root, export=True)
    else:
        with tempfile.TemporaryDirectory(prefix='dashboard-bounded-review-') as root:
            result = check(Path(root).resolve(), export=False)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
