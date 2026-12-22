"""Operator-only protocol 18 transport check. No CLI, credential store or worker startup hook.

A separately reviewed launcher owns the isolated process, private in-memory
handoff, independent identity pins and persistence of the bounded receipt.
No native getter is read-only. This module cannot dispatch a paper operation.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import re
import ssl
import tempfile
import time

from tools.native_tls_preflight import inspect_ca
from vonneumann.db.prospective_journal import HOST, PROTOCOL, ProspectiveSQLJournal


METADATA = """SELECT current_user::text = %s, session_user::text = %s,
    session_user::regrole::oid::bigint = %s,
    system_user = 'scram-sha-256:' || session_user::text,
    current_setting('transaction_read_only') = 'on',
    ssl, version, cipher, family(inet_client_addr()),
    ceil(extract(epoch FROM clock_timestamp()) * 1000000)::bigint
    FROM pg_catalog.pg_stat_ssl WHERE pid = pg_backend_pid()"""
SAFE_ENV = frozenset(('PATH', 'HOME', 'LANG', 'LC_ALL', 'TZ', 'PYTHON_DOTENV_DISABLED',
                      'VN_DOTENV_DISABLED', 'PYTHONDONTWRITEBYTECODE'))


def _require(condition):
    if not condition:
        raise ValueError('metadata_check_refused')


def _validated(row, expires_at_us):
    _require(type(row) is tuple and len(row) == 10 and all(v is True for v in row[:6]))
    version, cipher, family, now = row[6:]
    _require(version in ('TLSv1.2', 'TLSv1.3') and type(cipher) is str
             and cipher in {c['name'] for c in ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).get_ciphers()})
    _require(type(family) is int and family in (4, 6))
    _require(type(now) is int and 0 < now < expires_at_us
             and expires_at_us - now <= 7 * 86400 * 1_000_000)
    return {'tls': version, 'cipher': cipher, 'address_family': family,
            'scram_verified': True, 'identity_verified': True, 'read_only': True}


async def _sample(journal, login, role_oid, expiry, stage):
    connection = None
    began = False
    start = time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix='dashboard-paper-transport-') as folder:
        try:
            async with asyncio.timeout(8):
                stage[0] = 'connect'
                connection = await journal._connect(folder)
                stage[0] = 'transport'
                _require(connection.pgconn.ssl_in_use and connection.info.server_version // 10000 == 17)
                # Explicit transaction. Avoid an implicit read-write BEGIN.
                await connection.set_autocommit(True)
                stage[0] = 'begin'
                await connection.execute('BEGIN READ ONLY', prepare=False)
                began = True
                stage[0] = 'metadata'
                cursor = await connection.execute(METADATA, (login, login, role_oid), prepare=False)
                result = _validated(await cursor.fetchone(), expiry)
                _require(await cursor.fetchone() is None)
        finally:
            if connection is not None:
                previous = stage[0]
                stage[0] = 'cleanup'
                try:
                    if began:
                        async with asyncio.timeout(1):
                            await connection.execute('ROLLBACK', prepare=False)
                finally:
                    async with asyncio.timeout(1):
                        await connection.close()
                        _require(connection.closed is True)
                stage[0] = previous
    result['elapsed_ms'] = (time.monotonic_ns() - start) // 1_000_000
    return result


async def sample_transport(*, mode, expected_owner, expected_run, expected_role_oid,
                           expected_expiry_us, ca_sha256, handoff):
    """Exactly three sequential samples on success. Stop at the first failure.

    Role/binding expiry and run absence require independent management checks
    before and after. The expected deadline here is only a time bound.
    """
    stage = ['preflight']
    receipt = {'format': 'paper-v18-transport-metadata-v1', 'ok': False, 'samples': [],
               'native_rpc_calls': 0, 'run_allocated': False, 'economic_entries_written': 0,
               'provider_calls': 0, 'service_constructed': False, 'start_authorized': False}
    try:
        _require(mode == 'metadata-only' and HOST == 'db.fxpxsciltakyypunglzr.supabase.co' and PROTOCOL == 18)
        _require(os.environ.get('PYTHON_DOTENV_DISABLED') == '1' and not (set(os.environ) - SAFE_ENV))
        _require(type(handoff) is dict and set(handoff) == {
            'owner_id', 'run_id', 'role_oid', 'expires_at_us', 'login', 'password', 'ca_pem'})
        _require((handoff['owner_id'], handoff['run_id']) == (expected_owner, expected_run))
        _require(type(expected_role_oid) is type(handoff['role_oid']) is int
                 and 0 < expected_role_oid == handoff['role_oid'] < 2**32)
        _require(type(expected_expiry_us) is type(handoff['expires_at_us']) is int
                 and 0 < expected_expiry_us == handoff['expires_at_us'] <= 2**63 - 1)
        ca = handoff['ca_pem']
        _require(type(ca) is bytes and 0 < len(ca) <= 65536 and hashlib.sha256(ca).hexdigest() == ca_sha256)
        inspect_ca(ca)
        journal = ProspectiveSQLJournal(handoff['login'], handoff['password'], ca, expected_owner, expected_run)
        async with asyncio.timeout(45):
            for _ in range(3):
                sample = await _sample(journal, handoff['login'], expected_role_oid, expected_expiry_us, stage)
                receipt['samples'].append(sample)
        receipt['ok'] = True
    except Exception as error:
        # Never serialize or log a driver message, DSN or raw row.
        receipt['failure_stage'] = stage[0]
        receipt['failure_kind'] = 'timeout' if isinstance(error, TimeoutError) else 'refused'
        code = getattr(error, 'sqlstate', None)
        if type(code) is str and re.fullmatch(r'[0-9A-Z]{5}', code):
            receipt['sqlstate'] = code
    return receipt
