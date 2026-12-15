"""JWT-owner v6 archive after actual native closing and finite writer expiry.

Opt-in only: one owned socket-only PostgreSQL17 fixture, never an existing DB.
Genuine source/kernel originals include replacement, lineage and eight retained
holdings. Mutated malformed records below exist only inside rolled-back tests.
"""
from __future__ import annotations

import asyncio
import base64
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest
from uuid import UUID, uuid4

from tests.postgres import harness

ROOT = Path(__file__).resolve().parents[4]
MIGRATIONS = ROOT/'supabase/migrations'
ARCHIVE = MIGRATIONS/'20261214010000_vonneumann_paper_v6_owner_archive.sql'
RESEARCH = ROOT/'services/vonneumann/research/paper-owner-archive-20261214'
LOGIN = 'vn_paper_'+'e'*32
OTHER = 'f0000000-0000-4000-8000-000000000001'
EMPTY = 'f0000000-0000-4000-8000-000000000002'


def literal(value):
    if value is None:
        return 'NULL'
    if isinstance(value, int):
        return str(value)
    return "'"+str(value).replace("'", "''")+"'"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


class ProspectiveArchiveV6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get(harness.OPT_IN) != '1':
            raise unittest.SkipTest('Explicit isolated PostgreSQL opt-in required')
        cls.db = harness.IsolatedPostgres(); cls.addClassCleanup(cls.db.close); cls.db.start()
        for filename in ('20261117010000_vonneumann_paper_v6.sql',
                         '20261118010000_vonneumann_paper_v6_search_path.sql',
                         '20261130010000_vonneumann_paper_v6_closing.sql'):
            cls.db.sql((MIGRATIONS/filename).read_text(), timeout=30)
        # Match the existing exposed curated namespace, not a new API exposure.
        cls.db.sql('CREATE SCHEMA vn_read AUTHORIZATION vn_contract_owner; '
            'REVOKE ALL ON SCHEMA vn_read FROM PUBLIC,anon,service_role; '
            'GRANT USAGE ON SCHEMA vn_read TO authenticated;')
        spec = importlib.util.spec_from_file_location('paper_owner_archive_fixture', RESEARCH/'fixture.py')
        fixture = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture)
        cls.payload = asyncio.run(fixture.genuine_archive_prefix())
        cls.owner, cls.run_id = cls.payload['owner_id'], cls.payload['run_id']
        cls.db.sql(f"INSERT INTO auth.users VALUES({literal(cls.owner)}),({literal(OTHER)}); "
            f"CREATE ROLE {LOGIN} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 2 VALID UNTIL '2099-01-01'; "
            f"GRANT USAGE ON SCHEMA vn_paper_v6 TO {LOGIN}; GRANT EXECUTE ON FUNCTION vn_paper_v6.rpc(text,jsonb) TO {LOGIN}; "
            f"INSERT INTO vn_paper_v6.bindings VALUES('{LOGIN}',{literal(cls.owner)},{literal(cls.run_id)},'2099-01-01');")
        from tests.security_support import deny_network
        with deny_network():
            from tests.test_prospective_ga_v3_model import new_inputs
            from vonneumann.core.prospective_runtime import ProspectiveRuntime, _inputs, JournalEntry
            from vonneumann.core.prospective_terminal import prepare_rescue, terminal_from_rescue, verify_terminal
            runtime = ProspectiveRuntime(cls.owner, cls.run_id, object(), lambda kind, digest: cls.payload['artifacts'][kind, digest])
            cls.writer('control', {'request_id': str(uuid4()), 'action': 'start'})
            for index, entry in enumerate(cls.payload['entries']):
                row = entry.to_dict(); runtime._accept(entry); clock = _inputs(row['witness']['inputs'])
                state = runtime.state.to_dict(); epoch = state['source']['current_binding']['acquisition_epoch']
                rescue = prepare_rescue(runtime, new_inputs(clock.event_us+1, clock.clock.monotonic_us+1,
                    serial=7000+index, generation=state['engine']['generation']+1, epoch=epoch))
                cls.writer('append', {'command_id': row['command_id'], 'wire': base64.b64encode(entry.wire).decode(),
                    'expected_sequence': int(row['sequence'])-1, 'expected_sha256': row['previous_sha256'],
                    'rescue_wire': base64.b64encode(rescue.wire).decode(), 'rescue_sha256': rescue.sha256})
            cls.before_stop = runtime.state.to_dict()
            if len(cls.before_stop['positions']) != 8 or cls.before_stop['engine']['generation'] < 1:
                raise AssertionError('Fixture did not retain replacement and eight holdings')
            closing = cls.writer('begin_close', {'request_id': str(uuid4()), 'reason': 'owner_stop'})
            bundle = terminal_from_rescue(runtime, closing['request_id'], rescue)
            following = verify_terminal(runtime, bundle)
            cls.writer('prepare_terminal', {'request_id': closing['request_id'],
                'wire': base64.b64encode(bundle.wire).decode(), 'sha256': bundle.sha256})
            cls.writer('apply_terminal', {'request_id': closing['request_id'], 'sha256': bundle.sha256})
            cls.entries = tuple(cls.payload['entries'])+tuple(bundle.entries)
            cls.final = following.state.to_dict()
            replay = ProspectiveRuntime(cls.owner, cls.run_id, object(), lambda kind, digest: cls.payload['artifacts'][kind, digest])
            replay.restore(cls.entries)
            if replay.state.to_dict() != cls.final or replay.history != following.history:
                raise AssertionError('Native terminal originals differ from genuine replay')
            cls.history = deepcopy(following.history)
        cls.sequence, cls.head = len(cls.entries), cls.entries[-1].sha256
        cls.hostile_regressions = {'defaults': [], 'schema': [], 'names': []}
        cls.rehearse_hostile_catalogues()
        cls.before_migration = cls.snapshot()
        cls.canonical_before = cls.writer('head')
        cls.scan_before = cls.writer('scan', {'after_sequence': max(0, cls.sequence-2), 'limit': 25})
        cls.db.sql(ARCHIVE.read_text(), timeout=30)
        if cls.snapshot() != cls.before_migration:
            raise AssertionError('Archive migration changed native originals, accounting or ACLs')
        cls.canonical_after = cls.writer('head')
        cls.scan_after = cls.writer('scan', {'after_sequence': max(0, cls.sequence-2), 'limit': 25})
        # Native current time can change; everything else in its descriptor cannot.
        for descriptor in (cls.canonical_before, cls.canonical_after):
            descriptor.pop('db_now_us', None)
        if cls.canonical_before != cls.canonical_after or cls.scan_before != cls.scan_after:
            raise AssertionError('Archive broke canonical v18 descriptor/original reads')
        cls.db.sql((RESEARCH/'rollback.sql').read_text(), timeout=20)
        denied = cls.db.sql('SET request.jwt.claim.sub='+literal(cls.owner)+'; SELECT vn_read.paper_v6_summary('+literal(cls.run_id)+');', role='authenticated', check=False)
        if denied.returncode == 0 or cls.snapshot() != cls.before_migration:
            raise AssertionError('Revoke-only rollback failed to close new API or changed native state')
        rollback_head = cls.writer('head'); rollback_head.pop('db_now_us', None)
        if rollback_head != cls.canonical_after or cls.writer('scan', {'after_sequence': max(0, cls.sequence-2), 'limit': 25}) != cls.scan_after:
            raise AssertionError('Archive rollback broke canonical v18 reads')
        cls.db.sql('GRANT EXECUTE ON FUNCTION vn_read.paper_v6_directory(uuid,uuid,integer,integer),'
            'vn_read.paper_v6_summary(uuid,bigint,text,integer),vn_read.paper_v6_history(uuid,bigint,text,bigint,integer,integer) TO authenticated;')
        cls.db.sql(f"ALTER ROLE {LOGIN} NOLOGIN VALID UNTIL '2000-01-01'; "
            f"UPDATE vn_paper_v6.bindings SET expires_at='2000-01-01' WHERE login='{LOGIN}';")
        cls.expired_snapshot = cls.snapshot()

    @classmethod
    def read_catalogue(cls):
        return cls.db.scalar("SELECT jsonb_build_object('defaults',(SELECT coalesce(jsonb_agg(to_jsonb(d) ORDER BY d.oid),'[]') FROM pg_default_acl d),"
            "'namespace',(SELECT to_jsonb(n) FROM pg_namespace n WHERE n.nspname='vn_read'),"
            "'functions',(SELECT coalesce(jsonb_agg(to_jsonb(p) ORDER BY p.oid),'[]') FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='vn_read'));", timeout=20)

    @classmethod
    def rehearse_refusal(cls, category, name, prepare, cleanup, diagnostic):
        cls.db.sql(prepare)
        try:
            before_catalogue, before_native = cls.read_catalogue(), cls.snapshot()
            head = cls.writer('head'); head.pop('db_now_us', None)
            scan = cls.writer('scan', {'after_sequence': max(0, cls.sequence-2), 'limit': 25})
            refused = cls.db.sql(ARCHIVE.read_text(), check=False, timeout=30)
            if refused.returncode == 0 or diagnostic not in refused.stderr:
                raise AssertionError('Hostile '+category+' did not atomically refuse: '+name)
            if cls.read_catalogue() != before_catalogue or cls.snapshot() != before_native:
                raise AssertionError('Refused migration changed defaults, existing namespace/functions or native originals')
            after_head = cls.writer('head'); after_head.pop('db_now_us', None)
            if head != after_head or scan != cls.writer('scan', {'after_sequence': max(0, cls.sequence-2), 'limit': 25}):
                raise AssertionError('Refused migration changed canonical native readback')
            cls.hostile_regressions[category].append(name)
        finally:
            cls.db.sql(cleanup)

    @classmethod
    def rehearse_hostile_catalogues(cls):
        # These default/ACL changes exist ONLY in the owned disposable database.
        # The production migration must neither repair nor change such state.
        cls.db.sql('CREATE ROLE paper_archive_acl_probe NOLOGIN NOINHERIT; '
            'CREATE FUNCTION vn_read.archive_existing_fixture_sentinel() RETURNS integer LANGUAGE sql AS $$ SELECT 42 $$; '
            'REVOKE ALL ON FUNCTION vn_read.archive_existing_fixture_sentinel() FROM PUBLIC; '
            'ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT SELECT ON TABLES TO paper_archive_acl_probe;')
        original_catalogue = cls.read_catalogue()
        for name, scope, option in [('global', '', ''), ('schema', ' IN SCHEMA vn_read', ''),
                                    ('schema-grant-option', ' IN SCHEMA vn_read', ' WITH GRANT OPTION')]:
            cls.rehearse_refusal('defaults', name,
                'ALTER DEFAULT PRIVILEGES FOR ROLE postgres'+scope+' GRANT EXECUTE ON FUNCTIONS TO paper_archive_acl_probe'+option+';',
                'ALTER DEFAULT PRIVILEGES FOR ROLE postgres'+scope+' REVOKE ALL ON FUNCTIONS FROM paper_archive_acl_probe;',
                'paper_archive_acl_postcondition_refused')
        if cls.read_catalogue() != original_catalogue:
            raise AssertionError('Hostile default rehearsal changed unrelated existing defaults')
        schema_cases = [
            ('authenticated-create', 'GRANT CREATE ON SCHEMA vn_read TO authenticated;', 'REVOKE CREATE ON SCHEMA vn_read FROM authenticated;'),
            ('public-create', 'GRANT CREATE ON SCHEMA vn_read TO PUBLIC;', 'REVOKE CREATE ON SCHEMA vn_read FROM PUBLIC;'),
            ('other-role-create', 'GRANT CREATE ON SCHEMA vn_read TO paper_archive_acl_probe;', 'REVOKE CREATE ON SCHEMA vn_read FROM paper_archive_acl_probe;'),
            ('inherited-owner-create', 'GRANT vn_contract_owner TO authenticated WITH INHERIT TRUE;', 'REVOKE vn_contract_owner FROM authenticated;'),
            ('wrong-schema-owner', 'ALTER SCHEMA vn_read OWNER TO paper_archive_acl_probe;', 'ALTER SCHEMA vn_read OWNER TO vn_contract_owner;')]
        for name, prepare, cleanup in schema_cases:
            cls.rehearse_refusal('schema', name, prepare, cleanup, 'paper_archive_schema_authority_refused')
        for name, signature in [('defaulted-helper-overload', '_paper_v6_archive_boundary(uuid,bigint,text,integer)'),
                                ('entrypoint-overload', 'paper_v6_summary(uuid,text)')]:
            declaration = ('run uuid,cutoff bigint,digest text,extra integer DEFAULT 0' if name.startswith('defaulted')
                else "run uuid,label text DEFAULT 'fixture'")
            function_name = signature.split('(')[0]
            cls.rehearse_refusal('names', name,
                'CREATE FUNCTION vn_read.'+function_name+'('+declaration+") RETURNS jsonb LANGUAGE sql SECURITY DEFINER AS $$ SELECT '{}'::jsonb $$;",
                'DROP FUNCTION vn_read.'+signature+';', 'paper_archive_name_collision_refused')
        # ALTER OWNER reconstructs schema owner ACL entries; prove the original
        # effective/persisted schema and all unrelated catalogue objects remain.
        if cls.read_catalogue() != original_catalogue:
            raise AssertionError('Hostile schema/name rehearsal changed unrelated catalogue')

    @classmethod
    def writer(cls, operation, body=None):
        body = {'owner_id': cls.owner, 'run_id': cls.run_id, 'protocol': 18, **(body or {})}
        return json.loads(cls.db.scalar('SELECT vn_paper_v6.rpc('+literal(operation)+','+literal(json.dumps(body))+'::jsonb);', role=LOGIN, timeout=20))

    @classmethod
    def snapshot(cls):
        # Private fixture evidence stays in memory. Only equality is reported.
        return cls.db.scalar("SELECT jsonb_build_object('rows',(SELECT jsonb_object_agg(name,digest) FROM ("
            "SELECT c.relname AS name,encode(sha256(convert_to(coalesce((SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text FROM vn_paper_v6.bindings t),'[]'),'UTF8')),'hex') digest FROM pg_class c WHERE c.oid='vn_paper_v6.bindings'::regclass "
            "UNION ALL SELECT 'runs',encode(sha256(convert_to(coalesce((SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text FROM vn_paper_v6.runs t),'[]'),'UTF8')),'hex') "
            "UNION ALL SELECT 'entries',encode(sha256(convert_to(coalesce((SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text FROM vn_paper_v6.entries t),'[]'),'UTF8')),'hex') "
            "UNION ALL SELECT 'rejections',encode(sha256(convert_to(coalesce((SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text FROM vn_paper_v6.rejections t),'[]'),'UTF8')),'hex') "
            "UNION ALL SELECT 'artifacts',encode(sha256(convert_to(coalesce((SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text FROM vn_paper_v6.artifacts t),'[]'),'UTF8')),'hex') "
            "UNION ALL SELECT 'sources',encode(sha256(convert_to(coalesce((SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text FROM vn_paper_v6.sources t),'[]'),'UTF8')),'hex') "
            "UNION ALL SELECT 'controls',encode(sha256(convert_to(coalesce((SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text)::text FROM vn_paper_v6.controls t),'[]'),'UTF8')),'hex')) q),"
            "'native_catalog',(SELECT jsonb_agg(to_jsonb(q) ORDER BY kind,name) FROM ("
            "SELECT 'schema' kind,n.nspname name,jsonb_build_array(n.oid,n.nspowner,n.nspacl) data FROM pg_namespace n WHERE n.nspname='vn_paper_v6' "
            "UNION ALL SELECT 'relation',c.relname,jsonb_build_array(c.oid,c.relowner,c.relacl,c.relrowsecurity) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='vn_paper_v6' "
            "UNION ALL SELECT 'column',c.relname||'.'||a.attname,jsonb_build_array(a.attnum,a.attacl) FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='vn_paper_v6' AND a.attnum>0 "
            "UNION ALL SELECT 'function',p.oid::regprocedure::text,jsonb_build_array(p.oid,p.proowner,p.proacl,p.proconfig,p.prosecdef,encode(sha256(convert_to(p.prosrc,'UTF8')),'hex')) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='vn_paper_v6') q));", timeout=20)

    def tearDown(self):
        self.assertEqual(self.snapshot(), self.expired_snapshot, 'Archive read or rolled-back refusal changed native state/catalog')

    def query(self, name, *args):
        return 'SELECT vn_read.paper_v6_'+name+'('+','.join(literal(arg) for arg in args)+');'

    def owner_query(self, source, *, owner=None, role='authenticated', check=True):
        owner = self.owner if owner is None else owner
        prefix = '' if owner == '' else 'SET request.jwt.claim.sub='+literal(owner)+'; '
        result = self.db.sql(prefix+source, role=role, check=check, timeout=20)
        return json.loads(result.stdout) if check else result

    def directory(self, after=None, through=None, rows=25, size=262144, **kwargs):
        return self.owner_query(self.query('directory', after, through, rows, size), **kwargs)

    def summary(self, run=None, through=None, digest=None, size=262144, **kwargs):
        return self.owner_query(self.query('summary', run or self.run_id, through, digest, size), **kwargs)

    def page(self, after=0, rows=25, size=262144, through=None, digest=None, **kwargs):
        return self.owner_query(self.query('history', self.run_id, self.sequence if through is None else through,
            self.head if digest is None else digest, after, rows, size), **kwargs)

    def test_expired_nologin_writer_remains_denied_but_owner_reads_in_read_only_transaction(self):
        refused = self.db.sql('SELECT 1;', role=LOGIN, check=False)
        self.assertNotEqual(refused.returncode, 0)
        result = self.owner_query('BEGIN READ ONLY; '+self.query('summary', self.run_id)+' COMMIT;')
        self.assertEqual(result['closing']['phase'], 'applied')
        self.assertEqual(result['through_sequence'], str(self.sequence))
        self.assertEqual(result['through_sha256'], self.head)
        self.assertTrue(result['is_current_head'])
        self.assertEqual(result['projection']['status'], 'stopped')
        self.assertEqual(len(result['projection']['positions']), 8)
        self.assertEqual(result['projection']['reserve'], self.final['reserve'])

    def test_complete_pages_preserve_original_provenance_economics_assessments_and_lineage(self):
        from vonneumann.research.numeric_wire import encode
        after, records = 0, []
        while True:
            page = self.page(after, rows=7)
            self.assertEqual(page['owner_id'], self.owner)
            self.assertEqual(page['through_sha256'], self.head)
            self.assertLessEqual(len(json.dumps(page, ensure_ascii=False).encode()), 262144)
            records.extend(page['records']); following = int(page['next_sequence'])
            self.assertGreater(following, after); after = following
            if not page['has_more']:
                break
        self.assertEqual(after, self.sequence)
        self.assertEqual([row['entry_sha256'] for row in records], [entry.sha256 for entry in self.entries])
        for entry, record in zip(self.entries, records):
            envelope = entry.to_dict(); candidate = json.loads(envelope['candidate_wire'])
            self.assertEqual(record['command_id'], envelope['command_id'])
            self.assertEqual(record['previous_sha256'], envelope['previous_sha256'])
            self.assertEqual(record['candidate_sha256'], envelope['candidate_sha256'])
            self.assertEqual(record['data'], candidate['history'])
            self.assertEqual(record['operations'], candidate['operations'])
        self.assertEqual([record['data'] for record in records], [json.loads(encode(row)) for row in self.history])
        completed = [a for record in records for a in record['data']['assessments'] if a['status']=='completed']
        aborted = [a for record in records for a in record['data']['assessments'] if a['status']=='aborted']
        self.assertEqual(len(completed), 8); self.assertEqual(len(aborted), 8)
        self.assertTrue(all(a['selection_eligible'] for a in completed))
        self.assertTrue(all(not a['selection_eligible'] and a['fitness_float64'] is None for a in aborted))
        births = [member for record in records for member in record['data']['birth_members']]
        self.assertEqual(len(births), 16)
        self.assertTrue(any(member['genome']['parent_ids'] for member in births))
        self.assertTrue(any(record['data']['retired_accounts'] for record in records))
        self.assertTrue(any(record['data']['closed_positions'] for record in records))
        self.assertTrue(any(record['data']['selection'] is not None for record in records))

    def test_summary_preserves_tagged_state_and_original_record(self):
        from vonneumann.research.numeric_wire import encode
        tagged = json.loads(encode(self.final)); summary = self.summary(); projection = summary['projection']
        for key in ('status', 'reserve', 'accounts', 'positions'):
            self.assertEqual(projection[key], tagged[key])
        self.assertEqual(projection['members'], tagged['engine']['members'])
        self.assertEqual(projection['generation'], tagged['engine']['generation'])
        self.assertEqual(projection['search_epoch'], tagged['engine']['lifecycle']['search_epoch'])
        self.assertEqual(projection['last_quote'], tagged['source']['last_quote'])
        self.assertEqual(summary['record']['entry_sha256'], self.head)
        self.assertEqual(summary['record']['candidate_sha256'], self.entries[-1].to_dict()['candidate_sha256'])

    def test_directory_and_explicit_old_cutoff_are_independent_of_current_process(self):
        directory = self.directory(); self.assertEqual([row['run_id'] for row in directory['records']], [self.run_id])
        old = self.summary(through=1, digest=self.entries[0].sha256)
        self.assertFalse(old['is_current_head']); self.assertEqual(old['through_sequence'], '1')
        page = self.page(through=1, digest=self.entries[0].sha256)
        self.assertFalse(page['has_more']); self.assertEqual(len(page['records']), 1)
        self.assertEqual(self.directory(owner=OTHER)['records'], [])

    def test_other_owner_missing_identity_anon_service_role_and_raw_tables_are_denied(self):
        for name, args in [('summary', (self.run_id,)), ('history', (self.run_id, self.sequence, self.head))]:
            self.assertNotEqual(self.owner_query(self.query(name, *args), owner=OTHER, check=False).returncode, 0)
        for role in ('anon', 'service_role'):
            for name, args in [('directory', ()), ('summary', (self.run_id,)), ('history', (self.run_id, self.sequence, self.head))]:
                self.assertNotEqual(self.owner_query(self.query(name, *args), role=role, check=False).returncode, 0)
        self.assertNotEqual(self.owner_query(self.query('directory'), owner='', check=False).returncode, 0)
        for role in ('authenticated', 'anon', 'service_role'):
            for table in ('runs', 'entries', 'sources', 'artifacts', 'bindings', 'controls', 'rejections'):
                self.assertNotEqual(self.owner_query('SELECT * FROM vn_paper_v6.'+table+';', role=role, check=False).returncode, 0)
            self.assertNotEqual(self.owner_query("SELECT vn_read._paper_v6_archive_tags('{}'::jsonb,0);", role=role, check=False).returncode, 0)
            self.assertNotEqual(self.owner_query("SELECT vn_paper_v6.rpc('head','{}'::jsonb);", role=role, check=False).returncode, 0)

    def test_page_bounds_cutoff_hash_and_single_record_overflow_refuse(self):
        calls = [self.query('directory', None, None, rows, size) for rows,size in ((None,65536),(0,65536),(101,65536),(25,None),(25,511),(25,262145))]
        calls += [self.query('history', self.run_id, self.sequence, self.head, after, rows, size)
            for after,rows,size in ((None,25,65536),(-1,25,65536),(self.sequence+1,25,65536),(0,0,65536),(0,101,65536),(0,25,511),(0,25,262145))]
        calls += [self.query('summary', self.run_id, 1, '0'*64), self.query('summary', self.run_id, None, self.head),
            self.query('summary', self.run_id, self.sequence+1, self.head), self.query('summary', self.run_id, -1, None),
            self.query('summary', self.run_id, 1, None), self.query('summary', self.run_id, 0, self.head),
            self.query('summary', self.run_id, None, None, 512), self.query('history', self.run_id, self.sequence, self.head, 0, 25, 512)]
        for call in calls:
            with self.subTest(call=call[:110]):
                self.assertNotEqual(self.owner_query(call, check=False).returncode, 0)

    def test_byte_short_pages_make_positive_progress_and_empty_tail_is_complete(self):
        first = self.page(rows=1)
        # Native jsonb spaces differ from Python; a narrow allowance fits one
        # complete record but not two and includes the entire response envelope.
        size = int(self.db.scalar('SET request.jwt.claim.sub='+literal(self.owner)+'; SELECT octet_length(('+self.query('history', self.run_id, self.sequence, self.head, 0, 1, 262144).removeprefix('SELECT ').removesuffix(';')+')::text);'))+16
        page = self.page(rows=25, size=size)
        self.assertEqual(page['records'], first['records']); self.assertEqual(page['next_sequence'], '1'); self.assertTrue(page['has_more'])
        tail = self.page(after=self.sequence); self.assertEqual(tail['records'], []); self.assertFalse(tail['has_more'])
        self.assertEqual(tail['next_sequence'], str(self.sequence))

    def mutation_refused(self, source, *, call=None, diagnostic=None):
        source = 'BEGIN; SET LOCAL request.jwt.claim.sub='+literal(self.owner)+'; '+source+' '+(call or self.query('history', self.run_id, self.sequence, self.head))+' ROLLBACK;'
        result = self.db.sql(source, check=False, timeout=20)
        self.assertNotEqual(result.returncode, 0)
        if diagnostic:
            self.assertIn(diagnostic, result.stderr)

    def test_missing_sequence_changed_wire_hash_or_predecessor_cannot_publish_partial_page(self):
        self.mutation_refused(f'DELETE FROM vn_paper_v6.entries WHERE sequence=2;', diagnostic='paper_archive_history_gap')
        self.mutation_refused("UPDATE vn_paper_v6.entries SET wire=wire||decode('20','hex') WHERE sequence=2;", diagnostic='paper_archive_original_refused')
        envelope = self.entries[1].to_dict(); envelope['previous_sha256'] = 'f'*64
        self.replace_entry_refused(envelope, diagnostic='paper_archive_history_gap')

    def replace_entry_refused(self, envelope, *, diagnostic='paper_archive_original_refused'):
        raw = canonical(envelope); digest = hashlib.sha256(raw).hexdigest(); sequence = int(envelope['sequence'])
        source = f"UPDATE vn_paper_v6.entries SET wire=decode('{base64.b64encode(raw).decode()}','base64'),sha256='{digest}' WHERE sequence={sequence};"
        # Select one modified record with its unchanged predecessor. Following
        # rows never enter a returned page, even when a later chain would differ.
        call = self.query('history', self.run_id, sequence, digest, sequence-1, 1, 262144)
        self.mutation_refused(source, call=call, diagnostic=diagnostic)

    def test_untagged_unknown_noncanonical_numeric_and_duplicate_json_are_refused(self):
        for changed in (1, {'$integer':'01'}, {'$integer':'-0'}, {'$integer':str(2**256)},
                        {'$integer':'1','extra':True}, {'$float64':'nan'}, {'$float64':'0x1.0p+0'},
                        {'$float64':'0x1.0000000000000p+1024'}, {'$float64':'0x0.0000000000000p-1022'}):
            envelope = self.entries[0].to_dict(); candidate = json.loads(envelope['candidate_wire'])
            candidate['history']['revision'] = changed; envelope['candidate_wire'] = canonical(candidate).decode()
            envelope['candidate_sha256'] = hashlib.sha256(envelope['candidate_wire'].encode()).hexdigest()
            with self.subTest(changed=changed):
                self.replace_entry_refused(envelope)
        envelope = self.entries[0].to_dict(); wire = envelope['candidate_wire']
        wire = '{"format":"duplicate",'+wire[1:]; envelope['candidate_wire'] = wire
        envelope['candidate_sha256'] = hashlib.sha256(wire.encode()).hexdigest(); self.replace_entry_refused(envelope)

    def test_zero_head_discovery_and_summary_have_no_invented_state(self):
        source = f"BEGIN; INSERT INTO vn_paper_v6.runs(owner_id,run_id) VALUES({literal(self.owner)},{literal(EMPTY)}); SET LOCAL request.jwt.claim.sub={literal(self.owner)}; "
        result = json.loads(self.db.scalar(source+self.query('summary', EMPTY)+' ROLLBACK;'))
        self.assertEqual(result['through_sequence'], '0'); self.assertIsNone(result['through_sha256'])
        self.assertIsNone(result['record']); self.assertIsNone(result['projection'])

    def test_directory_cursors_bound_rows_bytes_and_other_owner_records(self):
        source = f"BEGIN; INSERT INTO vn_paper_v6.runs(owner_id,run_id) VALUES({literal(self.owner)},{literal(EMPTY)}),({literal(OTHER)},{literal(OTHER)}); SET LOCAL request.jwt.claim.sub={literal(self.owner)}; "
        first = json.loads(self.db.scalar(source+self.query('directory', None, None, 1, 262144)+' ROLLBACK;'))
        self.assertTrue(first['has_more']); self.assertEqual(first['records'][0]['run_id'], self.run_id)
        second = json.loads(self.db.scalar(source+self.query('directory', self.run_id, first['through_run_id'], 1, 262144)+' ROLLBACK;'))
        self.assertFalse(second['has_more']); self.assertEqual([row['run_id'] for row in second['records']], [EMPTY])

    def test_unknown_forward_protocol_is_refused_instead_of_relabelled(self):
        source = "ALTER TABLE vn_paper_v6.runs DROP CONSTRAINT runs_protocol_version_check; UPDATE vn_paper_v6.runs SET protocol_version=19;"
        for call in (self.query('directory'), self.query('summary', self.run_id),
                     self.query('history', self.run_id, self.sequence, self.head)):
            self.mutation_refused(source, call=call, diagnostic='paper_archive_protocol_refused')

    def test_complete_envelope_byte_limit_includes_empty_and_last_pages(self):
        def native_size(call):
            return int(self.db.scalar('SET request.jwt.claim.sub='+literal(self.owner)+'; SELECT octet_length(('
                +call.removeprefix('SELECT ').removesuffix(';')+')::text);'))
        for after, through, digest in ((0, 1, self.entries[0].sha256), (self.sequence, self.sequence, self.head)):
            call = self.query('history', self.run_id, through, digest, after, 1, 262144)
            size = native_size(call)
            # A compact empty envelope can be smaller than the minimum admitted
            # budget. Test its real 512-byte minimum rather than inventing an
            # unsupported sub-minimum request to exercise the final guard.
            budget = max(512, size)
            exact = self.owner_query(self.query('history', self.run_id, through, digest, after, 1, budget))
            self.assertFalse(exact['has_more'])
            self.assertEqual(native_size(self.query('history', self.run_id, through, digest, after, 1, budget)), size)
            self.assertLessEqual(size, budget)
            refused = self.owner_query(self.query('history', self.run_id, through, digest, after, 1, budget-1), check=False)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn('paper_archive_record_exceeds_page' if size>=512 else 'paper_archive_page_refused', refused.stderr)

    def test_hostile_default_function_grants_force_atomic_migration_refusal(self):
        self.assertEqual(self.hostile_regressions['defaults'], ['global', 'schema', 'schema-grant-option'])

    def test_hostile_schema_create_or_owner_cannot_install_archive(self):
        self.assertEqual(self.hostile_regressions['schema'], ['authenticated-create', 'public-create',
            'other-role-create', 'inherited-owner-create', 'wrong-schema-owner'])

    def test_defaulted_helper_and_entrypoint_overloads_cannot_install_archive(self):
        self.assertEqual(self.hostile_regressions['names'], ['defaulted-helper-overload', 'entrypoint-overload'])


class ManagedProspectiveArchiveV6Tests(unittest.TestCase):
    """Actual managed login installation; zero economic head, real control originals.

    The separate owned fixture administrator exists before initdb's OID-10
    bootstrap role is renamed. Successful migrations connect as the new,
    genuinely NOSUPERUSER postgres login; an admin SET ROLE is refused below.
    """
    ADMIN = 'paper_archive_fixture_admin'
    WRITER = 'vn_paper_'+'d'*32
    FUNCTIONS = (
        '_paper_v6_archive_tags(jsonb,integer)', '_paper_v6_archive_unique(json,integer)',
        '_paper_v6_archive_candidate(bytea,uuid,uuid,uuid,bigint,text)',
        '_paper_v6_archive_boundary(uuid,bigint,text)', 'paper_v6_directory(uuid,uuid,integer,integer)',
        'paper_v6_summary(uuid,bigint,text,integer)', 'paper_v6_history(uuid,bigint,text,bigint,integer,integer)',
    )

    @classmethod
    def setUpClass(cls):
        if os.environ.get(harness.OPT_IN) != '1':
            raise unittest.SkipTest('Explicit isolated PostgreSQL opt-in required')
        cls.db = harness.IsolatedPostgres(); cls.addClassCleanup(cls.db.close); cls.db.start()
        cls.db.sql('CREATE ROLE '+cls.ADMIN+' LOGIN SUPERUSER;')
        cls.db.sql("ALTER ROLE postgres RENAME TO paper_archive_fixture_bootstrap; "
            "CREATE ROLE postgres LOGIN NOSUPERUSER CREATEDB CREATEROLE INHERIT REPLICATION BYPASSRLS; "
            "GRANT CREATE ON DATABASE postgres TO postgres; "
            "GRANT USAGE ON SCHEMA auth TO postgres; GRANT REFERENCES(id) ON auth.users TO postgres; "
            "GRANT EXECUTE ON FUNCTION auth.uid() TO postgres; "
            "GRANT vn_contract_owner TO postgres WITH ADMIN FALSE, INHERIT FALSE, SET TRUE;",
            role=cls.ADMIN)
        for filename in ('20261117010000_vonneumann_paper_v6.sql',
                         '20261118010000_vonneumann_paper_v6_search_path.sql',
                         '20261130010000_vonneumann_paper_v6_closing.sql'):
            cls.db.sql((MIGRATIONS/filename).read_text(), timeout=30)
        cls.db.sql('CREATE SCHEMA vn_read AUTHORIZATION vn_contract_owner; '
            'SET ROLE vn_contract_owner; REVOKE ALL ON SCHEMA vn_read FROM PUBLIC,anon,service_role; '
            'GRANT USAGE ON SCHEMA vn_read TO authenticated; GRANT USAGE ON SCHEMA vn_read TO postgres; '
            'RESET ROLE; CREATE ROLE paper_archive_managed_acl_probe NOLOGIN NOINHERIT;', role=cls.ADMIN)
        cls.owner, cls.run_id = str(uuid4()), str(uuid4())
        cls.db.sql('INSERT INTO auth.users VALUES('+literal(cls.owner)+');', role=cls.ADMIN)
        cls.db.sql(f"CREATE ROLE {cls.WRITER} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE "
            "NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 2 VALID UNTIL '2099-01-01'; "
            f"GRANT USAGE ON SCHEMA vn_paper_v6 TO {cls.WRITER}; "
            f"GRANT EXECUTE ON FUNCTION vn_paper_v6.rpc(text,jsonb) TO {cls.WRITER}; "
            f"INSERT INTO vn_paper_v6.bindings VALUES('{cls.WRITER}',{literal(cls.owner)},{literal(cls.run_id)},'2099-01-01');")
        for action in ('start', 'stop'):
            body = {'owner_id': cls.owner, 'run_id': cls.run_id, 'protocol': 18,
                    'request_id': str(uuid4()), 'action': action}
            cls.db.sql("SELECT vn_paper_v6.rpc('control',"+literal(json.dumps(body))+'::jsonb);', role=cls.WRITER)
        cls.db.sql(f"ALTER ROLE {cls.WRITER} NOLOGIN VALID UNTIL '2000-01-01'; "
            f"UPDATE vn_paper_v6.bindings SET expires_at='2000-01-01' WHERE login='{cls.WRITER}';")
        cls.baseline_native = cls.native_snapshot()
        cls.baseline_schema = cls.schema_snapshot()
        cls.baseline_roles = cls.role_snapshot()
        cls.baseline_catalogue = cls.read_catalogue()

    @classmethod
    def native_snapshot(cls):
        return ProspectiveArchiveV6Tests.snapshot.__func__(cls)

    @classmethod
    def read_catalogue(cls):
        return ProspectiveArchiveV6Tests.read_catalogue.__func__(cls)

    @classmethod
    def schema_snapshot(cls):
        return cls.db.scalar("SELECT jsonb_build_object('oid',oid,'owner',nspowner,'acl',nspacl::text,"
            "'usage',has_schema_privilege('postgres',oid,'USAGE'),'create',has_schema_privilege('postgres',oid,'CREATE')) "
            "FROM pg_namespace WHERE nspname='vn_read';")

    @classmethod
    def role_snapshot(cls):
        return cls.db.scalar("SELECT jsonb_build_object('roles',(SELECT jsonb_agg(to_jsonb(r) ORDER BY oid) "
            "FROM pg_roles r WHERE rolname IN('postgres','vn_contract_owner',"+literal(cls.WRITER)+")),"
            "'memberships',(SELECT jsonb_agg(to_jsonb(m) ORDER BY oid) FROM pg_auth_members m "
            "WHERE roleid='vn_contract_owner'::regrole OR member='postgres'::regrole));")

    def assert_baseline(self):
        self.assertEqual(self.native_snapshot(), self.baseline_native, 'Native originals, accounting, OIDs or ACLs changed')
        self.assertEqual(self.schema_snapshot(), self.baseline_schema, 'Managed schema ACL was not exactly restored')
        self.assertEqual(self.role_snapshot(), self.baseline_roles, 'Installer, owner, writer or membership authority changed')

    def setUp(self):
        self.addCleanup(self.clean_archive_surface)
        self.assert_baseline()
        self.assertEqual(self.read_catalogue(), self.baseline_catalogue)
        schema = json.loads(self.schema_snapshot())
        self.assertTrue(schema['usage']); self.assertFalse(schema['create'])
        self.assertEqual(self.db.scalar("SELECT NOT rolsuper AND NOT pg_has_role('postgres','vn_contract_owner','USAGE') "
            "AND pg_has_role('postgres','vn_contract_owner','MEMBER') AND pg_has_role('postgres','vn_contract_owner','SET') "
            "FROM pg_roles WHERE rolname=current_user;"), 't')

    def tearDown(self):
        self.assert_baseline()

    def clean_archive_surface(self):
        # Exact fixture-only objects/authority, never a shared database or Docker cleanup.
        self.db.sql(''.join('DROP FUNCTION IF EXISTS vn_read.'+signature+';' for signature in reversed(self.FUNCTIONS))+
            'ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA vn_read REVOKE ALL ON FUNCTIONS FROM paper_archive_managed_acl_probe; '
            'GRANT vn_contract_owner TO postgres WITH ADMIN FALSE, INHERIT FALSE, SET TRUE; '
            'SET ROLE vn_contract_owner; REVOKE CREATE ON SCHEMA vn_read FROM postgres; '
            'GRANT USAGE ON SCHEMA vn_read TO postgres; RESET ROLE;', role=self.ADMIN, timeout=20)
        self.assertEqual(self.read_catalogue(), self.baseline_catalogue)
        self.assert_baseline()

    def test_managed_install_owner_reads_and_revoke_rollback_preserve_exact_authority(self):
        # Reproduce the missing CREATE capability independently of the corrected migration.
        denied = self.db.sql('BEGIN; CREATE FUNCTION vn_read.managed_direct_create_probe() '
            'RETURNS integer LANGUAGE sql AS $$ SELECT 1 $$; ROLLBACK;', check=False)
        self.assertNotEqual(denied.returncode, 0); self.assertIn('42501', denied.stderr)
        self.assertIn('permission denied for schema vn_read', denied.stderr)
        self.assertEqual(self.read_catalogue(), self.baseline_catalogue)
        self.db.sql(ARCHIVE.read_text(), timeout=30)
        self.assert_baseline()
        result = json.loads(self.db.scalar('SET request.jwt.claim.sub='+literal(self.owner)+'; BEGIN READ ONLY; '
            "SELECT jsonb_build_object('directory',vn_read.paper_v6_directory(),'summary',vn_read.paper_v6_summary("
            +literal(self.run_id)+"),'history',vn_read.paper_v6_history("+literal(self.run_id)+',0,NULL)); COMMIT;',
            role='authenticated'))
        self.assertEqual([row['run_id'] for row in result['directory']['records']], [self.run_id])
        for name in ('summary', 'history'):
            self.assertEqual(result[name]['owner_id'], self.owner)
            self.assertEqual(result[name]['through_sequence'], '0')
            self.assertIsNone(result[name]['through_sha256'])
        self.assertIsNone(result['summary']['projection']); self.assertIsNone(result['summary']['record'])
        self.assertEqual(result['history']['records'], []); self.assertFalse(result['history']['has_more'])
        self.assertEqual(self.db.scalar("SELECT vn_read._paper_v6_archive_tags('{\"$integer\":\"1\"}'::jsonb);"), '1')
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.controls;'), '2')
        self.db.sql((RESEARCH/'rollback.sql').read_text(), timeout=20)
        refused = self.db.sql('SET request.jwt.claim.sub='+literal(self.owner)+'; SELECT vn_read.paper_v6_summary('
            +literal(self.run_id)+');', role='authenticated', check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assert_baseline()

    def test_managed_post_create_refusal_rolls_back_functions_and_temporary_grant(self):
        self.db.sql('ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA vn_read '
            'GRANT EXECUTE ON FUNCTIONS TO paper_archive_managed_acl_probe;')
        before = self.read_catalogue()
        refused = self.db.sql(ARCHIVE.read_text(), check=False, timeout=30)
        self.assertNotEqual(refused.returncode, 0)
        # Reaching the final function ACL guard proves CREATE was available
        # during this transaction, while both the new DDL and grant now vanish.
        self.assertIn('paper_archive_acl_postcondition_refused', refused.stderr)
        self.assertEqual(self.read_catalogue(), before)
        self.assert_baseline()

    def test_managed_preflight_refuses_missing_usage_set_or_session_without_catalogue_changes(self):
        for name, prepare, restore in (
            ('schema-usage', 'SET ROLE vn_contract_owner; REVOKE USAGE ON SCHEMA vn_read FROM postgres; RESET ROLE;',
             'SET ROLE vn_contract_owner; GRANT USAGE ON SCHEMA vn_read TO postgres; RESET ROLE;'),
            ('owner-set', 'GRANT vn_contract_owner TO postgres WITH SET FALSE;',
             'GRANT vn_contract_owner TO postgres WITH SET TRUE;'),
        ):
            with self.subTest(missing=name):
                self.db.sql(prepare, role=self.ADMIN)
                try:
                    catalogue, native, roles = self.read_catalogue(), self.native_snapshot(), self.role_snapshot()
                    refused = self.db.sql(ARCHIVE.read_text(), check=False, timeout=30)
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertIn('paper_archive_schema_authority_refused', refused.stderr)
                    self.assertEqual(self.read_catalogue(), catalogue)
                    self.assertEqual(self.native_snapshot(), native)
                    self.assertEqual(self.role_snapshot(), roles)
                finally:
                    self.db.sql(restore, role=self.ADMIN)
                self.assert_baseline()
        with self.subTest(missing='postgres-session'):
            identity = json.loads(self.db.scalar("SET ROLE postgres; SELECT jsonb_build_object("
                "'current',current_user,'session',session_user);", role=self.ADMIN))
            self.assertEqual(identity, {'current': 'postgres', 'session': self.ADMIN})
            catalogue, native, roles = self.read_catalogue(), self.native_snapshot(), self.role_snapshot()
            refused = self.db.sql('SET ROLE postgres; '+ARCHIVE.read_text(), role=self.ADMIN, check=False, timeout=30)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn('paper_archive_original_mismatch', refused.stderr)
            self.assertEqual(self.read_catalogue(), catalogue)
            self.assertEqual(self.native_snapshot(), native)
            self.assertEqual(self.role_snapshot(), roles)
            self.assert_baseline()


if __name__ == '__main__':
    unittest.main(verbosity=2)
