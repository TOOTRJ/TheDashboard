"""Materialize the reviewed reporter and its three consumers in a new offline tree.

The historical runtime/package guards remain in force. This prepares source for
local review and tests. It has no hosting, transfer or dispatch operation.
"""
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
FROZEN = HERE.parent/'paper-cooperative-hosted-quota-20261219'
PINS = {
    'trial_cooperative.py': '2762b6a2b576fa2b4a04b592bd3be3c93e561563220a27c57f0ee7215e7dbf26',
    'hosted_operator.py': 'c22bc951f6d10b6088451d6a33e3fff72cb5a0a4321dfa0d68677927e51a1518',
    'verify_receipts.py': '8a5a13c2254226c4a1d3cbe5dca9a3ca23d0e0eb236d5a1db9f461780512dbff',
    'adapter.py': '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
}
PATCH = '20e084ec3dd9bca23a41827ecb6bd2508a5a3a6222ad2b35d13e516bbb979ed6'
REPORTER = '764a146cbd4b3900a5b40a2c0c80145cf9db8c75f83ecb0be1cd2f74466da648'


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('diagnostic_source_changed')
    return raw


def assemble(folder):
    folder.mkdir(parents=True, exist_ok=False, mode=0o700)
    for name, expected in PINS.items():
        (folder/name).write_bytes(pinned(FROZEN/name, expected))
    (folder/'recovery_progress.py').write_bytes(pinned(HERE/'recovery_progress.py', REPORTER))
    subprocess.run(['git', 'apply', '-'], input=pinned(HERE/'forward.patch', PATCH), cwd=folder,
                   env={'PATH': os.defpath, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                        'GIT_CEILING_DIRECTORIES': str(folder.parent)},
                   check=True, timeout=10)
    if {leaf.name for leaf in folder.iterdir()} != set(PINS) | {'recovery_progress.py'}:
        raise ValueError('diagnostic_inventory')
    files = {}
    for leaf in sorted(folder.iterdir()):
        raw = leaf.read_bytes()
        compile(raw, leaf.name, 'exec')
        files[leaf.name] = sha256(raw).hexdigest()
    return files


if __name__ == '__main__':
    folder = Path(tempfile.mkdtemp(prefix='dashboard-public-diagnostics-'))/'research'/'offline'
    print(json.dumps({'source': str(folder), 'sha256': assemble(folder)}, sort_keys=True))
