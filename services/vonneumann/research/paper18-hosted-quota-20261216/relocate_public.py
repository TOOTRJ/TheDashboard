"""One explicit relocation of three checksum-pinned public upload copies only."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

APP = Path('/app')
STAGING = Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
DESTINATION = STAGING/'code'
TARGET = {'RAILWAY_PROJECT_ID': '38facb49-4de9-4d66-85aa-2861e0306dcf',
          'RAILWAY_ENVIRONMENT_ID': '9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
          'RAILWAY_SERVICE_ID': '8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
          'RAILWAY_DEPLOYMENT_ID': '6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
FILES = {'trial_hosted.py': (38234, '7519dfb4226c5666b5a09e20bc3f66acb4abcb05e00768e2e5b2574ed11d39f5'),
         'adapter.py': (26263, '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0'),
         'runtime-manifest.json': (20697, '8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8')}


def need(value):
    if not value: raise ValueError('public_relocation_refused')


def file_identity(info):
    return (info.st_dev, info.st_ino, info.st_uid, info.st_gid,
            stat.S_IMODE(info.st_mode), info.st_nlink, info.st_size, info.st_mtime_ns)


def directory(path):
    need(path.resolve(strict=True) == path)
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == info.st_gid == 0
         and stat.S_IMODE(info.st_mode) == 0o700)
    return info.st_dev, info.st_ino


def absent(path):
    try: path.lstat()
    except FileNotFoundError: return
    raise ValueError('public_relocation_refused')


def checked_copy(path, size, digest):
    need(path.resolve(strict=True) == path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0
             and before.st_nlink == 1 and stat.S_IMODE(before.st_mode) in (0o600, 0o644)
             and before.st_size == size and size <= 131072)
        raw = stream.read(size+1); after = os.fstat(stream.fileno())
    need(len(raw) == size and hashlib.sha256(raw).hexdigest() == digest)
    need(file_identity(before) == file_identity(after) == file_identity(path.lstat()))
    return file_identity(before)


def guard():
    need(os.getpid() > 1 and os.getuid() == os.geteuid() == os.getgid() == 0)
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == 'linux'
         and sys.version_info[:3] == (3, 12, 14) and sys.implementation.name == 'cpython')
    need(all(os.environ.get(name) == value for name, value in TARGET.items()))
    need(APP.resolve(strict=True) == APP and Path.cwd() == APP)


def relocate():
    guard()
    directories = {path: directory(path) for path in (STAGING, DESTINATION, STAGING/'input')}
    need({path.name for path in STAGING.iterdir()} == {'code', 'input'})
    need(not any(DESTINATION.iterdir()) and not any((STAGING/'input').iterdir()))
    originals = {}
    for name, (size, digest) in FILES.items():
        absent(DESTINATION/name)
        originals[name] = checked_copy(APP/name, size, digest)
    # Finish every validation before the first rename; no overwrite or repair.
    need(all(directory(path) == original for path, original in directories.items()))
    need(all(original[0] == directories[DESTINATION][0] for original in originals.values()))
    need(not any(DESTINATION.iterdir()))
    for name in FILES:
        absent(DESTINATION/name)
        need(file_identity((APP/name).lstat()) == originals[name])
    for name in FILES:
        os.rename(APP/name, DESTINATION/name)
    need({path.name for path in DESTINATION.iterdir()} == set(FILES))
    need(all(directory(path) == original for path, original in directories.items()))
    for name, (size, digest) in FILES.items():
        need(checked_copy(DESTINATION/name, size, digest) == originals[name])
        absent(APP/name)
    return {'ok': True, 'moved_public_files': 3, 'hashes_and_inodes_preserved': True,
            'private_bodies_read': 0, 'canonical_app_files_changed': False, 'automatic_retry': False}


if __name__ == '__main__':
    try: result = relocate()
    except BaseException:
        result = {'ok': False, 'failure': 'public_relocation_refused_or_partial', 'automatic_retry': False}
    print(json.dumps(result, sort_keys=True), flush=True)
    raise SystemExit(0 if result['ok'] else 1)
