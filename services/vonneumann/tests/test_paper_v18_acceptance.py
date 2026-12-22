"""Synthetic protocol 18 transport checks. Never use an existing DB or service."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from tests.security_support import OfflineTestMixin, USER_A, A1, deny_network

with deny_network():
    from tests.test_command_sql import certificate
    from tools import paper_v18_acceptance as check


NOW = 1800000000000000
ROW = (True,) * 6 + ('TLSv1.3', 'TLS_AES_256_GCM_SHA384', 6, NOW)


class Session:
    def __init__(self):
        self.pgconn = SimpleNamespace(ssl_in_use=True)
        self.info = SimpleNamespace(server_version=170006)
        self.closed = False
        self.events = []
        self.rows = [ROW, None]
        self.fail = None

    async def set_autocommit(self, value):
        self.events.append(('autocommit', value))

    async def execute(self, query, parameters=None, *, prepare):
        self.events.append((query, parameters, prepare))
        if self.fail == query:
            raise RuntimeError('private error')
        return self

    async def fetchone(self):
        return self.rows.pop(0)

    async def close(self):
        self.events.append(('close',))
        self.closed = self.fail != 'close'


class TransportMetadataTests(OfflineTestMixin, unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.ca = certificate()

    def setUp(self):
        super().setUp()
        self.offline_stack.enter_context(patch.dict(os.environ, {'PYTHON_DOTENV_DISABLED':'1'}, clear=True))
        self.login = 'vn_paper_' + 'b' * 32
        self.handoff = dict(login=self.login, password='synthetic-no-access-' + 'z' * 32, role_oid=9876,
                            owner_id=USER_A, run_id=A1, expires_at_us=NOW+86400000000, ca_pem=self.ca)
        self.args = dict(mode='metadata-only', expected_owner=USER_A, expected_run=A1, expected_role_oid=9876,
                         expected_expiry_us=self.handoff['expires_at_us'], ca_sha256=hashlib.sha256(self.ca).hexdigest(),
                         handoff=self.handoff)
        self.sessions = [Session() for _ in range(3)]
        self.certs = []
        self.connect = AsyncMock(side_effect=self.connection)
        self.offline_stack.enter_context(patch('psycopg.AsyncConnection.connect', self.connect))
        self.offline_stack.enter_context(patch.object(check.ProspectiveSQLJournal, '_rpc',
                                                       side_effect=AssertionError('native call')))

    async def connection(self, **kwargs):
        index = len(self.certs)
        if index:
            self.assertTrue(self.sessions[index-1].closed)
            self.assertFalse(self.certs[-1].parent.exists())
        path = Path(kwargs['sslrootcert'])
        self.assertEqual(path.read_bytes(), self.ca)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.certs.append(path)
        return self.sessions[index]

    async def sample(self, **changes):
        receipt = await check.sample_transport(**{**self.args, **changes})
        self.assertEqual((receipt['native_rpc_calls'], receipt['provider_calls'], receipt['economic_entries_written']), (0,0,0))
        for key in ('run_allocated','service_constructed','start_authorized'):
            self.assertIs(receipt[key], False)
        encoded = json.dumps(receipt)
        self.assertLess(len(encoded), 2048)
        for text in (self.login, self.handoff['password'], USER_A, A1, 'private error', 'BEGIN CERTIFICATE'):
            self.assertNotIn(text, encoded)
        self.assertTrue(all(not p.parent.exists() for p in self.certs))
        return receipt

    async def test_success_three_sequential_exact_read_only_sessions(self):
        receipt = await self.sample()
        self.assertTrue(receipt['ok'])
        self.assertEqual(len(receipt['samples']), 3)
        self.assertEqual(self.connect.await_count, 3)
        for session, call in zip(self.sessions, self.connect.await_args_list, strict=True):
            self.assertEqual(session.events, [('autocommit',True), ('BEGIN READ ONLY',None,False),
                (check.METADATA,(self.login,self.login,9876),False), ('ROLLBACK',None,False), ('close',)])
            self.assertTrue(session.closed)
            for key, value in dict(host='db.fxpxsciltakyypunglzr.supabase.co', port=5432, dbname='postgres',
                                   require_auth='scram-sha-256', channel_binding='require', sslmode='verify-full',
                                   sslcertmode='disable', gssencmode='disable', connect_timeout=5).items():
                self.assertEqual(call.kwargs[key], value)
        self.assertNotIn('vn_paper_v6', check.METADATA)
        self.assertIn('WHERE pid = pg_backend_pid()', check.METADATA)

    async def test_opt_in_environment_and_handoff_fail_before_connection(self):
        for bad in ({'mode':'head'}, {'expected_run':USER_A}, {'expected_owner':A1}, {'expected_role_oid':True},
                    {'expected_expiry_us':NOW}, {'ca_sha256':'0'*64}, {'handoff':dict(self.handoff, provider='x')},
                    {'handoff':dict(self.handoff, login='postgres')}, {'handoff':dict(self.handoff, role_oid=1)}):
            self.assertFalse((await self.sample(**bad))['ok'])
        for name in ('PGHOST','PGSERVICE','SSLKEYLOGFILE','RAILWAY_TOKEN','JUPITER_API_KEY','SUPABASE_SERVICE_ROLE_KEY'):
            with patch.dict(os.environ, {name:'private error'}):
                self.assertFalse((await self.sample())['ok'])
        self.connect.assert_not_awaited()

    async def test_wrong_or_ambiguous_server_metadata_never_continues(self):
        for index, value in enumerate((False,False,False,False,False,1,'TLSv1.1','private error',0,NOW+86400000000)):
            self.certs.clear()
            self.sessions[0] = Session()
            row = list(ROW)
            row[index] = value
            self.sessions[0].rows = [tuple(row)]
            receipt = await self.sample()
            self.assertFalse(receipt['ok'])
            self.assertEqual(receipt['failure_stage'], 'metadata')
            self.assertEqual(self.sessions[0].events[-2:], [('ROLLBACK',None,False), ('close',)])
            self.assertEqual(len(self.certs), 1)
        self.certs.clear()
        self.sessions[0] = Session()
        self.sessions[0].rows = [ROW,ROW]
        self.assertFalse((await self.sample())['ok'])

    async def test_rollback_or_close_failure_never_opens_the_next_session(self):
        for failure in ('ROLLBACK', 'close'):
            self.certs.clear()
            self.sessions = [Session() for _ in range(3)]
            self.sessions[1].fail = failure
            receipt = await self.sample()
            self.assertFalse(receipt['ok'])
            self.assertEqual((receipt['failure_stage'],len(receipt['samples'])), ('cleanup',1))
            self.assertEqual(self.sessions[1].events[-1], ('close',))
            self.assertEqual(self.sessions[2].events, [])

    async def test_cancellation_during_select_rolls_back_closes_and_propagates(self):
        session = self.sessions[0]
        session.fetchone = AsyncMock(side_effect=asyncio.CancelledError())
        with self.assertRaises(asyncio.CancelledError):
            await check.sample_transport(**self.args)
        self.assertEqual(session.events[-2:], [('ROLLBACK',None,False),('close',)])
        self.assertFalse(self.certs[0].parent.exists())
        self.assertEqual(self.connect.await_count,1)

    async def test_connection_failure_has_safe_diagnostics_and_no_retry(self):
        error = RuntimeError('private error')
        error.sqlstate = '28P01'
        self.connect.side_effect = error
        receipt = await self.sample()
        self.assertFalse(receipt['ok'])
        self.assertEqual((receipt['failure_stage'],receipt['sqlstate']),('connect','28P01'))
        self.assertEqual(self.connect.await_count,1)
