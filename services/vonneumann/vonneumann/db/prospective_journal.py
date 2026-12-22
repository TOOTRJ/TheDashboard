"""Exact Dashboard TLS transport for the owner-scoped continuous paper journal.

Private login/CA are constructor inputs. No environment, DSN, pooler, proxy,
shared profile, transaction retry or wallet operation is used here.
"""
from __future__ import annotations
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import ssl
import tempfile
from uuid import UUID
import psycopg

from ..core.prospective_runtime import JournalEntry, JournalRejected, JournalClosing, JournalExcluded
from ..core.prospective_terminal import rescue_id
from ..core.prospective_capacity import NORMAL_LIMIT_BYTES, TERMINAL_RESERVE_BYTES, RUN_LIMIT_BYTES

HOST = 'db.fxpxsciltakyypunglzr.supabase.co'
MAX_REPLY = 32 * 1024 * 1024
# Exact maintained forward18 body; validated independently of a server-supplied
# version. Update only with a reviewed forward source and native contract tests.
RPC_BODY_SHA256 = '68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a'
PROTOCOL = 18
MAX_TERMINAL_BUNDLE = 1_400_000


class JournalUnavailable(RuntimeError):
    pass


def _uuid(value):
    if type(value) is not str or str(UUID(value)) != value:
        raise ValueError('invalid_paper_identity')
    return value


def _raw(value):
    if type(value) is not str:
        raise JournalUnavailable('invalid_paper_readback')
    # PostgreSQL base64 output wraps lines; remove only ASCII newlines.
    return base64.b64decode(value.replace('\n', ''), validate=True)


class ProspectiveSQLJournal:
    def __init__(self, login, password, ca_pem, owner_id, run_id):
        try:
            if type(login) is not str or re.fullmatch(r'vn_paper_[a-f0-9]{32}', login) is None:
                raise ValueError()
            if type(password) is not str or not 32 <= len(password) <= 256 or not password.isascii() or any(ord(c)<33 or ord(c)>126 for c in password):
                raise ValueError()
            if type(ca_pem) is not bytes or not 1 <= len(ca_pem) <= 65536 or b'PRIVATE KEY' in ca_pem:
                raise ValueError()
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.load_verify_locations(cadata=ca_pem.decode('ascii'))
            if context.cert_store_stats()['x509_ca'] < 1:
                raise ValueError()
            self.owner_id, self.run_id = _uuid(owner_id), _uuid(run_id)
        except Exception:
            raise JournalUnavailable('invalid_paper_configuration') from None
        self._login, self._password, self._ca = login, password, ca_pem
        self._lock, self._closed = asyncio.Lock(), False
        self._cleanup_failed = False
        self._tasks = set()

    async def _rpc_owned(self, operation, body):
        # Cleanup belongs to the admitted transaction. Queued reconciliation
        # cannot connect until that cleanup has confirmed or poisoned this client.
        async with self._lock:
            return await self._operate(operation, body)

    async def _connect(self, folder):
        """Shared native transport only. The caller owns timeout, transaction and cleanup."""
        if self._closed or self._cleanup_failed or any(k.startswith('PG') for k in os.environ):
            raise JournalUnavailable('paper_transport_closed')
        cert = Path(folder)/'root.crt'
        with cert.open('xb') as stream:
            cert.chmod(0o600)
            stream.write(self._ca)
        return await psycopg.AsyncConnection.connect(host=HOST,port=5432,
            dbname='postgres',user=self._login,password=self._password,
            sslmode='verify-full',sslrootcert=str(cert),sslcert=os.devnull,sslkey=os.devnull,sslcertmode='disable',
            ssl_min_protocol_version='TLSv1.2',sslnegotiation='postgres',sslsni='1',
            require_auth='scram-sha-256',channel_binding='require',gssencmode='disable',
            sslcrl=str(Path(folder)/'absent.crl'),sslcrldir='',passfile=str(Path(folder)/'absent.pass'),
            connect_timeout=5,application_name='dashboard-paper-v6',
            options='-c search_path=pg_catalog -c statement_timeout=5000 -c lock_timeout=3000 -c idle_in_transaction_session_timeout=7000 -c transaction_timeout=8000 -c synchronous_commit=on')

    async def _operate(self, operation, body):
        connection = None
        try:
            if self._closed or self._cleanup_failed or any(k.startswith('PG') for k in os.environ):
                raise JournalUnavailable('paper_transport_closed')
            with tempfile.TemporaryDirectory(prefix='dashboard-paper-sql-') as folder:
                async with asyncio.timeout(8):
                    connection = await self._connect(folder)
                    if not connection.pgconn.ssl_in_use or connection.info.server_version//10000 != 17:
                        raise JournalUnavailable('paper_connection_unverified')
                    # Byte cap is applied in SQL before bytes cross the wire.
                    cursor = await connection.execute('WITH x AS MATERIALIZED (SELECT vn_paper_v6.rpc(%s::text,%s::jsonb)::text AS v) SELECT octet_length(v), CASE WHEN octet_length(v)<=%s THEN convert_to(v,\'UTF8\') END FROM x',
                        (operation,json.dumps({'owner_id':self.owner_id,'run_id':self.run_id,'protocol':PROTOCOL,**body},separators=(',',':')),MAX_REPLY),prepare=False)
                    row = await cursor.fetchone()
                    if not row or type(row[0]) is not int or not 0 < row[0] <= MAX_REPLY or type(row[1]) is not bytes or len(row[1]) != row[0]:
                        raise JournalUnavailable('paper_readback_bound')
                    value = json.loads(row[1])
                    await connection.commit()
                    return value
        except (Exception, asyncio.CancelledError):
            raise JournalUnavailable('paper_operation_failed_or_uncertain') from None
        finally:
            if connection is not None:
                try:
                    async with asyncio.timeout(1):
                        await connection.close()
                except (Exception, asyncio.CancelledError):
                    self._cleanup_failed = True
                    raise JournalUnavailable('paper_cleanup_unconfirmed') from None

    async def _rpc(self, operation, body):
        # Retain ownership through caller cancellation. Reconciliation may begin
        # only after this admitted operation completes or its own deadline expires.
        task = asyncio.create_task(self._rpc_owned(operation,body))
        self._tasks.add(task)
        def done(t):
            self._tasks.discard(t)
            if not t.cancelled():
                t.exception()
        task.add_done_callback(done)
        value = await asyncio.shield(task)
        if type(value) is dict and value.get('closed') is True:
            self._descriptor(value, closing=True)
            raise JournalClosing('native_closing_committed')
        return value

    def _descriptor(self, value, *, closing=False):
        """Authenticate the durable version/fence, never generic absence."""
        try:
            if (type(value) is not dict or type(value.get('protocol')) is not int
                or value['protocol'] != PROTOCOL or value.get('rpc_body_sha256') != RPC_BODY_SHA256
                or (value.get('owner_id'),value.get('run_id')) != (self.owner_id,self.run_id)
                or value.get('phase') not in ('open','closing','prepared','applied')
                or type(value.get('bytes')) is not int or type(value.get('accounted_bytes')) is not int
                or value['bytes'] != value['accounted_bytes']
                or not 0 <= value['bytes'] <= RUN_LIMIT_BYTES
                or type(value.get('normal_limit')) is not int or value['normal_limit'] != NORMAL_LIMIT_BYTES
                or type(value.get('reserve_bytes')) is not int or value['reserve_bytes'] != TERMINAL_RESERVE_BYTES
                or type(value.get('rescue_ready')) is not bool
                or type(value.get('expires_at_us')) is not int or not 0 < value['expires_at_us'] <= 2**63-1
                or type(value.get('db_now_us')) is not int or not 0 <= value['db_now_us'] <= 2**63-1):
                raise ValueError()
            if value['phase'] == 'open':
                if closing or any(value.get(key) is not None for key in
                    ('request_id','reason','closing_reason','frozen_sequence','frozen_sha256','bundle_wire','bundle_sha256')):
                    raise ValueError()
            else:
                _uuid(value['request_id'])
                sequence = value['frozen_sequence']
                if (type(sequence) is not int or not 0 <= sequence <= 2**63-1
                    or value.get('closing_reason',value.get('reason')) not in ('owner_stop','capacity','credential_deadline','history_gap','recovery','risk_halt')
                    or (sequence == 0 and value.get('frozen_sha256') is not None)
                    or (sequence > 0 and (type(value.get('frozen_sha256')) is not str
                        or re.fullmatch('[a-f0-9]{64}',value['frozen_sha256']) is None))):
                    raise ValueError()
            return value
        except Exception:
            raise JournalUnavailable('paper_capacity_proof_refused') from None

    def _closing(self, value):
        if value is None:
            return None
        value = self._descriptor(value,closing=True)
        try:
            if value['phase'] == 'closing':
                if value.get('bundle_wire') is not None or value.get('bundle_sha256') is not None:
                    raise ValueError()
                return {**value,'bundle_wire':None,'bundle_sha256':None}
            raw = _raw(value['bundle_wire'])
            if not 1 <= len(raw) <= MAX_TERMINAL_BUNDLE or hashlib.sha256(raw).hexdigest() != value['bundle_sha256']:
                raise ValueError()
            return {**value,'bundle_wire':raw}
        except Exception:
            raise JournalUnavailable('paper_terminal_original_refused') from None

    def _rescue_pair(self, wire, sha256):
        if wire is None and sha256 is None:
            return {}
        if (type(wire) is not bytes or not 1 <= len(wire) <= 524288
            or type(sha256) is not str or hashlib.sha256(wire).hexdigest() != sha256):
            raise JournalUnavailable('paper_rescue_original_refused')
        return {'rescue_wire':base64.b64encode(wire).decode('ascii'),'rescue_sha256':sha256}

    def _paired_entry(self, value, rescue_sha256):
        if value is not None and type(value) is not dict:
            raise JournalUnavailable('invalid_paper_readback')
        if value is not None and not (value.get('refused') is True and value.get('reason') == 'closing_committed'):
            if value.get('rescue_sha256') != rescue_sha256:
                raise JournalUnavailable('paper_rescue_receipt_mismatch')
        return None if value is None else self._entry(value)

    async def append(self, entry, *, expected_sequence, expected_sha256,
            rescue_wire=None, rescue_sha256=None):
        if type(entry) is not JournalEntry:
            raise JournalUnavailable('invalid_paper_entry')
        value = await self._rpc('append',{'command_id':entry.to_dict()['command_id'],
            'expected_sequence':expected_sequence,'expected_sha256':expected_sha256,
            'wire':base64.b64encode(entry.wire).decode('ascii'),**self._rescue_pair(rescue_wire,rescue_sha256)})
        return self._paired_entry(value,rescue_sha256)

    def _entry(self, value):
        raw = _raw(value['wire'])
        entry = JournalEntry(raw)
        row = entry.to_dict()
        if (row['owner_id'],row['run_id']) != (self.owner_id,self.run_id):
            raise JournalUnavailable('paper_original_scope_mismatch')
        if value.get('refused') is True:
            if value.get('reason') == 'closing_committed':
                proof = self._descriptor(value,closing=True)
                if UUID(row['command_id']).version != 4:
                    raise JournalUnavailable('paper_exclusion_identity_refused')
                raise JournalExcluded(raw,proof['request_id'],proof['frozen_sequence'],proof['frozen_sha256'])
            if value.get('reason') != 'stop_committed':
                raise JournalUnavailable('paper_rejection_refused')
            _uuid(value['stop_request_id'])
            raise JournalRejected(raw, 'stop_committed')
        return entry

    async def get(self, command_id):
        value = await self._rpc('get',{'command_id':_uuid(command_id)})
        return None if value is None else self._entry(value)

    async def resolve(self, entry, *, rescue_wire=None, rescue_sha256=None):
        if type(entry) is not JournalEntry:
            raise JournalUnavailable('invalid_paper_entry')
        row = entry.to_dict()
        if (row['owner_id'],row['run_id']) != (self.owner_id,self.run_id):
            raise JournalUnavailable('paper_original_scope_mismatch')
        value = await self._rpc('resolve',{'command_id':row['command_id'],
            'expected_sequence':int(row['sequence'])-1,'expected_sha256':row['previous_sha256'],
            'wire':base64.b64encode(entry.wire).decode('ascii'),**self._rescue_pair(rescue_wire,rescue_sha256)})
        return self._paired_entry(value,rescue_sha256)

    async def scan(self, after_sequence=0, limit=25):
        return await self.scan_cooperative(after_sequence=after_sequence, limit=limit)

    async def scan_cooperative(self, after_sequence=0, limit=25, *, check=None, charge=None):
        """Parse one returned page cooperatively after its owned SQL cleanup.

        When supplied, ``charge`` owns this page's accounting, including a
        cancellation or expired time budget before parsing finishes. Charge
        the complete page before the first scheduling point, then use ``check``
        for the same cumulative budget inside the parser. A malformed returned
        page is conservatively charged the transport's maximum reply size;
        its decoded wire length cannot be proved. Neither callback dispatches
        another RPC.
        """
        values = await self._rpc('scan',{'after_sequence':after_sequence,'limit':min(limit,25)})
        # Pin the immutable returned base64 strings before the first parser
        # scheduling point. Decode one at a time so a complete extra page of
        # raw copies does not coexist with the growing result page. The size
        # pass uses bounded C base64 decoding and discards each temporary raw
        # buffer. A combined charge records bytes even when it raises for an
        # already-expired clock; charging a page first would lose those bytes.
        try:
            originals = tuple(row['wire'] for row in values)
            wire_bytes = sum(len(_raw(original)) for original in originals) if charge is not None else 0
        except Exception:
            if charge is not None:
                charge(pages=1, bytes=MAX_REPLY)
            raise
        if charge is not None:
            charge(pages=1, bytes=wire_bytes)
        if check is not None:
            check()
        result = []
        for original in originals:
            result.append(await JournalEntry.from_wire_async(_raw(original), check=check))
        return result

    async def put_artifact(self, kind, sha256, wire):
        value = await self._rpc('put_artifact',{'kind':kind,'sha256':sha256,'wire':base64.b64encode(wire).decode('ascii')})
        return _raw(value['wire'])

    async def get_artifact(self, kind, sha256):
        value = await self._rpc('get_artifact',{'kind':kind,'sha256':sha256})
        return None if value is None else _raw(value['wire'])

    async def artifact_inventory(self, after_sequence=0, limit=25):
        # SQL caps the complete page at8MiB of raw recipes, at most25rows.
        values = await self._rpc('artifact_inventory',{'after_sequence':after_sequence,'limit':min(limit,25)})
        return [{**row,'wire':_raw(row['wire'])} for row in values]

    async def admit_source(self, packet_id, wire):
        value = await self._rpc('admit_source',{'packet_id':_uuid(packet_id),'wire':base64.b64encode(wire).decode('ascii')})
        return self._source(value)

    def _source(self, value):
        if value is None:
            return None
        value = {**value,'wire':_raw(value['wire'])}
        if hashlib.sha256(value['wire']).hexdigest() != value['sha256']:
            raise JournalUnavailable('paper_original_digest_mismatch')
        return value

    async def seal_sources(self, seal_id, start_second, end_second, records_sha256, through_ingest_sequence):
        wire = json.dumps({'kind':'seal','start_second':start_second,'end_second':end_second,
            'records_sha256':records_sha256,'through_ingest_sequence':through_ingest_sequence},sort_keys=True,separators=(',',':')).encode()
        value = await self._rpc('seal_sources',{'packet_id':_uuid(seal_id),'wire':base64.b64encode(wire).decode('ascii')})
        return self._source(value)

    async def get_source(self, packet_id):
        return self._source(await self._rpc('get_source',{'packet_id':_uuid(packet_id)}))

    async def source_inventory(self, after_sequence=0, limit=25):
        values = await self._rpc('source_inventory',{'after_sequence':after_sequence,'limit':min(limit,25)})
        return [self._source(row) for row in values]

    async def control(self, request_id, action):
        return await self._rpc('control',{'request_id':_uuid(request_id),'action':action})

    async def latest_control(self):
        return await self._rpc('latest_control',{})

    async def head(self):
        value = self._descriptor(await self._rpc('head',{}))
        if (type(value.get('sequence')) is not int or not 0 <= value['sequence'] <= 2**63-1
            or (value['sequence'] == 0 and value.get('sha256') is not None)
            or (value['sequence'] > 0 and (type(value.get('sha256')) is not str
                or re.fullmatch('[a-f0-9]{64}',value['sha256']) is None))):
            raise JournalUnavailable('paper_head_refused')
        return value

    async def get_closing(self):
        return self._closing(await self._rpc('get_closing',{}))

    async def get_rescue(self):
        value = await self._rpc('get_rescue',{})
        if value is None:
            return None
        self._descriptor(value)
        try:
            raw = _raw(value['wire']); original = JournalEntry(raw); row = original.to_dict()
            sequence, head = value['head_sequence'], value['head_sha256']
            if (type(sequence) is not int or not 1 <= sequence <= 2**63-1
                or type(head) is not str or re.fullmatch('[a-f0-9]{64}',head) is None
                or value.get('rescue_ready') is not True or type(value.get('rescue_for_sequence')) is not int
                or value['rescue_for_sequence'] != sequence
                or value.get('rescue_for_sha256') != head or original.sha256 != value.get('sha256')
                or original.sha256 != value.get('rescue_sha256')
                or (row['owner_id'],row['run_id']) != (self.owner_id,self.run_id)
                or row['sequence'] != str(sequence+1) or row['previous_sha256'] != head
                or row['command_id'] != rescue_id(self.owner_id,self.run_id,head)
                or row['witness'].get('kind') != 'control' or row['witness'].get('action') != 'stop'):
                raise ValueError()
            return {**value,'wire':raw}
        except Exception:
            raise JournalUnavailable('paper_rescue_original_refused') from None

    async def begin_close(self, request_id, reason):
        if reason not in ('owner_stop','capacity','credential_deadline','history_gap','recovery','risk_halt'):
            raise JournalUnavailable('paper_closing_reason_refused')
        return self._closing(await self._rpc('begin_close',{'request_id':_uuid(request_id),'reason':reason}))

    async def prepare_terminal(self, request_id, bundle_wire, sha256):
        if (type(bundle_wire) is not bytes or not 1 <= len(bundle_wire) <= MAX_TERMINAL_BUNDLE
            or type(sha256) is not str or hashlib.sha256(bundle_wire).hexdigest() != sha256):
            raise JournalUnavailable('paper_terminal_original_refused')
        return self._closing(await self._rpc('prepare_terminal',{'request_id':_uuid(request_id),
            'wire':base64.b64encode(bundle_wire).decode('ascii'),'sha256':sha256}))

    async def apply_terminal(self, request_id, sha256):
        if type(sha256) is not str or re.fullmatch('[a-f0-9]{64}',sha256) is None:
            raise JournalUnavailable('paper_terminal_original_refused')
        return self._closing(await self._rpc('apply_terminal',{'request_id':_uuid(request_id),'sha256':sha256}))

    async def close(self):
        self._closed = True
        if self._tasks:
            await asyncio.gather(*(asyncio.shield(t) for t in tuple(self._tasks)),return_exceptions=True)
