"""Prepared fixed-path PUBLIC package staging; no upload, replay or app change.

Imports are inert. The CLI refuses pending pins. A separate reviewed invocation
may create/seal only this new subtree; reused private inputs are metadata-only.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

OLD = Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
NEW = OLD/'cooperative-a40ff2fefc4e-20261219'
INPUT, INCOMING = OLD/'input', NEW/'incoming'
PACKAGE = INCOMING/'candidate-public-package.json'
PACKAGE_SHA256 = '280991be94f37cd8ae1136a9471bafae3137c50449b6ee2189518018b4d0474e'
CODE_SHA256 = {'adapter.py': '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
               'trial_cooperative.py': '2762b6a2b576fa2b4a04b592bd3be3c93e561563220a27c57f0ee7215e7dbf26',
               'runtime-manifest.json': '6191a6cc905018c534708d48b1abfe81c99af5bd6eed4b2d03abd596d8e7bd7a'}
TARGET = {'RAILWAY_PROJECT_ID': '38facb49-4de9-4d66-85aa-2861e0306dcf',
          'RAILWAY_ENVIRONMENT_ID': '9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
          'RAILWAY_SERVICE_ID': '8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
          'RAILWAY_DEPLOYMENT_ID': '6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
SOURCE = 'a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e'
APP_SOURCE = '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
IDENTITY_MODULE = '4484cc8f3f1c779b7fa23f70473b3d291db9a4d6f011b3802f98826a978b139d'
LOCK = '35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'
BINARY = '4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3'
RUNTIME_FILES, RUNTIME_BYTES, MEMBERS = 143, 2162536, 146
PACKAGE_FORMAT = 'dashboard-cooperative-public-package-v1'
MANIFEST_FORMAT = 'dashboard-cooperative-public-package-manifest-v1'
MAX_PACKAGE_BYTES, MAX_MANIFEST_BYTES = 24*1024*1024, 64*1024
MAX_MEMBER_BYTES, MAX_TOTAL_BYTES = 2*1024*1024, 16*1024*1024
CODE_NAMES = {'adapter.py', 'trial_cooperative.py', 'runtime-manifest.json'}
REQUIRED = {'requirements.txt', 'start-worker.sh', 'tools/native_tls_preflight.py',
            'tools/native_session_canary.py', 'tools/provider_read_canary.py',
            'tools/paper_controller_canary.py'}
INPUT_SIZES = {'originals.sqlite3': 104984576, 'descriptor.json': 1797,
               'terminal.bin': 315629, 'rescue.bin': 236476, 'INPUT-MANIFEST.json': 507}


class Refused(RuntimeError): pass


def need(value, reason):
    if not value: raise Refused(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def sha(raw): return hashlib.sha256(raw).hexdigest()


def digest(value):
    need(type(value) is str and re.fullmatch('[a-f0-9]{64}', value) is not None, 'digest')
    return value


def fields(value, expected):
    need(type(value) is dict and set(value) == set(expected), 'package_schema')


def strict_json(raw, maximum):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, 'package_bound')
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate_json_key'); result[key] = value
        return result
    def invalid(_): raise Refused('json_number')
    def integer(token):
        need(len(token) <= 20, 'json_number'); return int(token)
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_int=integer,
                          parse_float=invalid, parse_constant=invalid)
    except Refused: raise
    except (ValueError, TypeError, UnicodeError, RecursionError):
        raise Refused('package_json') from None


def safe_path(name):
    need(type(name) is str and name.isascii() and len(name) <= 256
         and '\\' not in name and '\x00' not in name, 'package_path')
    path = PurePosixPath(name)
    need(not path.is_absolute() and str(path) == name and bool(path.parts)
         and all(part not in ('', '.', '..') and not part.startswith('.env')
                 for part in path.parts), 'package_path')
    return path


def parse_package(raw, *, expected_sha256):
    """Validate all PUBLIC members before returning any extraction work."""
    digest(expected_sha256)
    need(expected_sha256 != '0'*64 and sha(raw) == expected_sha256, 'package_pin')
    value = strict_json(raw, MAX_PACKAGE_BYTES)
    fields(value, {'format', 'manifest_sha256', 'manifest', 'contents_base64'})
    need(value['format'] == PACKAGE_FORMAT and canonical(value) == raw, 'package_format')
    manifest = value['manifest']; fields(manifest, {'format', 'records'})
    need(manifest['format'] == MANIFEST_FORMAT, 'package_manifest_format')
    manifest_raw = canonical(manifest)
    need(len(manifest_raw) <= MAX_MANIFEST_BYTES
         and digest(value['manifest_sha256']) == sha(manifest_raw), 'package_manifest_pin')
    records, contents = manifest['records'], value['contents_base64']
    need(type(records) is list and type(contents) is list
         and len(records) == len(contents) == MEMBERS, 'package_count')
    names, decoded, runtime_records, code = [], [], [], {}
    total = 0
    for record, encoded in zip(records, contents):
        fields(record, {'path', 'bytes', 'sha256'})
        name = record['path']; path = safe_path(name)
        need(type(record['bytes']) is int and 0 <= record['bytes'] <= MAX_MEMBER_BYTES, 'member_bound')
        digest(record['sha256'])
        need(type(encoded) is str and encoded.isascii()
             and len(encoded) <= (MAX_MEMBER_BYTES+2)//3*4, 'member_base64')
        try: body = base64.b64decode(encoded, validate=True)
        except (ValueError, TypeError): raise Refused('member_base64') from None
        need(base64.b64encode(body).decode('ascii') == encoded
             and len(body) == record['bytes'] and sha(body) == record['sha256'], 'member_hash')
        total += len(body); need(total <= MAX_TOTAL_BYTES, 'package_total_bound')
        if path.parts[0] == 'runtime':
            relative = path.relative_to('runtime').as_posix()
            need(relative in REQUIRED or (relative.startswith('vonneumann/') and relative.endswith('.py')), 'runtime_allowlist')
            runtime_records.append({'path': relative, 'bytes': len(body), 'sha256': sha(body)})
        else:
            need(len(path.parts) == 2 and path.parts[0] == 'code'
                 and path.parts[1] in CODE_NAMES, 'code_allowlist')
            code[path.parts[1]] = body
        names.append(name); decoded.append((name, body))
    need(names == sorted(set(names)) and set(code) == CODE_NAMES, 'package_inventory')
    need(len(runtime_records) == RUNTIME_FILES
         and sum(row['bytes'] for row in runtime_records) == RUNTIME_BYTES
         and sha(canonical(runtime_records)) == SOURCE
         and REQUIRED <= {row['path'] for row in runtime_records}, 'runtime_identity')
    need(all(pin != '0'*64 and sha(code[name]) == pin for name, pin in CODE_SHA256.items()), 'code_pin')
    inner = strict_json(code['runtime-manifest.json'], MAX_MANIFEST_BYTES)
    fields(inner, {'lock_sha256', 'python_executable_sha256', 'records', 'requirements', 'runtime_sha256'})
    need(inner['runtime_sha256'] == SOURCE and inner['lock_sha256'] == LOCK
         and inner['python_executable_sha256'] == BINARY
         and canonical(inner['records']) == canonical(runtime_records), 'inner_manifest_pin')
    lock = dict(decoded)['runtime/requirements.txt']
    normalize = lambda name: re.sub(r'[-_.]+', '-', name).lower()
    versions = {normalize(name): version for name, version in re.findall(
        r'^([A-Za-z0-9_.-]+)==([^\s;\\]+)', lock.decode(), re.M)}
    need(sha(lock) == LOCK and type(inner['requirements']) is dict
         and inner['requirements'] == versions and len(versions) == 51, 'requirements_pin')
    return decoded


def identity(info):
    return (info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def directory(path, uid, mode):
    need(path.resolve(strict=True) == path, 'directory_path')
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == info.st_gid == uid
         and stat.S_IMODE(info.st_mode) == mode, 'directory_metadata')
    return info.st_dev, info.st_ino, info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)


def read_public(path, maximum, *, uid=0, modes=(0o600, 0o644), minimum=0):
    need(path.resolve(strict=True) == path, 'public_path')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == uid
             and before.st_nlink == 1 and stat.S_IMODE(before.st_mode) in modes
             and minimum <= before.st_size <= maximum, 'public_metadata')
        raw = stream.read(maximum+1); after = os.fstat(stream.fileno())
    need(len(raw) == before.st_size and identity(before) == identity(after) == identity(path.lstat()), 'public_changed')
    return raw


def old_input_metadata():
    directories = (directory(OLD, 10001, 0o700), directory(INPUT, 10001, 0o555))
    need({p.name for p in INPUT.iterdir()} == set(INPUT_SIZES), 'reused_input_inventory')
    records = {}
    for name, size in INPUT_SIZES.items():
        path = INPUT/name; need(path.resolve(strict=True) == path, 'reused_input_path')
        info = path.lstat()
        need(stat.S_ISREG(info.st_mode) and info.st_uid == info.st_gid == 10001
             and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o444
             and info.st_size == size, 'reused_input_metadata')
        records[name] = identity(info)
    return directories, records


def guard():
    need(os.getpid() > 1 and os.getuid() == os.geteuid() == os.getgid() == 0, 'separate_root_process')
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3] == (3, 12, 14)
         and sys.platform == 'linux', 'interpreter_profile')
    need(PACKAGE_SHA256 != '0'*64 and all(pin != '0'*64 for pin in CODE_SHA256.values()), 'pending_public_pins')
    names = frozenset(os.environ)
    need(set(TARGET) <= names and all(os.environ[name] == value for name, value in TARGET.items()), 'exact_target')
    app = Path('/app'); need(Path.cwd() == app and app.resolve(strict=True) == app, 'app_path')
    source = read_public(app/'vonneumann/server/runtime_identity.py', 8192, modes=(0o444, 0o644))
    need(sha(source) == IDENTITY_MODULE, 'identity_module_pin')
    namespace = {'__name__': 'verified_public_identity'}
    exec(compile(source, 'verified_public_identity', 'exec'), namespace)
    need(namespace['source_identity'](app) == {'format': 'dashboard-runtime-public-source-v1',
        'files': 142, 'bytes': 2113754, 'sha256': APP_SOURCE}, 'closed_app_source_pin')
    need(sha(read_public(app/'requirements.txt', MAX_MEMBER_BYTES, modes=(0o444, 0o644))) == LOCK, 'lock_pin')
    binary = Path(sys.executable).resolve(strict=True)
    need(sha(read_public(binary, 16*1024*1024, modes=(0o555, 0o755))) == BINARY, 'python_pin')


def prepare():
    guard(); before = old_input_metadata()
    try: NEW.lstat()
    except FileNotFoundError: pass
    else: raise Refused('existing_candidate_refused')
    previous = os.umask(0o077)
    try:
        NEW.mkdir(mode=0o700); INCOMING.mkdir(mode=0o700)
        directory(NEW, 0, 0o700); directory(INCOMING, 0, 0o700)
    finally: os.umask(previous)
    need(old_input_metadata() == before, 'reused_input_changed')
    return {'action': 'prepared', 'new_directories': 2, 'private_payload_bytes_read': 0,
            'app_changed': False, 'child_started': False, 'automatic_retry': False}


def write_new_members(members):
    """Called only after full package proof; every destination is new."""
    for leaf in ('code', 'runtime'): (NEW/leaf).mkdir(mode=0o700)
    for relative, body in members:
        target = NEW/relative
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())


def seal_new_tree(members, before):
    paths = [NEW/name for name, _ in members]+[PACKAGE]
    expected = {str(NEW/name): body for name, body in members}
    opened = []
    try:
        for path in paths:
            maximum = MAX_PACKAGE_BYTES if path == PACKAGE else MAX_MEMBER_BYTES
            need(path.resolve(strict=True) == path, 'public_path')
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                stamp = identity(os.fstat(fd)); info = os.fstat(fd)
                need(stat.S_ISREG(info.st_mode) and info.st_uid == info.st_gid == 0
                     and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) in (0o600, 0o644)
                     and 0 <= info.st_size <= maximum, 'public_metadata')
                with os.fdopen(fd, 'rb', closefd=False) as stream: body = stream.read(maximum+1)
                need(len(body) == info.st_size and stamp == identity(os.fstat(fd))
                     == identity(path.lstat()), 'public_changed')
                if path == PACKAGE: need(sha(body) == PACKAGE_SHA256, 'package_changed')
                else: need(body == expected[str(path)], 'member_changed')
                opened.append((fd, stamp, path))
            except BaseException:
                os.close(fd); raise
        expected_files = {name for name, _ in members} | {'incoming/candidate-public-package.json'}
        expected_directories = {NEW, INCOMING}
        for name in expected_files:
            parent = (NEW/name).parent
            while parent != NEW:
                expected_directories.add(parent); parent = parent.parent
        seen_files, seen_directories, entries = set(), {NEW}, 0
        for path in NEW.rglob('*'):
            entries += 1; need(entries <= 512 and path.resolve(strict=True) == path, 'new_tree_bound')
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode): seen_directories.add(path)
            else:
                need(stat.S_ISREG(info.st_mode), 'new_tree_type')
                seen_files.add(path.relative_to(NEW).as_posix())
        need(seen_files == expected_files and seen_directories == expected_directories, 'new_tree_inventory')
        directories = sorted(expected_directories, key=lambda p: len(p.parts), reverse=True)
        for path in directories: directory(path, 0, 0o700)
        need(all(identity(os.fstat(fd)) == stamp == identity(path.lstat()) for fd, stamp, path in opened)
             and old_input_metadata() == before, 'pre_seal_changed')
        for fd, _, _ in opened: os.fchown(fd, 10001, 10001); os.fchmod(fd, 0o444)
        for path in directories:
            if path != NEW:
                os.chown(path, 10001, 10001, follow_symlinks=False); os.chmod(path, 0o555, follow_symlinks=False)
        os.chown(NEW, 10001, 10001, follow_symlinks=False); os.chmod(NEW, 0o700, follow_symlinks=False)
        for fd, stamp, path in opened:
            info = os.fstat(fd)
            need(info.st_dev == stamp[0] and info.st_ino == stamp[1]
                 and info.st_size == stamp[6] and info.st_uid == info.st_gid == 10001
                 and stat.S_IMODE(info.st_mode) == 0o444 and info.st_nlink == 1, 'sealed_file_metadata')
            need(identity(info) == identity(path.lstat()), 'sealed_path_changed')
        for path in directories: directory(path, 10001, 0o700 if path == NEW else 0o555)
        need(old_input_metadata() == before, 'reused_input_changed')
    finally:
        for fd, _, _ in opened: os.close(fd)


def seal():
    guard(); before = old_input_metadata()
    directory(NEW, 0, 0o700); directory(INCOMING, 0, 0o700)
    need({p.name for p in NEW.iterdir()} == {'incoming'}
         and {p.name for p in INCOMING.iterdir()} == {PACKAGE.name}, 'pre_extract_inventory')
    raw = read_public(PACKAGE, MAX_PACKAGE_BYTES, minimum=1)
    members = parse_package(raw, expected_sha256=PACKAGE_SHA256)
    need(old_input_metadata() == before, 'reused_input_changed')
    write_new_members(members)
    seal_new_tree(members, before)
    return {'action': 'sealed', 'runtime_files': RUNTIME_FILES, 'code_files': 3,
            'public_members': MEMBERS, 'reused_input_files': 5, 'private_payload_bytes_read': 0,
            'app_changed': False, 'child_started': False, 'automatic_retry': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'seal')); args = parser.parse_args()
    try: result = prepare() if args.action == 'prepare' else seal()
    except BaseException as error:
        result = {'ok': False, 'fixed_reason': str(error) if type(error) is Refused else 'staging_failed',
                  'app_changed': False, 'child_started': False, 'automatic_retry': False}
        print(json.dumps(result, sort_keys=True)); raise SystemExit(1)
    print(json.dumps(result, sort_keys=True))
