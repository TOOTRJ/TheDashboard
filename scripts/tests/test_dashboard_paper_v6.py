"""Original operation retention and bounded exact-target production installer."""
import base64
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('dashboard_paper_operator_tests', ROOT / 'scripts/dashboard-paper-v6.py')
operator = importlib.util.module_from_spec(spec); spec.loader.exec_module(operator)


class PaperOperatorTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name).resolve()
        for name, value in (('ROOT', ROOT), ('MIGRATION', ROOT/'supabase/migrations/20261117010000_vonneumann_paper_v6.sql'),
                            ('HARDENING', ROOT/'supabase/migrations/20261118010000_vonneumann_paper_v6_search_path.sql'),
                            ('HARDENING_STATE', self.folder/'search-path-hardening-original.json'),
                            ('CLOSING', ROOT/'supabase/migrations/20261130010000_vonneumann_paper_v6_closing.sql'),
                            ('CLOSING_STATE', self.folder/'closing-original.json'),
                            ('DIRECTORY', self.folder), ('SCHEMA_STATE', self.folder/'schema-original.json'),
                            ('CREDENTIAL_STATE', self.folder/'credentials-original.json'),
                            ('BUNDLE_ROOT', self.folder/'bundles'), ('SELECTED_BUNDLE', None)):
            replacement = patch.object(operator, name, value); replacement.start()
            self.addCleanup(replacement.stop)
        # Only git's ignore lookup is mocked; private ownership/mode/no-follow
        # and exclusive-create checks execute against real temporary files.
        ignore = patch.object(operator.subprocess, 'run', return_value=type('Ignored', (), {'returncode': 0})())
        ignore.start(); self.addCleanup(ignore.stop)

    def test_prepared_source_is_private_original_and_cannot_be_replaced(self):
        first = operator.prepare()
        self.assertEqual(stat.S_IMODE(operator.SCHEMA_STATE.stat().st_mode), 0o600)
        with self.assertRaises(FileExistsError):
            operator.prepare()
        self.assertEqual(operator._read(operator.SCHEMA_STATE), first)

    def test_install_records_original_source_inside_same_transaction_and_bound(self):
        source, digest = operator._source()
        sql = operator.schema_install_sql(source)
        self.assertEqual(sql.count('\nCOMMIT;'), 1)
        self.assertIn(base64.b64encode(source.encode()).decode(), sql)
        self.assertIn("VALUES('20261117010000','vonneumann_paper_v6'", sql)
        forward, forward_digest = operator._hardening_source()
        self.assertIn(base64.b64encode(forward.encode()).decode(), sql)
        self.assertIn("VALUES('20261118010000','vonneumann_paper_v6_search_path'", sql)
        self.assertIn('SET search_path = pg_catalog, pg_temp;', sql)
        self.assertEqual(digest, operator.BASE_SHA256)
        body = {'query': sql, 'parameters': [], 'read_only': False}
        self.assertLessEqual(len(json.dumps(body).encode()), operator.MAX_BODY)

    def test_hardening_unknown_reply_reconciles_once_and_preserves_original_base_and_credentials(self):
        operator.prepare()
        operator._write(operator.CREDENTIAL_STATE, {'synthetic': 'original credential record untouched'})
        before_base = operator.SCHEMA_STATE.read_bytes()
        before_credentials = operator.CREDENTIAL_STATE.read_bytes()
        prepared = operator.prepare_hardening()
        class Client:
            writes = 0
            def verify(self): pass
            def query(self, sql, parameters, *, read_only):
                self.writes += 1
                raise TimeoutError()
        client = Client()
        receipt = {'version': prepared['version'], 'sha256': prepared['sha256']}
        with patch.object(operator, 'preflight_hardening'), patch.object(operator, 'verify_hardening', return_value=receipt) as readback:
            self.assertEqual(operator.apply_hardening(client), receipt)
            readback.assert_called_once()
        self.assertEqual(client.writes, 1)
        self.assertEqual(operator._read(operator.HARDENING_STATE)['state'], 'installed_verified')
        self.assertEqual(operator.SCHEMA_STATE.read_bytes(), before_base)
        self.assertEqual(operator.CREDENTIAL_STATE.read_bytes(), before_credentials)
        with self.assertRaises(operator.Refused): operator.apply_hardening(client)
        self.assertEqual(client.writes, 1)

    def test_missing_hardening_receipt_leaves_original_uncertain_and_never_retries(self):
        operator.prepare_hardening()
        class Client:
            writes = 0
            def verify(self): pass
            def query(self, *args, **kwargs):
                self.writes += 1
                raise TimeoutError()
        client = Client()
        with patch.object(operator, 'preflight_hardening'), patch.object(operator, 'verify_hardening', side_effect=operator.Refused('not observed')):
            with self.assertRaises(operator.Refused): operator.apply_hardening(client)
        self.assertEqual(operator._read(operator.HARDENING_STATE)['state'], 'submitted_or_uncertain')
        with self.assertRaises(operator.Refused): operator.apply_hardening(client)
        self.assertEqual(client.writes, 1)

    def test_secure_schema_requires_exact_forward_history_receipt(self):
        base = {'name': operator.NAME, 'one_source': True, 'sha256': operator.BASE_SHA256}
        checks = {'tables': operator.TABLES, 'owned_rls': True, 'client_restricted': True,
            'rpc_exact': True, 'client_rpc': True, 'no_client_tables': True,
            'no_api_access': True, 'no_public_schema': True, 'no_public_rpc': True}
        client = type('Client', (), {'verify': lambda self: None,
            'postgrest': lambda self: {'db_schema': 'public,graphql_public'}})()
        with patch.object(operator, '_one', side_effect=[base, checks, {'name': 'wrong'}]) as query:
            with self.assertRaises(operator.Refused):
                operator.verify_schema(client, {'sha256': operator.BASE_SHA256})
            self.assertIn("p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']", query.call_args_list[1].args[1])
            self.assertNotIn("OR p.proconfig=ARRAY['search_path=pg_catalog']", query.call_args_list[1].args[1])

    def test_closing_single_original_install_stays_inside_unchanged_management_bound(self):
        source,digest=operator._closing_source()
        sql=operator.closing_install_sql(source)
        self.assertEqual(sql.count(base64.b64encode(source.encode()).decode()),1)
        self.assertIn('EXECUTE body;',sql)
        self.assertIn('ARRAY[original]',sql)
        self.assertLessEqual(len(json.dumps({'query':sql,'parameters':[],'read_only':False}).encode()),operator.MAX_BODY)
        self.assertLessEqual(len(sql.encode()),65536)
        self.assertEqual(operator._source()[1],operator.BASE_SHA256)

    def test_source_readers_use_all_three_migrations_in_relocated_fixture_checkout(self):
        relocated = self.folder / 'relocated-checkout'
        migrations = relocated / 'supabase/migrations'
        migrations.mkdir(parents=True)
        originals = (operator.MIGRATION, operator.HARDENING, operator.CLOSING)
        copies = tuple(migrations / source.name for source in originals)
        expected = tuple(source.read_bytes() for source in originals)
        for target, raw in zip(copies, expected):
            target.write_bytes(raw)
        original_read = Path.read_bytes
        reads = []

        def relocated_read(path):
            self.assertIn(path, copies, 'Source reader used a machine-specific checkout')
            reads.append(path)
            return original_read(path)

        with patch.object(operator, 'ROOT', relocated), \
                patch.object(operator, 'MIGRATION', copies[0]), \
                patch.object(operator, 'HARDENING', copies[1]), \
                patch.object(operator, 'CLOSING', copies[2]), \
                patch.object(Path, 'read_bytes', relocated_read):
            sources = (operator._source()[0], operator._hardening_source()[0], operator._closing_source()[0])
            self.assertEqual(tuple(source.encode() for source in sources), expected)
            self.assertIn(base64.b64encode(expected[2]).decode(), operator.closing_install_sql(sources[2]))
        self.assertEqual(set(reads), set(copies))

    def test_closing_unknown_reply_reconciles_one_original_without_retry(self):
        record=operator.prepare_closing()
        client=type('Client',(),{'verify':lambda _:None,'query':lambda *args,**kwargs:(_ for _ in ()).throw(TimeoutError())})()
        gate={'rpc_oid':12345,'rpc_acl_sha256':'a'*64}
        receipt={'version':record['version'],'sha256':record['sha256'],'protocol':18}
        with patch.object(operator,'preflight_closing',return_value=gate),\
            patch.object(operator,'verify_closing',return_value=receipt),patch.object(operator,'_query',side_effect=TimeoutError()) as write:
            self.assertEqual(operator.apply_closing(client),receipt)
            self.assertEqual(write.call_count,1)
            with self.assertRaises(operator.Refused):operator.apply_closing(client)
            self.assertEqual(write.call_count,1)
        original=operator._original_closing()
        self.assertEqual(original['state'],'installed_verified')
        self.assertEqual(original['rpc_oid'],12345)
        self.assertIs(original['acl_preserved_at_install'],True)

    def test_unobserved_closing_outcome_stays_uncertain_and_cannot_be_reapplied(self):
        operator.prepare_closing()
        client=type('Client',(),{'verify':lambda _:None})()
        with patch.object(operator,'preflight_closing',return_value={'rpc_oid':12345,'rpc_acl_sha256':'a'*64}),\
            patch.object(operator,'verify_closing',side_effect=operator.Refused('original_not_observed')),\
            patch.object(operator,'_query',side_effect=TimeoutError()) as write:
            with self.assertRaises(operator.Refused):operator.apply_closing(client)
            self.assertEqual(operator._original_closing()['state'],'submitted_or_uncertain')
            with self.assertRaises(operator.Refused):operator.apply_closing(client)
            self.assertEqual(write.call_count,1)

    def test_closing_install_acl_proof_is_required_but_later_scoped_grants_are_permitted(self):
        prepared=operator.prepare_closing()
        record={**prepared,'state':'submitted_or_uncertain','rpc_oid':12345,'rpc_acl_sha256':'a'*64}
        receipt={'version':record['version'],'sha256':record['sha256'],'protocol':18}
        client=object()
        with patch.object(operator,'verify_schema',return_value={'closing':receipt}) as secure,\
            patch.object(operator,'_one',return_value={'rpc_oid':12345,'rpc_acl_sha256':'b'*64}):
            with self.assertRaises(operator.Refused):operator.verify_closing(client,record)
            installed={**record,'state':'installed_verified','acl_preserved_at_install':True}
            self.assertEqual(operator.verify_closing(client,installed),receipt)
            secure.assert_called_with(client)
            with self.assertRaises(operator.Refused):operator.verify_closing(client,{**installed,'acl_preserved_at_install':False})
        with patch.object(operator,'verify_schema',return_value={'closing':receipt}),\
            patch.object(operator,'_one',return_value={'rpc_oid':12346,'rpc_acl_sha256':'a'*64}):
            with self.assertRaises(operator.Refused):operator.verify_closing(client,{**record,'state':'installed_verified','acl_preserved_at_install':True})

    def test_uncertain_schema_reply_uses_original_readback_without_write_retry(self):
        operator.prepare()
        class Client:
            writes, verified = 0, 0
            def verify(self): self.verified += 1
            def query(self, sql, parameters, *, read_only):
                self.writes += 1
                if read_only: raise AssertionError('Expected one installation attempt only')
                raise TimeoutError()
        client = Client()
        with patch.object(operator, 'preflight'), patch.object(operator, 'verify_schema', return_value={'verified': True}) as readback:
            self.assertEqual(operator.apply_schema(client), {'verified': True})
            self.assertEqual(client.writes, 1)
            self.assertEqual(client.verified, 1)
            readback.assert_called_once()
        self.assertEqual(operator._read(operator.SCHEMA_STATE)['state'], 'installed_verified')
        with self.assertRaises(operator.Refused):
            operator.apply_schema(client)
        self.assertEqual(client.writes, 1)

    def test_unobserved_schema_outcome_stays_uncertain_and_blocks_retry(self):
        operator.prepare()
        class Client:
            def verify(self): pass
            def query(self, *args, **kwargs): raise TimeoutError()
        with patch.object(operator, 'preflight'), patch.object(operator, 'verify_schema', side_effect=operator.Refused('not observed')):
            with self.assertRaises(operator.Refused): operator.apply_schema(Client())
        self.assertEqual(operator._read(operator.SCHEMA_STATE)['state'], 'submitted_or_uncertain')
        with self.assertRaises(operator.Refused): operator.apply_schema(Client())

    def test_credential_prepare_and_sql_keep_plaintext_local_and_exact_finite_scope(self):
        digest = operator._source()[1]
        operator.select_bundle('explicit-app-owner')
        owner = str(uuid4())
        with patch.object(operator, 'verify_schema', return_value={'sha256': digest}), patch.object(operator, 'verify_owner'):
            record = operator.prepare_credentials(object(), owner_id=owner, owner_email='app-owner@example.test')
        loaded = operator._credentials()
        self.assertEqual(loaded, record)
        self.assertEqual(stat.S_IMODE(operator.CREDENTIAL_STATE.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(operator.CREDENTIAL_STATE.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(operator.BUNDLE_ROOT.stat().st_mode), 0o700)
        sql = operator.credential_install_sql(record)
        self.assertNotIn(record['db_password'], sql)
        self.assertIn(record['scram_verifier'], sql)
        self.assertIn(record['db_login'], sql)
        self.assertIn('NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE', sql)
        self.assertIn(record['valid_until'], sql)
        self.assertNotIn('DROP ', sql)
        with patch.object(operator, 'verify_schema', return_value={'sha256': digest}), patch.object(operator, 'verify_owner'):
            with self.assertRaises(operator.Refused):
                operator.prepare_credentials(object(), owner_id=owner, owner_email='app-owner@example.test')

    def test_explicit_owner_check_has_no_git_identity_dependency_and_rejects_unconfirmed_email(self):
        owner = str(uuid4())
        client = type('Client', (), {'verify': lambda self: None})()
        good = {'exact_owner': True, 'explicit_email_matches': True, 'confirmed': True}
        with patch.object(operator, '_one', return_value=good) as query, patch.object(operator.subprocess, 'run', side_effect=AssertionError('Git identity must not be read')):
            operator.verify_owner(client, owner, 'APP-OWNER@example.test')
            self.assertEqual(query.call_args.args[2], (owner, 'app-owner@example.test'))
        for changes in ({'explicit_email_matches': False}, {'confirmed': False}, {'exact_owner': False}):
            with self.subTest(changes=changes), patch.object(operator, '_one', return_value={**good, **changes}):
                with self.assertRaises(operator.Refused): operator.verify_owner(client, owner, 'app-owner@example.test')

    def test_new_preparation_requires_bundle_and_issue_rechecks_retained_confirmed_owner(self):
        owner = str(uuid4()); email = 'independent-app-owner@example.test'
        with self.assertRaises(operator.Refused):
            operator.prepare_credentials(object(), owner_id=owner, owner_email=email)
        operator.select_bundle('new-owner')
        with patch.object(operator, 'verify_schema', return_value={'sha256': operator.BASE_SHA256}), patch.object(operator, 'verify_owner') as confirm:
            record = operator.prepare_credentials(object(), owner_id=owner, owner_email=email)
            confirm.assert_called_once_with(unittest.mock.ANY, owner, email)
        before = operator.CREDENTIAL_STATE.read_bytes()
        with patch.object(operator, 'verify_schema'), patch.object(operator, 'verify_owner', side_effect=operator.Refused('Auth owner changed')) as confirm, patch.object(operator, '_query') as mutation:
            with self.assertRaises(operator.Refused): operator.issue_credentials(object())
            confirm.assert_called_once_with(unittest.mock.ANY, record['owner_id'], record['owner_email'])
            mutation.assert_not_called()
        self.assertEqual(operator.CREDENTIAL_STATE.read_bytes(), before)

    def finite_fixture(self):
        operator.select_bundle('synthetic-finite')
        with patch.object(operator, 'verify_schema', return_value={'sha256': operator.BASE_SHA256}), patch.object(operator, 'verify_owner'):
            record = operator.prepare_credentials(object(), owner_id=str(uuid4()), owner_email='finite@example.test')
        record.update(role_oid=10203, state='issued_verified')
        operator._write(operator.CREDENTIAL_STATE, record, replace=True)
        expiry = datetime.fromisoformat(record['valid_until'])
        end = (expiry - datetime(1970, 1, 1, tzinfo=timezone.utc)) // timedelta(microseconds=1)
        row = dict(role_oid=10203, binding_exact=True, restricted=True, role_deadline=True, no_memberships=True,
                   direct_rpc=True, no_table_access=True, binding_deadline=True, can_login=True, binding_active=True,
                   unallocated=True, db_now_us=end-60000000000, expires_at_us=end)
        return record, row

    def test_finite_optional_readback_is_read_only_scoped_and_redacted(self):
        record, row = self.finite_fixture()
        client = Mock()
        client.query.return_value = [row]
        before = operator.CREDENTIAL_STATE.read_bytes()
        closing = {'protocol': 18, 'rpc_body_sha256': operator.FINITE_RPC_SHA256}
        with patch.object(operator, 'verify_closing', return_value=closing), patch.object(operator, 'verify_owner') as owner:
            result = operator.verify_finite_unallocated(client, owner_id=record['owner_id'], run_id=record['run_id'])
        owner.assert_called_once_with(client, record['owner_id'], record['owner_email'])
        client.verify.assert_called_once_with()
        client.query.assert_called_once()
        sql, params = client.query.call_args.args
        self.assertEqual(client.query.call_args.kwargs, {'read_only': True})
        self.assertEqual(params, (record['db_login'], record['owner_id'], record['run_id'], record['valid_until']))
        self.assertTrue(sql.startswith('SELECT '))
        self.assertNotIn('SELECT vn_paper_v6.rpc(', sql)
        self.assertIn('NOT EXISTS(SELECT 1 FROM vn_paper_v6.runs', sql)
        self.assertEqual(operator.CREDENTIAL_STATE.read_bytes(), before)
        for key in ('owner_id', 'owner_email', 'run_id', 'db_login', 'db_password', 'scram_verifier'):
            self.assertNotIn(record[key], json.dumps(result))
        self.assertIs(result['native_authentication_verified'], False)
        self.assertIs(result['start_authorized'], False)
        self.assertEqual(result['native_rpc_calls'], 0)

    def test_finite_readback_rejects_original_drift_renewal_and_unresolved_issue(self):
        record, row = self.finite_fixture()
        scope = dict(owner_id=record['owner_id'], run_id=record['run_id'])
        client = Mock()
        client.query.return_value = [row]
        with patch.object(operator, 'verify_closing') as schema:
            for key in scope:
                with self.subTest(key=key), self.assertRaises(operator.Refused):
                    operator.verify_finite_unallocated(client, **{**scope, key:str(uuid4())})
            for changes in ({'state':'submitted_or_uncertain'}, {'role_oid':True},
                            {'renewal_operation_id':str(uuid4())}, {'state':'closed_verified'}):
                operator._write(operator.CREDENTIAL_STATE, {**record, **changes}, replace=True)
                with self.subTest(changes=changes), self.assertRaises(operator.Refused):
                    operator.verify_finite_unallocated(client, **scope)
            operator._write(operator.CREDENTIAL_STATE, record, replace=True)
            (operator.CREDENTIAL_STATE.parent/'renewals').mkdir()
            with self.assertRaises(operator.Refused):
                operator.verify_finite_unallocated(client, **scope)
            schema.assert_not_called()
        client.query.assert_not_called()

    def test_finite_readback_refuses_existing_run_and_changed_role_or_deadlines(self):
        record, row = self.finite_fixture()
        client = Mock()
        scope = dict(owner_id=record['owner_id'], run_id=record['run_id'])
        with patch.object(operator, 'verify_closing') as schema, patch.object(operator, 'verify_owner'):
            schema.return_value = {'protocol':18, 'rpc_body_sha256':'0'*64}
            with self.assertRaises(operator.Refused):
                operator.verify_finite_unallocated(client, **scope)
            client.query.assert_not_called()
            schema.return_value['rpc_body_sha256'] = operator.FINITE_RPC_SHA256
            for changes in ({'unallocated':False}, {'unallocated':1}, {'binding_deadline':False},
                            {'role_deadline':False}, {'role_oid':10204}, {'binding_exact':False},
                            {'no_table_access':False}, {'binding_active':False}, {'can_login':False}):
                client.query.return_value = [{**row, **changes}]
                with self.subTest(changes=changes), self.assertRaises(operator.Refused):
                    operator.verify_finite_unallocated(client, **scope)

    def test_finite_exact_microsecond_bounds_and_utc_original(self):
        record, row = self.finite_fixture()
        end = row['expires_at_us']
        for seconds in (59580, 604800):
            result = operator.finite_window(record, dict(row, db_now_us=end-seconds*1000000))
            self.assertEqual(result['remaining_us'], seconds*1000000)
            self.assertEqual(result['minimum_us'], 59580000000)
        for bad in (end-59580000000+1, end-604800000000-1, end, end+1, True, float(end), None):
            with self.subTest(bad=bad), self.assertRaises(operator.Refused):
                operator.finite_window(record, dict(row, db_now_us=bad))
        for bad in (end-1, end+1, float(end), True):
            with self.subTest(bad=bad), self.assertRaises(operator.Refused):
                operator.finite_window(record, dict(row, expires_at_us=bad))
        for bad in (record['valid_until'].replace('+00:00',''), record['prepared_at']):
            with self.assertRaises(operator.Refused):
                operator.finite_window(dict(record, valid_until=bad), row)

    def test_finite_native_policy_rechecks_scope_fresh_clock_and_empty_controls(self):
        record, row = self.finite_fixture()
        head = dict(owner_id=record['owner_id'], run_id=record['run_id'], protocol=18,
                    rpc_body_sha256=operator.FINITE_RPC_SHA256, phase='open', rescue_ready=False,
                    bytes=512, accounted_bytes=512, normal_limit=1070596096, reserve_bytes=3145728,
                    sequence=0, expires_at_us=row['expires_at_us'], db_now_us=row['db_now_us'],
                    sha256=None, request_id=None, reason=None, closing_reason=None, frozen_sequence=None,
                    frozen_sha256=None, bundle_wire=None, bundle_sha256=None, rescue_sha256=None,
                    rescue_for_sequence=None, rescue_for_sha256=None)
        check = operator.finite_empty_head_window
        self.assertFalse(check(record, head, latest_control=None)['start_authorized'])
        for control in (False, {}, {'action':'start'}, {'action':'stop'}):
            with self.subTest(control=control), self.assertRaises(operator.Refused):
                check(record, head, latest_control=control)
        for key in head:
            with self.subTest(missing=key), self.assertRaises(operator.Refused):
                check(record, {k:v for k,v in head.items() if k != key}, latest_control=None)
        for change in ({'closed':True}, {'phase':'closing'}, {'run_id':str(uuid4())}, {'owner_id':str(uuid4())},
                       {'sequence':False}, {'bytes':512.0}, {'rescue_ready':0}, {'accounted_bytes':1024},
                       {'reserve_bytes':0}, {'rpc_body_sha256':'0'*64}, {'rescue_sha256':'0'*64},
                       {'db_now_us':row['expires_at_us'] - operator.FINITE_MINIMUM_US + 1}):
            with self.subTest(change=change), self.assertRaises(operator.Refused):
                check(record, dict(head, **change), latest_control=None)

    def test_finite_operator_cli_requires_exact_scope_and_cannot_fall_through(self):
        with patch.object(operator, '_management') as management, patch.object(operator, 'rollback') as rollback:
            for args in (['verify-finite-unallocated'], ['verify-finite-unallocated','--bundle','one'],
                         ['issue-credentials','--run-id',str(uuid4())]):
                with self.assertRaises(operator.Refused):
                    operator.main(args)
            management.assert_not_called()
            rollback.assert_not_called()

    def test_new_bundle_preserves_legacy_original_and_close_sql_uses_each_record_owner(self):
        operator.select_bundle('new-owner')
        new_owner = str(uuid4())
        with patch.object(operator, 'verify_schema', return_value={'sha256': operator.BASE_SHA256}), patch.object(operator, 'verify_owner'):
            new = operator.prepare_credentials(object(), owner_id=new_owner, owner_email='new-owner@example.test')
        new_path = operator.CREDENTIAL_STATE; new_bytes = new_path.read_bytes()
        old = {key: value for key, value in new.items() if key not in ('owner_selection', 'owner_email', 'bundle_name')}
        old.update(owner_id=operator.OWNER, role_oid=10001, state='issued_verified')
        operator.select_bundle(None); operator._write(operator.CREDENTIAL_STATE, old)
        old_path = operator.CREDENTIAL_STATE; old_bytes = old_path.read_bytes()
        self.assertEqual(operator._credentials(), old)
        self.assertIn(operator.OWNER, operator.credential_close_sql(old))
        self.assertNotIn(new_owner, operator.credential_close_sql(old))
        operator.select_bundle('new-owner'); new['role_oid'] = 10002
        self.assertEqual(operator._credentials()['owner_id'], new_owner)
        self.assertIn(new_owner, operator.credential_close_sql(new))
        self.assertNotIn(operator.OWNER, operator.credential_close_sql(new))
        self.assertEqual(old_path.read_bytes(), old_bytes)
        self.assertEqual(new_path.read_bytes(), new_bytes)
        self.assertEqual(operator.SCHEMA_STATE.parent, self.folder)
        self.assertEqual(operator.HARDENING_STATE.parent, self.folder)

    def test_bundle_traversal_symlink_and_nonprivate_root_are_refused(self):
        for name in ('../outside', '/absolute', '.', 'with/slash', 'with space', ''):
            with self.subTest(name=name), self.assertRaises(operator.Refused): operator.select_bundle(name)
        outside = self.folder/'outside'; outside.mkdir(mode=0o700)
        operator.BUNDLE_ROOT.symlink_to(outside, target_is_directory=True)
        operator.select_bundle('safe-name')
        with self.assertRaises(operator.Refused): operator._write(operator.CREDENTIAL_STATE, {'synthetic': True})
        self.assertEqual(list(outside.iterdir()), [])
        operator.BUNDLE_ROOT.unlink(); operator.BUNDLE_ROOT.mkdir(mode=0o755)
        with self.assertRaises(operator.Refused): operator._write(operator.CREDENTIAL_STATE, {'synthetic': True})

    def test_uncertain_explicit_owner_issuance_is_one_write_and_original_readback_only(self):
        operator.select_bundle('new-owner')
        with patch.object(operator, 'verify_schema', return_value={'sha256': operator.BASE_SHA256}), patch.object(operator, 'verify_owner'):
            record = operator.prepare_credentials(object(), owner_id=str(uuid4()), owner_email='new-owner@example.test')
        client = type('Client', (), {'verify': lambda self: None})()
        with patch.object(operator, 'verify_schema'), patch.object(operator, 'verify_owner'), patch.object(operator, '_one', return_value={'role_absent': True, 'binding_absent': True}), patch.object(operator, '_query', side_effect=TimeoutError()) as write, patch.object(operator, 'verify_credentials', return_value={'readback': True}) as readback:
            self.assertEqual(operator.issue_credentials(client), {'readback': True})
            write.assert_called_once(); readback.assert_called_once()
        self.assertEqual(operator._credentials()['state'], 'submitted_or_uncertain')
        with patch.object(operator, '_query') as write:
            with self.assertRaises(operator.Refused): operator.issue_credentials(client)
            write.assert_not_called()

    def test_unrelated_existing_role_oid_cannot_be_accepted(self):
        record = {'db_login': 'vn_paper_'+uuid4().hex, 'run_id': str(uuid4()),
            'valid_until': '2026-11-24T00:00:00+00:00', 'role_oid': 10001}
        row = {'role_oid': 10002, 'binding_exact': True, 'restricted': True, 'role_deadline': True,
            'no_memberships': True, 'direct_rpc': True, 'no_table_access': True,
            'can_login': True, 'binding_deadline': True, 'binding_active': True}
        client = type('Client', (), {'verify': lambda self: None})()
        with patch.object(operator, '_one', return_value=row):
            with self.assertRaises(operator.Refused): operator._verify_credentials_locked(client, record)

    def test_expired_exact_original_can_pass_closing_preflight_but_not_active_verification(self):
        record = {'db_login': 'vn_paper_'+uuid4().hex, 'run_id': str(uuid4()),
            'valid_until': '2000-01-01T00:00:00+00:00', 'role_oid': 10001}
        row = {'role_oid': 10001, 'binding_exact': True, 'restricted': True, 'role_deadline': True,
            'no_memberships': True, 'direct_rpc': True, 'no_table_access': True,
            'can_login': True, 'binding_deadline': True, 'binding_active': False}
        client = type('Client', (), {'verify': lambda self: None})()
        with patch.object(operator, '_one', return_value=row), patch.object(operator, '_save_credential_status_locked'):
            with self.assertRaises(operator.Refused): operator._verify_credentials_locked(client, record)
            result = operator._verify_credentials_locked(client, record, allow_expired=True)
        self.assertEqual(result['state'], 'issued_verified')
        sql = operator.credential_close_sql(record)
        before_alter = sql.split("EXECUTE format('ALTER ROLE", 1)[0]
        self.assertIn('r.oid=10001::oid', before_alter)
        self.assertIn("r.rolvaliduntil='2000-01-01T00:00:00+00:00'::timestamptz", before_alter)
        self.assertIn('FOR UPDATE', before_alter)
        self.assertIn(record['run_id'], before_alter)
        self.assertEqual(sql.count('r.oid=10001::oid'), 2)


if __name__ == '__main__':
    unittest.main()
