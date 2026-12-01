"""Bounded public-source fingerprint for exact worker deployment readback.

This is a source observation, not remote attestation. It reads neither runtime
configuration nor credentials and is independent of database/provider health.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import platform
import stat
from uuid import uuid4


REQUIRED = ('requirements.txt', 'start-worker.sh', 'tools/native_tls_preflight.py',
            'tools/native_session_canary.py', 'tools/provider_read_canary.py',
            'tools/paper_controller_canary.py')
MAX_FILES, MAX_FILE_BYTES, MAX_TOTAL_BYTES = 512, 2 * 1024 * 1024, 16 * 1024 * 1024


def source_identity(root: Path):
    root = root.resolve(strict=True)
    paths = sorted(set(REQUIRED) | {
        str(path.relative_to(root)) for path in (root / 'vonneumann').rglob('*.py')})
    if not len(REQUIRED) < len(paths) <= MAX_FILES:
        raise RuntimeError('runtime_source_unavailable')
    records, total = [], 0
    for relative in paths:
        path = root / relative
        if path.resolve(strict=True) != path:
            raise RuntimeError('runtime_source_unavailable')
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or not 0 <= info.st_size <= MAX_FILE_BYTES:
                raise RuntimeError('runtime_source_unavailable')
            raw = stream.read(MAX_FILE_BYTES + 1)
            after = os.fstat(stream.fileno())
        if (len(raw) != info.st_size or (info.st_size, info.st_mtime_ns, info.st_ctime_ns)
                != (after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
            raise RuntimeError('runtime_source_unavailable')
        total += len(raw)
        if total > MAX_TOTAL_BYTES:
            raise RuntimeError('runtime_source_unavailable')
        records.append({'path': relative, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
    encoded = json.dumps(records, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return {'format': 'dashboard-runtime-public-source-v1', 'files': len(records),
            'bytes': total, 'sha256': hashlib.sha256(encoded).hexdigest()}


@lru_cache(maxsize=1)
def _cached_identity():
    identity = source_identity(Path(__file__).resolve().parents[2])
    return tuple({**identity, 'uid': os.getuid(), 'python': platform.python_version(),
                  'instance_id': str(uuid4())}.items())


def runtime_identity():
    return dict(_cached_identity())
