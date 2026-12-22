"""Native closing fences, original preparation, capacity and all-or-nothing Stop.

Only a uniquely owned socket-only PostgreSQL fixture is used. Synthetic journal
entries here exercise SQL admission; composed pure-kernel replay is tested by
the runtime suite rather than treating these deliberately small DTOs as models.
"""
import base64
import asyncio
from datetime import datetime, timedelta, timezone
from dataclasses import replace
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest
from uuid import UUID, uuid4

from tests.postgres import harness

OWNER='10000000-0000-4000-8000-000000000001'
RUN='10000000-0000-4000-8000-000000000002'
LOGIN='vn_paper_'+'a'*32
START='10000000-0000-4000-8000-000000000004'
STOP='10000000-0000-4000-8000-000000000005'
COMMAND='10000000-0000-4000-8000-000000000003'
OTHER='10000000-0000-4000-8000-000000000006'
MIGRATIONS=Path(__file__).resolve().parents[4]/'supabase/migrations'
BASE=MIGRATIONS/'20261117010000_vonneumann_paper_v6.sql'
HARDENING=MIGRATIONS/'20261118010000_vonneumann_paper_v6_search_path.sql'
CLOSING=MIGRATIONS/'20261130010000_vonneumann_paper_v6_closing.sql'
NORMAL_LIMIT=1070596096
ROOT=MIGRATIONS.parents[1]
spec=importlib.util.spec_from_file_location('closing_native_operator',ROOT/'scripts/dashboard-paper-v6.py')
operator=importlib.util.module_from_spec(spec);spec.loader.exec_module(operator)
# The operator deliberately pins the production checkout on macOS. This uniquely
# imported test instance must instead read the actual fixture checkout on Linux
# CI as well as macOS; no production operator defaults are changed.
operator.ROOT=ROOT
operator.MIGRATION=BASE
operator.HARDENING=HARDENING
operator.CLOSING=CLOSING


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()
def encoded(raw):return base64.b64encode(raw).decode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def terminal_id(request_id,slot):
    raw=bytearray(hashlib.sha256(f'dashboard-paper-terminal-v1/{OWNER}/{RUN}/{request_id}/{slot}'.encode()).digest()[:16])
    raw[6]=(raw[6]&15)|128;raw[8]=(raw[8]&63)|128
    return str(UUID(bytes=bytes(raw)))


class ProspectiveClosingSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get(harness.OPT_IN)!='1':raise unittest.SkipTest('Explicit isolated PostgreSQL opt-in required')
        cls.db=harness.IsolatedPostgres();cls.addClassCleanup(cls.db.close);cls.db.start()
        cls.db.sql(BASE.read_text());cls.db.sql(HARDENING.read_text())
        cls.db.sql(f"INSERT INTO auth.users VALUES('{OWNER}'); CREATE ROLE {LOGIN} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS VALID UNTIL '2099-01-01'; GRANT USAGE ON SCHEMA vn_paper_v6 TO {LOGIN}; GRANT EXECUTE ON FUNCTION vn_paper_v6.rpc(text,jsonb) TO {LOGIN}; INSERT INTO vn_paper_v6.bindings VALUES('{LOGIN}','{OWNER}','{RUN}','2099-01-01');")
        cls.original_identity=cls.db.scalar("SELECT oid::text||'/'||proacl::text FROM pg_proc WHERE oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure;")
        cls.db.sql('CREATE SCHEMA supabase_migrations; CREATE TABLE supabase_migrations.schema_migrations(version text PRIMARY KEY,name text,statements text[]);'
            +operator._history_insert(BASE.read_text(),operator.VERSION,operator.NAME)
            +operator._history_insert(HARDENING.read_text(),operator.HARDENING_VERSION,operator.HARDENING_NAME))
        legacy={'owner_id':OWNER,'run_id':RUN,'request_id':START,'action':'start'}
        cls.db.sql("SELECT vn_paper_v6.rpc('control',$v$"+json.dumps(legacy)+"$v$::jsonb);",role=LOGIN)
        legacy={'owner_id':OWNER,'run_id':RUN,'packet_id':OTHER,'wire':encoded(b'legacy packet')}
        cls.db.sql("SELECT vn_paper_v6.rpc('admit_source',$v$"+json.dumps(legacy)+"$v$::jsonb);",role=LOGIN)
        # Installation refuses even an expired but LOGIN-capable old principal.
        cls.db.sql(f"ALTER ROLE {LOGIN} VALID UNTIL '2000-01-01'; UPDATE vn_paper_v6.bindings SET expires_at='2000-01-01';")
        refused=cls.db.sql(CLOSING.read_text(),check=False,timeout=30)
        if refused.returncode==0 or 'paper_closing_old_writers_not_quiescent' not in refused.stderr:
            raise AssertionError('Forward install failed to require closed old principals')
        cls.db.sql(f"ALTER ROLE {LOGIN} VALID UNTIL '2099-01-01'; UPDATE vn_paper_v6.bindings SET expires_at='2099-01-01';")
        old=cls.db.begin_sql('SELECT pg_sleep(3);',role=LOGIN,timeout=6)
        cls.db.wait_until(f"SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE usename='{LOGIN}' AND wait_event='PgSleep');")
        cls.db.sql(f'ALTER ROLE {LOGIN} NOLOGIN;')
        refused=cls.db.sql(CLOSING.read_text(),check=False,timeout=30)
        if refused.returncode==0 or 'paper_closing_old_writers_not_quiescent' not in refused.stderr:
            raise AssertionError('Forward install failed to require absence of old bound sessions')
        old.wait()
        cls.db.sql(operator.closing_install_sql(CLOSING.read_text()),timeout=30)
        cls.backfilled_bytes=int(cls.db.scalar('SELECT bytes FROM vn_paper_v6.runs;'))
        cls.db.sql(f'ALTER ROLE {LOGIN} LOGIN;')

    def setUp(self):
        self.db.sql('TRUNCATE vn_paper_v6.entries,vn_paper_v6.rejections,vn_paper_v6.artifacts,vn_paper_v6.sources,vn_paper_v6.controls,vn_paper_v6.runs RESTART IDENTITY;')

    def query(self,op,body=None,*,protocol=18):
        return "SELECT vn_paper_v6.rpc('"+op+"',$paper$"+json.dumps({'owner_id':OWNER,'run_id':RUN,'protocol':protocol,**(body or {})})+"$paper$::jsonb);"

    def rpc(self,op,body=None,**options):return json.loads(self.db.scalar(self.query(op,body,**options),role=LOGIN))
    def refused(self,op,body=None,**options):
        result=self.db.sql(self.query(op,body,**options),role=LOGIN,check=False)
        self.assertNotEqual(result.returncode,0);return result
    def start(self):return self.rpc('control',{'request_id':START,'action':'start'})
    def entry(self,command=COMMAND,sequence=1,prior=None,kind='bootstrap',padding=0):
        candidate=canonical({'transition':{'after':{'status':'stopped' if kind=='control' else 'paused','positions':[]}},'padding':'x'*padding}).decode()
        return canonical({'format':'dashboard-prospective-paper-journal-v1','owner_id':OWNER,'run_id':RUN,
            'command_id':command,'sequence':str(sequence),'previous_sha256':prior,
            'witness':{'kind':kind,**({'action':'stop'} if kind=='control' else {})},
            'candidate_wire':candidate,'candidate_sha256':sha(candidate.encode())})
    def rescue(self,raw,padding=0):
        original=json.loads(raw);head=sha(raw)
        identifier=bytearray(hashlib.sha256(f'dashboard-paper-rescue-v1/{OWNER}/{RUN}/{head}/stop'.encode()).digest()[:16])
        identifier[6]=(identifier[6]&15)|128;identifier[8]=(identifier[8]&63)|128
        candidate=json.loads(original['candidate_wire'])
        candidate['transition']['after']['status']='stopped';candidate['padding']='x'*padding
        wire=canonical(candidate).decode()
        return canonical({**original,'command_id':str(UUID(bytes=bytes(identifier))),
            'sequence':str(int(original['sequence'])+1),'previous_sha256':head,
            'witness':{'kind':'control','action':'stop'},'candidate_wire':wire,'candidate_sha256':sha(wire.encode())})
    def append_body(self,raw,expected=0,prior=None,rescue=None):
        rescue=self.rescue(raw) if rescue is None else rescue
        return {'command_id':json.loads(raw)['command_id'],'wire':encoded(raw),
            'expected_sequence':expected,'expected_sha256':prior,
            'rescue_wire':encoded(rescue),'rescue_sha256':sha(rescue)}
    def append(self,raw,expected=0,prior=None,rescue=None):
        return self.rpc('append',self.append_body(raw,expected,prior,rescue))
    def cached(self):return base64.b64decode(self.rpc('get_rescue')['wire'])
    def close(self,request=STOP,reason='owner_stop'):return self.rpc('begin_close',{'request_id':request,'reason':reason})
    def bundle(self,closing,entries):
        return canonical({'format':'dashboard-paper-terminal-bundle-v1','owner_id':OWNER,'run_id':RUN,
            'closing_request_id':closing['request_id'],'frozen_sequence':closing['frozen_sequence'],
            'frozen_sha256':closing['frozen_sha256'],'entries':[encoded(raw) for raw in entries]})
    def prepare(self,closing,entries):
        raw=self.bundle(closing,entries)
        return self.rpc('prepare_terminal',{'request_id':closing['request_id'],'wire':encoded(raw),'sha256':sha(raw)})
    def apply(self,closing):return self.rpc('apply_terminal',{'request_id':closing['request_id'],'sha256':closing['bundle_sha256']})

    def test_install_preserves_rpc_oid_acl_search_path_and_read_privileges(self):
        self.assertEqual(self.db.scalar("SELECT oid::text||'/'||proacl::text FROM pg_proc WHERE oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure;"),self.original_identity)
        self.assertEqual(self.db.scalar("SELECT proconfig=ARRAY['search_path=pg_catalog, pg_temp'] FROM pg_proc WHERE oid='vn_paper_v6.rpc(text,jsonb)'::regprocedure;"),'t')
        head=self.rpc('head');self.assertEqual((head['protocol'],head['bytes'],head['normal_limit'],head['reserve_bytes']),(18,512,NORMAL_LIMIT,3145728))
        self.assertEqual(head['rpc_body_sha256'],sha(CLOSING.read_text().split('AS $f$',1)[1].split('$f$;',1)[0].encode()))
        self.assertIsNone(self.rpc('get_closing'))
        self.assertNotEqual(self.db.sql('SELECT * FROM vn_paper_v6.runs;',role=LOGIN,check=False).returncode,0)
        self.assertEqual(self.backfilled_bytes,512+512+512+len(b'legacy packet'))
        self.assertEqual(self.db.scalar("SELECT encode(sha256(convert_to(statements[1],'UTF8')),'hex') FROM supabase_migrations.schema_migrations WHERE version='20261130010000';"),sha(CLOSING.read_bytes()))
        verified=operator.verify_schema(self.management_reader(),{'sha256':operator.BASE_SHA256})
        self.assertEqual(verified['closing']['protocol'],18)

    def management_reader(self):
        class Client:
            def verify(_):pass
            def postgrest(_):return {'db_schema':'public,graphql_public'}
            def query(_,sql,parameters=(),*,read_only=True):
                self.assertTrue(read_only)
                for index in range(len(parameters),0,-1):
                    value=parameters[index-1]
                    self.assertIsInstance(value,str)
                    sql=sql.replace('$'+str(index),"'"+value.replace("'","''")+"'")
                return json.loads(self.db.scalar("BEGIN READ ONLY; SELECT coalesce(json_agg(q),'[]'::json) FROM ("+sql+") q; ROLLBACK;"))
        return Client()

    def test_finite_readback_does_not_allocate_and_native_head_uses_fresh_clock(self):
        # Match the seven-day preparation format, using this isolated database's
        # clock. No live credentials or production client are involved.
        now = int(self.db.scalar("SELECT floor(extract(epoch FROM clock_timestamp())*1000000)::bigint;"))
        prepared = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=now)
        expiry = (prepared + timedelta(days=7)).isoformat()
        record = dict(owner_id=OWNER, run_id=RUN, db_login=LOGIN, state='issued_verified',
                      role_oid=int(self.db.scalar(f"SELECT oid FROM pg_roles WHERE rolname='{LOGIN}';")),
                      prepared_at=prepared.isoformat(), valid_until=expiry)
        self.db.sql(f"ALTER ROLE {LOGIN} CONNECTION LIMIT 2 VALID UNTIL '{expiry}'; "
                    f"UPDATE vn_paper_v6.bindings SET expires_at='{expiry}' WHERE login='{LOGIN}';")
        self.addCleanup(self.db.sql, f"ALTER ROLE {LOGIN} CONNECTION LIMIT -1 VALID UNTIL '2099-01-01'; "
                        f"UPDATE vn_paper_v6.bindings SET expires_at='2099-01-01' WHERE login='{LOGIN}';")
        reader = self.management_reader()
        before = operator._credential_readback(reader, record, finite=True)
        self.assertIs(before['unallocated'], True)
        # Exercise the exact metadata statement under the restricted test
        # login. Socket-only PostgreSQL must fail TLS/SCRAM acceptance.
        from tools.paper_v18_acceptance import METADATA, _validated
        query = METADATA % (operator._literal(LOGIN), operator._literal(LOGIN), record['role_oid'])
        observed = json.loads(self.db.scalar("BEGIN READ ONLY; SELECT row_to_json(m) FROM ("
            + query + ") AS m(a,b,c,d,e,f,g,h,i,j); ROLLBACK;", role=LOGIN))
        row = tuple(observed[k] for k in 'abcdefghij')
        self.assertEqual(row[:3], (True, True, True))
        self.assertIs(row[4], True)
        self.assertIs(row[5], False)
        with self.assertRaises(ValueError):
            _validated(row, before['expires_at_us'])
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.runs;'), '0')
        first = operator.finite_window(record, before)
        head = self.rpc('head')
        native = operator.finite_empty_head_window(record, head, latest_control=self.rpc('latest_control'))
        self.assertEqual(native['expires_at_us'], first['expires_at_us'])
        self.assertLessEqual(native['remaining_us'], first['remaining_us'])
        self.assertFalse(native['start_authorized'])
        self.assertIs(operator._credential_readback(reader, record, finite=True)['unallocated'], False)
        self.start()
        with self.assertRaises(operator.Refused):
            operator.finite_empty_head_window(record, head, latest_control=self.rpc('latest_control'))
        with self.assertRaises(operator.Refused):
            operator.finite_empty_head_window(record, self.rpc('head'), latest_control=None)

    def expire_fixture_binding(self):
        self.addCleanup(self.db.sql, f"UPDATE vn_paper_v6.bindings SET expires_at='2099-01-01' WHERE login='{LOGIN}';")
        self.db.sql(f"UPDATE vn_paper_v6.bindings SET expires_at=clock_timestamp() WHERE login='{LOGIN}';")

    def test_v18_expiry_while_waiting_for_run_lock_refuses_control(self):
        self.rpc('head')
        holder = self.db.begin_sql("SET application_name='finite_holder'; BEGIN; "
            f"SELECT 1 FROM vn_paper_v6.runs WHERE owner_id='{OWNER}' AND run_id='{RUN}' FOR UPDATE; "
            "SELECT pg_sleep(4); COMMIT;", timeout=8)
        self.db.wait_until("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='finite_holder' AND wait_event='PgSleep');")
        waiting = self.db.begin_sql(self.query('control', {'request_id':START, 'action':'start'}), role=LOGIN, timeout=8)
        self.db.wait_until(f"SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE usename='{LOGIN}' AND wait_event_type='Lock');")
        self.expire_fixture_binding()
        holder.wait()
        result = waiting.wait(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('paper_principal_refused', result.stderr)
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.controls;'), '0')
        self.assertEqual(self.db.scalar('SELECT bytes FROM vn_paper_v6.runs;'), '512')

    def test_v18_already_admitted_stop_can_commit_after_expiry_without_being_applied(self):
        self.start()
        self.append(self.entry())
        closing = self.db.begin_sql("SET application_name='finite_admitted'; BEGIN; "
            + self.query('begin_close', {'request_id':STOP, 'reason':'owner_stop'})
            + " SELECT pg_sleep(4); COMMIT;", role=LOGIN, timeout=8)
        self.db.wait_until("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='finite_admitted' AND wait_event='PgSleep');")
        self.expire_fixture_binding()
        # The closing transaction was admitted but is still invisible here.
        self.assertEqual(self.db.scalar('SELECT closing_phase FROM vn_paper_v6.runs;'), 'open')
        closing.wait()
        self.assertEqual(self.db.scalar(f"SELECT closing_phase='closing' AND closing_request_id='{STOP}' "
            "AND frozen_revision=1 AND revision=1 AND terminal_wire IS NULL FROM vn_paper_v6.runs;"), 't')
        self.assertEqual(self.db.scalar(f"SELECT count(*) FROM vn_paper_v6.controls WHERE request_id='{STOP}' AND action='stop';"), '1')
        refused = self.db.sql(self.query('get_closing'), role=LOGIN, check=False)
        self.assertNotEqual(refused.returncode, 0)
        # A fresh request fails the initial SELECT INTO STRICT on an expired
        # binding. Only a request already waiting on the lock reaches 42501.
        self.assertIn('P0002:', refused.stderr)
        self.assertIn('vn_paper_v6.rpc(text,jsonb)', refused.stderr)

    def test_all_ordinary_rows_are_counted_and_exact_readbacks_are_free(self):
        start=self.start();self.assertEqual(self.rpc('head')['bytes'],1024)
        raw=b'{"kind":"complete","capsules":[]}'
        original=self.rpc('admit_source',{'packet_id':OTHER,'wire':encoded(raw)})
        self.assertEqual(self.rpc('head')['bytes'],1024+512+len(raw))
        self.assertEqual(self.rpc('admit_source',{'packet_id':OTHER,'wire':encoded(raw)})['accepted_at_us'],original['accepted_at_us'])
        self.assertEqual(self.rpc('control',{'request_id':START,'action':'start'}),start)
        self.assertEqual(self.rpc('head')['bytes'],1024+512+len(raw))

    def test_nullable_closing_or_rescue_fields_cannot_bypass_schema_checks(self):
        self.rpc('head')
        for fields in (
            f"closing_phase='closing',closing_request_id='{STOP}',closing_reason='capacity',frozen_revision=NULL",
            f"closing_phase='closing',closing_request_id='{STOP}',closing_reason='capacity',frozen_revision=1,frozen_head=NULL",
            "rescue_wire=decode('61','hex'),rescue_sha256='"+'1'*64+"',rescue_for_sequence=NULL,rescue_for_sha256='"+'2'*64+"'",
            "rescue_wire=decode('61','hex'),rescue_sha256='"+'1'*64+"',rescue_for_sequence=1,rescue_for_sha256=NULL"):
            with self.subTest(fields=fields):
                result=self.db.sql('UPDATE vn_paper_v6.runs SET '+fields+';',check=False)
                self.assertNotEqual(result.returncode,0)
        self.assertEqual(self.rpc('head')['phase'],'open')
        self.assertIsNone(self.rpc('get_rescue'))

    def test_warmup_stop_remains_resumable_but_explicit_zero_close_is_terminal(self):
        self.start();self.rpc('control',{'request_id':STOP,'action':'stop'})
        self.assertEqual(self.rpc('head')['phase'],'open')
        self.rpc('control',{'request_id':OTHER,'action':'start'})
        closing=self.close(request='10000000-0000-4000-8000-000000000007',reason='capacity');self.assertEqual(closing['frozen_sequence'],0)
        prepared=self.prepare(closing,[]);applied=self.apply(prepared)
        self.assertEqual(applied['phase'],'applied');self.assertEqual(self.rpc('head')['sequence'],0)
        self.assertTrue(self.rpc('control',{'request_id':'10000000-0000-4000-8000-000000000008','action':'start'})['closed'])

    def test_capacity_atomically_fences_and_preserves_full_terminal_reserve(self):
        self.start();self.db.sql(f"UPDATE vn_paper_v6.runs SET bytes={NORMAL_LIMIT} WHERE owner_id='{OWNER}';")
        refused=self.rpc('admit_source',{'packet_id':OTHER,'wire':encoded(b'fresh')})
        self.assertTrue(refused['closed']);self.assertEqual(refused['reason'],'capacity')
        self.assertIsNone(self.rpc('get_source',{'packet_id':OTHER}))
        closing=self.rpc('get_closing');self.assertEqual(closing['bytes'],NORMAL_LIMIT+512+1024)
        prepared=self.prepare(closing,[]);self.apply(prepared)
        self.assertLessEqual(self.rpc('head')['bytes'],1073741824)

    def test_initialized_stop_fences_all_new_writers_and_existing_originals_survive(self):
        self.start();wire=self.entry();self.append(wire)
        raw=b'{"kind":"complete","capsules":[]}'
        source=self.rpc('admit_source',{'packet_id':OTHER,'wire':encoded(raw)})
        self.rpc('control',{'request_id':STOP,'action':'stop'});closing=self.rpc('get_closing')
        frozen=self.rpc('head')['bytes']
        for op,body in (('admit_source',{'packet_id':'10000000-0000-4000-8000-000000000007','wire':encoded(b'new')}),
            ('put_artifact',{'kind':'mark','sha256':'1'*64,'wire':encoded(canonical({'format':'dashboard-prospective-source-recipe-v1','kind':'mark','sha256':'1'*64}))}),
            ('control',{'request_id':'10000000-0000-4000-8000-000000000008','action':'start'})):
            self.assertTrue(self.rpc(op,body)['closed'])
        self.assertEqual(base64.b64decode(self.append(wire)['wire']),wire)
        self.assertEqual(self.rpc('admit_source',{'packet_id':OTHER,'wire':encoded(raw)})['accepted_at_us'],source['accepted_at_us'])
        for i in range(10):
            self.rpc('control',{'request_id':f'10000000-0000-4000-8000-{100+i:012d}','action':'stop'})
        self.assertEqual(self.rpc('head')['bytes'],frozen)
        self.assertEqual(self.rpc('get_closing')['request_id'],closing['request_id'])
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.controls;'),'2')

    def test_unknown_original_has_permanent_scope_head_and_body_bound_exclusion_without_growth(self):
        self.start();first=self.entry();self.append(first);head=self.rpc('head')
        pending=self.entry(OTHER,sequence=2,prior=head['sha256'],kind='decision')
        closing=self.close();before=self.rpc('head')['bytes']
        proof=self.rpc('resolve',self.append_body(pending,1,head['sha256']))
        self.assertEqual((proof['reason'],proof['request_id'],proof['frozen_sequence'],proof['frozen_sha256']),('closing_committed',STOP,1,head['sha256']))
        self.assertEqual(base64.b64decode(proof['wire']),pending);self.assertEqual(proof['rpc_body_sha256'],head['rpc_body_sha256'])
        self.assertEqual(self.append(pending,expected=1,prior=head['sha256'])['reason'],'closing_committed')
        self.assertEqual(self.rpc('head')['bytes'],before)
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.rejections;'),'0')
        self.assertIsNone(self.rpc('get',{'command_id':OTHER}))
        self.assertEqual(base64.b64decode(self.rpc('resolve',self.append_body(first,0,None))['wire']),first)

    def test_first_prepared_original_wins_and_cached_stop_applies_atomically(self):
        self.start();self.append(self.entry());closing=self.close();stop=self.cached()
        prepared=self.prepare(closing,[stop]);original_bundle=base64.b64decode(prepared['bundle_wire'])
        competing=self.prepare(closing,[b'different untrusted preparation'])
        self.assertEqual(base64.b64decode(competing['bundle_wire']),original_bundle)
        self.assertEqual(self.rpc('head')['sequence'],1)
        self.refused('apply_terminal',{'request_id':STOP,'sha256':'0'*64})
        # The cache Stop insert must roll back when the following run/head phase
        # update fails, retaining the original preparation and predecessor.
        self.db.sql("ALTER TABLE vn_paper_v6.runs ADD CONSTRAINT fixture_apply_refused CHECK(closing_phase<>'applied');")
        self.refused('apply_terminal',{'request_id':STOP,'sha256':prepared['bundle_sha256']})
        self.assertEqual(self.rpc('head')['sequence'],1)
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.entries;'),'1')
        self.db.sql('ALTER TABLE vn_paper_v6.runs DROP CONSTRAINT fixture_apply_refused;')
        applied=self.apply(prepared);self.assertEqual(applied['phase'],'applied')
        head=self.rpc('head');self.assertEqual((head['sequence'],head['sha256']),(2,sha(stop)))
        self.apply(prepared);self.assertEqual(self.rpc('head')['bytes'],head['bytes'])
        self.assertEqual([base64.b64decode(row['wire']) for row in self.rpc('scan',{'after_sequence':1,'limit':25})],[stop])

    def test_malformed_bundle_wrong_namespace_scope_head_or_nonterminal_cannot_prepare(self):
        self.start();self.append(self.entry());closing=self.close()
        valid=self.cached()
        cases=[[self.entry(OTHER,sequence=2,prior=closing['frozen_sha256'],kind='control')],
            [self.entry(terminal_id(STOP,'stop'),sequence=3,prior=closing['frozen_sha256'],kind='control')],
            [self.entry(terminal_id(STOP,'stop'),sequence=2,prior=closing['frozen_sha256'],kind='decision')],[],[valid,valid,valid]]
        for entries in cases:
            with self.subTest(entries=len(entries)):
                raw=self.bundle(closing,entries)
                self.refused('prepare_terminal',{'request_id':STOP,'wire':encoded(raw),'sha256':sha(raw)})
                self.assertEqual(self.rpc('get_closing')['phase'],'closing')
        self.refused('append',self.append_body(valid,1,closing['frozen_sha256']))
        self.assertEqual(self.prepare(closing,[valid])['phase'],'prepared')

    def test_old_writer_capability_cannot_create_any_new_row(self):
        self.refused('control',{'request_id':START,'action':'start'},protocol=17)
        self.refused('control',{'request_id':START,'action':'start'},protocol='18')
        self.refused('control',{'request_id':START,'action':'start'},protocol=True)
        self.refused('admit_source',{'packet_id':OTHER,'wire':encoded(b'new')},protocol=None)
        self.assertEqual(self.rpc('head')['bytes'],512)
        self.assertEqual(self.rpc('head')['phase'],'open')

    def test_ordinary_entry_and_fitting_rescue_are_atomic_even_if_cache_update_silently_fails(self):
        self.start();wire=self.entry();before=self.rpc('head')['bytes']
        self.db.sql("CREATE FUNCTION public.fixture_skip_cache() RETURNS trigger LANGUAGE plpgsql AS $$BEGIN IF NEW.rescue_wire IS NOT NULL THEN RETURN NULL; END IF; RETURN NEW; END$$; CREATE TRIGGER fixture_skip_cache BEFORE UPDATE ON vn_paper_v6.runs FOR EACH ROW EXECUTE FUNCTION public.fixture_skip_cache();")
        try:
            self.refused('append',self.append_body(wire))
            self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.entries;'),'0')
            self.assertEqual(self.rpc('head')['sequence'],0)
            self.assertEqual(self.rpc('head')['bytes'],before)
            self.assertIsNone(self.rpc('get_rescue'))
        finally:
            self.db.sql('DROP TRIGGER fixture_skip_cache ON vn_paper_v6.runs; DROP FUNCTION public.fixture_skip_cache();')
        self.append(wire)
        self.assertTrue(self.rpc('head')['rescue_ready'])
        self.assertEqual(self.cached(),self.rescue(wire))

    def test_old_original_remains_bound_to_its_rescue_hash_after_latest_cache_replacement(self):
        self.start();first=self.entry();self.append(first);initial=self.rescue(first)
        second=self.entry(OTHER,sequence=2,prior=sha(first),kind='decision')
        self.append(second,expected=1,prior=sha(first));latest=self.cached();counter=self.rpc('head')['bytes']
        self.assertEqual(base64.b64decode(self.append(first)['wire']),first)
        self.assertEqual(self.append(first)['rescue_sha256'],sha(initial))
        changed=self.rescue(first,padding=1)
        self.refused('append',self.append_body(first,rescue=changed))
        self.refused('resolve',self.append_body(first,rescue=changed))
        self.assertEqual(self.rpc('resolve',self.append_body(first))['rescue_sha256'],sha(initial))
        self.assertEqual(self.cached(),latest);self.assertEqual(self.rpc('head')['bytes'],counter)
        expected=512+512+len(first)+512+len(second)+512+len(latest)+512
        self.assertEqual(counter,expected)

    def test_missing_or_oversized_rescue_cannot_admit_any_new_economic_head(self):
        self.start();wire=self.entry();body=self.append_body(wire)
        del body['rescue_wire'];del body['rescue_sha256']
        self.refused('append',body)
        oversized=self.rescue(wire,padding=524289)
        self.refused('append',self.append_body(wire,rescue=oversized))
        self.assertEqual(self.rpc('head')['sequence'],0)
        self.assertIsNone(self.rpc('get_rescue'))
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.entries;'),'0')

    def test_legacy_initialized_head_without_rescue_is_retained_but_cannot_resume_writes(self):
        wire=self.entry();digest=sha(wire)
        self.rpc('head')
        self.db.sql(f"INSERT INTO vn_paper_v6.entries(owner_id,run_id,command_id,sequence,sha256,wire) VALUES('{OWNER}','{RUN}','{COMMAND}',1,'{digest}',decode('{encoded(wire)}','base64')); UPDATE vn_paper_v6.runs SET revision=1,head='{digest}',bytes=bytes+{len(wire)+512};")
        self.assertFalse(self.rpc('head')['rescue_ready']);self.assertIsNone(self.rpc('get_rescue'))
        denied=self.rpc('control',{'request_id':START,'action':'start'})
        self.assertTrue(denied['closed']);self.assertEqual(denied['reason'],'recovery')
        self.assertEqual(self.rpc('head')['sequence'],1)
        self.assertEqual(base64.b64decode(self.rpc('get',{'command_id':COMMAND})['wire']),wire)

    def test_latest_warmup_stop_can_be_promoted_without_extra_control_or_new_identity(self):
        self.start();self.rpc('control',{'request_id':STOP,'action':'stop'})
        before=self.rpc('head')['bytes'];closing=self.close()
        self.assertEqual(closing['request_id'],STOP)
        self.assertEqual(closing['bytes'],before+1024)
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.controls;'),'2')

    def test_maximum_cached_stop_fits_reserved_budget_with_complete_accounting(self):
        self.start();first=self.entry();base=self.rescue(first)
        stop=self.rescue(first,padding=524288-len(base))
        self.assertEqual(len(stop),524288)
        self.append(first,rescue=stop)
        self.db.sql(f"UPDATE vn_paper_v6.runs SET bytes={NORMAL_LIMIT} WHERE owner_id='{OWNER}';")
        closing=self.close();self.assertEqual(self.cached(),stop)
        bundle=self.bundle(closing,[stop]);self.assertLessEqual(len(bundle),1400000)
        prepared=self.prepare(closing,[stop]);self.apply(prepared)
        self.assertEqual(self.rpc('head')['bytes'],NORMAL_LIMIT+512+1024+len(bundle)+512+524288+512)
        self.assertLess(self.rpc('head')['bytes'],1073741824)

    def test_stop_wins_run_lock_then_unknown_original_is_excluded_without_retaining_it(self):
        self.start();first=self.entry();self.append(first);head=self.rpc('head')
        original=self.entry(OTHER,sequence=2,prior=head['sha256'],kind='decision')
        gate=self.db.begin_sql("SET application_name='closing_wins_fixture'; BEGIN; "+self.query('begin_close',{'request_id':STOP,'reason':'owner_stop'})+" SELECT pg_sleep(2); COMMIT;",role=LOGIN,timeout=6)
        self.db.wait_until("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='closing_wins_fixture' AND wait_event='PgSleep');")
        late=self.db.begin_sql(self.query('append',self.append_body(original,1,head['sha256'])),role=LOGIN,timeout=6)
        gate.wait();result=json.loads(late.wait().stdout.strip())
        self.assertEqual(result['reason'],'closing_committed')
        self.assertEqual(base64.b64decode(result['wire']),original)
        self.assertEqual(self.rpc('head')['sequence'],1)
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.rejections;'),'0')

    def test_original_commit_wins_run_lock_and_closing_freezes_that_exact_head(self):
        self.start();first=self.entry();self.append(first);head=self.rpc('head')
        original=self.entry(OTHER,sequence=2,prior=head['sha256'],kind='decision')
        gate=self.db.begin_sql("SET application_name='ordinary_wins_fixture'; BEGIN; "+self.query('append',self.append_body(original,1,head['sha256']))+" SELECT pg_sleep(2); COMMIT;",role=LOGIN,timeout=6)
        self.db.wait_until("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='ordinary_wins_fixture' AND wait_event='PgSleep');")
        following=self.db.begin_sql(self.query('begin_close',{'request_id':STOP,'reason':'owner_stop'}),role=LOGIN,timeout=6)
        gate.wait();closing=json.loads(following.wait().stdout.strip())
        self.assertEqual((closing['frozen_sequence'],closing['frozen_sha256']),(2,sha(original)))
        resolved=self.rpc('resolve',self.append_body(original,1,head['sha256']))
        self.assertEqual(base64.b64decode(resolved['wire']),original)

    def test_genuine_each_admitted_head_has_cached_stop_and_new_process_uses_original_clock(self):
        from tools.measure_prospective_capacity import genuine_held_prefix
        from tests.test_prospective_ga_v3_model import new_inputs
        from vonneumann.core.prospective_runtime import ProspectiveRuntime,JournalEntry,_inputs
        from vonneumann.core.prospective_terminal import prepare_rescue,terminal_from_rescue,verify_terminal,TerminalBundle
        payload=asyncio.run(genuine_held_prefix(native_uuid4=True))
        owner,run=payload['owner_id'],payload['run_id'];login='vn_paper_'+'c'*32
        self.db.sql(f"INSERT INTO auth.users VALUES('{owner}'); CREATE ROLE {login} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 2 VALID UNTIL '2099-01-01'; GRANT USAGE ON SCHEMA vn_paper_v6 TO {login}; GRANT EXECUTE ON FUNCTION vn_paper_v6.rpc(text,jsonb) TO {login}; INSERT INTO vn_paper_v6.bindings VALUES('{login}','{owner}','{run}','2099-01-01');")
        self.addCleanup(self.db.sql,f"DROP OWNED BY {login}; DROP ROLE {login}; DELETE FROM vn_paper_v6.bindings WHERE login='{login}';")
        def rpc(operation,body=None):
            wire=json.dumps({'owner_id':owner,'run_id':run,'protocol':18,**(body or {})})
            return json.loads(self.db.scalar("SELECT vn_paper_v6.rpc('"+operation+"',$v$"+wire+"$v$::jsonb);",role=login,timeout=20))
        runtime=ProspectiveRuntime(owner,run,object(),lambda kind,digest:payload['artifacts'][kind,digest])
        rpc('control',{'request_id':str(uuid4()),'action':'start'})
        last_rescue=None
        for index,original in enumerate(payload['entries']):
            row=original.to_dict();runtime._accept(original)
            clock=_inputs(row['witness']['inputs'])
            state=runtime.state.to_dict();binding=state['source']['current_binding']
            # Literal independently supplied fixture clocks stay in their
            # admitted acquisition epoch. Nothing captures a production clock.
            rescue=prepare_rescue(runtime,new_inputs(clock.event_us+1,clock.clock.monotonic_us+1,
                serial=5000+index,generation=state['engine']['generation']+1,epoch=binding['acquisition_epoch']))
            rpc('append',{'command_id':row['command_id'],'wire':encoded(original.wire),
                'expected_sequence':int(row['sequence'])-1,'expected_sha256':row['previous_sha256'],
                'rescue_wire':encoded(rescue.wire),'rescue_sha256':rescue.sha256})
            retained=rpc('get_rescue')
            self.assertEqual(base64.b64decode(retained['wire']),rescue.wire)
            self.assertEqual((retained['head_sequence'],retained['head_sha256']),(runtime.sequence,runtime.head_sha256))
            last_rescue=rescue
        before=runtime.state.to_dict();self.assertEqual(len(before['positions']),8)
        # A new process verifies the prefix, then uses the OLD head's retained
        # actual Stop clock; it creates no rollover, restamp or provider sample.
        restarted=ProspectiveRuntime(owner,run,object(),lambda kind,digest:payload['artifacts'][kind,digest])
        restarted.restore(payload['entries'])
        closing=rpc('begin_close',{'request_id':str(uuid4()),'reason':'owner_stop'})
        bundle=terminal_from_rescue(restarted,closing['request_id'],last_rescue)
        following=verify_terminal(restarted,bundle)
        self.assertEqual(len(bundle.entries),1)
        self.assertEqual(bundle.entries[0].wire,last_rescue.wire)
        prepared=rpc('prepare_terminal',{'request_id':closing['request_id'],'wire':encoded(bundle.wire),'sha256':bundle.sha256})
        self.assertEqual(base64.b64decode(prepared['bundle_wire']),bundle.wire)
        rpc('apply_terminal',{'request_id':closing['request_id'],'sha256':bundle.sha256})
        entries=[];cursor=0
        while True:
            page=rpc('scan',{'after_sequence':cursor,'limit':25})
            if not page:break
            entries.extend(JournalEntry(base64.b64decode(row['wire'])) for row in page)
            cursor=int(entries[-1].to_dict()['sequence'])
        final_runtime=ProspectiveRuntime(owner,run,object(),lambda kind,digest:payload['artifacts'][kind,digest])
        final=final_runtime.restore(entries).to_dict()
        self.assertEqual(final,following.state.to_dict());self.assertEqual(final['status'],'stopped')
        for field in ('positions','accounts','reserve','source'):self.assertEqual(final[field],before[field])
        assessments=[row for batch in final_runtime.history for row in batch['assessments']]
        self.assertEqual(len(assessments),8)
        self.assertTrue(all(row['status']=='aborted' and not row['selection_eligible'] and row['fitness_float64'] is None for row in assessments))
        self.assertEqual(TerminalBundle(base64.b64decode(rpc('get_closing')['bundle_wire'])).wire,bundle.wire)
