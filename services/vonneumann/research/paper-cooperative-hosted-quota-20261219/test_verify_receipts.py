"""Tiny synthetic bundles only; never inspect forthcoming downloads or inputs."""
from copy import deepcopy
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('_local_cooperative_verifier', HERE/'verify_receipts.py')
v = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(v)


def resource(peak=480000000):
    return {'cpu_quota_us': 50000, 'cpu_period_us': 100000, 'memory_max': 499998720,
        'memory_requested': 500000000, 'memory_rounding_delta': -1280, 'swap_max': 0,
        'memory_current': 400000000, 'memory_peak': peak, 'memory_events': {'oom_kill': 0},
        'memory_stat': {'anon': 200000000, 'file': 100000000}, 'cpu_stat': {'usage_usec': 1000},
        'process_peak_rss_bytes': 350000000}


def bundle():
    attempt = {'format': 'paper18-cooperative-hosted-attempt-v1', 'parent_operator_sha256': v.PARENT_OPERATOR,
        'code_sha256': v.PINS, 'runtime_source_sha256': v.SOURCE, 'input_manifest_sha256': v.SEAL,
        'target': v.TARGET, 'child_seconds': 900, 'whole_seconds': 1050, 'automatic_retry': False,
        'app_pid_cgroup_correlated': False, 'readonly_root_claim': False, 'readonly_mount_claim': False,
        'whole_current_cgroup': True, 'peak_may_predate_attempt': True, 'baseline_subtracted': False,
        'prior_inventory_sha256': v.PRIOR,'candidate_files':143,'candidate_bytes':2162536,
        'deployed_app_source_sha256':v.APP_SOURCE,'public_package_sha256':v.PACKAGE,
        'public_package_manifest_sha256':v.PACKAGE_MANIFEST,'reviewed_head':v.REVIEWED_HEAD,
        'reviewed_ci_run':v.REVIEWED_CI_RUN}
    event = {'event': 'result', 'stage': 'complete', 'elapsed_seconds': 500.0, 'ok': True,
        'validated_counts': {'verified_entries': 423, 'accounts': 8, 'held_positions': 2},
        'runtime': {'source_sha256': v.SOURCE, 'files': 143, 'lock_sha256': v.LOCK,
            'dependencies': 51, 'python': '3.12.14', 'machine': 'x86_64', 'uid': 10001},
        'scope': deepcopy(v.SCOPE),
        'recovery': {**v.POLICY, 'limit_reason': None, 'replayed_entries': 423,
                     'elapsed_seconds': 490.0, 'fetched_wire_bytes': 110000000, 'pages': 500},
        'reads': {'calls':{'synthetic':515},'wire_bytes': 110000000, 'metadata_bytes': 2000000, 'total_bytes': 112000000,
                  'pages': 515, 'integrity_file_bytes': 105538985, 'terminal_gets': 3,
                  'elapsed_seconds': 499.0, 'mutation_attempts': 0, 'provider_attempts': 0},
        'resource_before': resource(468738048), 'resource_after': resource(),
        'http': {'health_samples': 2, 'max_health_seconds': 101.0, 'anonymous_status': 401},
        'observation': {'health_connection_policy': {'max_connections': 100, 'max_keepalive_connections': 0, 'keepalive_expiry': 5.0},
            'context': {'initialized': True, 'verified_entries': 423, 'service_phase': 'stopped'},
            'health': {'attempts': 2, 'responses': 2, 'validated_successes': 2, 'active_ordinal': None,
                'anonymous_status_started': True, 'anonymous_status_observed': 401,
                'last_success': {'ordinal': 2, 'observed_end_elapsed_seconds': 490.0}}},
        'staging': {'contract': 'owned-cooperative-host-copies-v1', 'code_files': 3, 'input_files': 5,
            'runtime_files':143,'candidate_runtime_sha256':v.SOURCE,'expected_deployed_app_source_sha256':v.APP_SOURCE,
            'outer_mode': 448, 'leaf_mode': 365, 'file_mode': 292, 'probe_port': 8081,
            'root_readonly_claim': False, 'readonly_mount_claim': False, 'whole_cgroup_measurement': True,
            'app_pid_cgroup_correlated': False, 'other_same_cgroup_processes_excluded': False,
            'baseline_subtracted': False, 'before_after_identity_hash_verified': True,
            'post_replay_integrity_bytes': 105538478}}
    events = [{'event': 'progress', 'stage': 'service_recovery', 'elapsed_seconds': 20.0}, event]
    samples = [{'cpu_quota_us': 50000, 'cpu_period_us': 100000, 'memory_max': 499998720,
        'swap_max': 0, 'memory_current': 215384064, 'memory_peak': 468738048, 'oom_kill': 0},
        {'parent_elapsed_seconds': 20.0, 'cpu_quota_us': 50000, 'cpu_period_us': 100000,
        'memory_max': 499998720, 'swap_max': 0, 'memory_current': 400000000, 'memory_peak': 480000000, 'oom_kill': 0}]
    return {'hosted-cleanup-original.json': {'child_created': True, 'child_pid': 222, 'reaped': True,
        'group_absent': True, 'forced_kill': False, 'returncode': 0},
        'hosted-attempt-original.json': attempt, 'hosted-events-original.json': events,
        'hosted-samples-original.json': samples,
        v.FINAL: {'format': 'paper18-cooperative-hosted-parent-verdict-v1', 'attempt': 1, 'ok': True,
            'fixed_reason': None, 'monitor_reason': None, 'prior_inventory_sha256': v.PRIOR,
            'reaped': True, 'group_absent': True, 'all_seven_originals_verified': True,
            'input_metadata_unchanged': True, 'prior_originals_unchanged': True,
            'automatic_retry': False, 'production_changes': 0, 'whole_seconds': 520.0,
            'candidate_source_sha256':v.SOURCE,'public_package_sha256':v.PACKAGE,
            'public_package_manifest_sha256':v.PACKAGE_MANIFEST,'reviewed_head':v.REVIEWED_HEAD,
            'reviewed_ci_run':v.REVIEWED_CI_RUN,
            'parent_post_cleanup_sample':{'cpu_quota_us':50000,'cpu_period_us':100000,
                'memory_max':v.CAP,'swap_max':0,'memory_current':200000000,'memory_peak':480000000,
                'oom_kill':0,'parent_elapsed_seconds':515.0}},
        'hosted-process-original.json': {'reason': None, 'whole_seconds': 510.0},
        'hosted-stdout-private.bin': None, 'hosted-stderr-private.bin': b''}


def encode(documents):
    values = deepcopy(documents)
    if values['hosted-stdout-private.bin'] is None:
        values['hosted-stdout-private.bin'] = b''.join(v.canonical(event)+b'\n' for event in values['hosted-events-original.json'])
    for key, name in (('stdout_bytes', 'hosted-stdout-private.bin'), ('stderr_bytes', 'hosted-stderr-private.bin')):
        values['hosted-process-original.json'][key] = values[v.FINAL][key] = len(values[name])
    values[v.FINAL]['events'] = len(values['hosted-events-original.json'])
    raw = {name: item if type(item) is bytes else v.canonical(item)+b'\n' for name, item in values.items() if name != v.FINAL}
    values[v.FINAL]['receipt_sha256'] = {name: v.sha(raw[name]) for name in v.SEVEN}
    raw[v.FINAL] = v.canonical(values[v.FINAL])+b'\n'
    return raw


class CooperativeReceiptVerifier(unittest.TestCase):
    def setUp(self):
        # Synthetic reviewed pins exercise the schema without approving an
        # actual helper, CI run, resource trial or private-file read.
        for name,value in {'OPERATOR':'1'*64,'REVIEWED_HEAD':'2'*40,'REVIEWED_CI_RUN':'123456'}.items():
            item=patch.object(v,name,value);item.start();self.addCleanup(item.stop)

    def verify(self, documents=None):
        raw = encode(bundle() if documents is None else documents)
        return v.verify(raw.__getitem__)

    def test_reviewed_public_anchors_are_exact_and_no_private_file_is_needed(self):
        for name, expected in {name:pin for name,pin in v.PINS.items() if name!='runtime-manifest.json'}.items():
            self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(), expected)
        for key,value in {'OPERATOR':'0'*64,'REVIEWED_HEAD':'0'*40,'REVIEWED_CI_RUN':'PENDING'}.items():
            with self.subTest(key=key),patch.object(v,key,value):
                with self.assertRaisesRegex(v.Refused,'pending_reviewed_public_pins'):v.ready_pins()

    def test_valid_bundle_qualifies_without_console_but_keeps_exact_proof_scope(self):
        result = self.verify()
        self.assertTrue(result['resource_recovery_qualified']); self.assertFalse(result['console_final_required'])
        self.assertFalse(result['model_state_independently_present_in_receipts'])
        self.assertFalse(result['prior_originals_rehashed_by_this_verifier'])
        self.assertFalse(result['fresh_native_authentication'] or result['mvp_ready'])
        self.assertEqual(result['max_health_seconds'], 101.0)  # No invented60s total-request SLA.

    def test_unsettled_cleanup_stops_before_parent_or_any_other_content(self):
        values = bundle(); values['hosted-cleanup-original.json']['group_absent'] = False
        raw = encode(values); opened = []
        def read(name): opened.append(name); return raw[name]
        with self.assertRaisesRegex(v.Refused, 'cleanup_unsettled'): v.verify(read)
        self.assertEqual(opened, ['hosted-cleanup-original.json'])

    def test_missing_or_negative_eighth_never_qualifies(self):
        raw = encode(bundle()); del raw[v.FINAL]
        with self.assertRaises(KeyError): v.verify(raw.__getitem__)
        for change in ({'ok': False}, {'attempt': True}, {'production_changes': False}, {'prior_inventory_sha256': '0'*64}):
            values = bundle(); values[v.FINAL].update(change)
            with self.subTest(change=change), self.assertRaises(v.Refused): self.verify(values)

    def test_eighth_must_bind_actual_bytes_of_all_seven(self):
        raw = encode(bundle()); raw['hosted-process-original.json'] += b' '
        with self.assertRaisesRegex(v.Refused, 'receipt_hash_binding'): v.verify(raw.__getitem__)

    def test_stdout_and_events_must_agree_with_one_complete_last_result(self):
        values = bundle(); values['hosted-stdout-private.bin'] = b'{"event":"progress"}\n'
        with self.assertRaisesRegex(v.Refused, 'stdout_event_binding'): self.verify(values)
        values = bundle(); values['hosted-stdout-private.bin'] = b'{'
        with self.assertRaisesRegex(v.Refused, 'stdout_truncated'): self.verify(values)
        values = bundle(); values['hosted-events-original.json'].append({'event': 'progress', 'stage': 'complete', 'elapsed_seconds': 501.0})
        with self.assertRaisesRegex(v.Refused, 'final_event_lifecycle'): self.verify(values)

    def test_critical_boolean_integer_and_scope_tampering_refuse(self):
        changes = [('validated_counts', 'held_positions', True), ('scope', 'native_writes', 0),
                   ('runtime', 'uid', 0), ('http', 'anonymous_status', True),
                   ('staging', 'before_after_identity_hash_verified', False)]
        for section, key, value in changes:
            documents = bundle(); documents['hosted-events-original.json'][-1][section][key] = value
            with self.subTest(section=section, key=key), self.assertRaises(v.Refused): self.verify(documents)

    def test_read_budget_oom_and_sample_limits_are_independent(self):
        for which in ('read_budget', 'oom', 'peak'):
            documents = bundle(); event = documents['hosted-events-original.json'][-1]
            if which == 'read_budget': event['recovery']['fetched_wire_bytes'] = 134217729
            if which == 'oom': event['resource_after']['memory_events']['oom_kill'] = 1
            if which == 'peak': documents['hosted-samples-original.json'][-1]['memory_peak'] = 499998721
            with self.subTest(which=which), self.assertRaises(v.Refused): self.verify(documents)

    def test_integrity_hash_io_is_separate_from_returned_wire_budget(self):
        documents = bundle(); documents['hosted-events-original.json'][-1]['reads']['integrity_file_bytes'] = 210000000
        self.assertTrue(self.verify(documents)['resource_recovery_qualified'])

    def test_deadlines_order_and_samplers_are_typed_consistency_checks(self):
        for which in ('whole_deadline', 'child_deadline', 'event_order', 'sample_order', 'old_pool'):
            documents = bundle(); event = documents['hosted-events-original.json'][-1]
            if which == 'whole_deadline': documents[v.FINAL]['whole_seconds'] = 1050
            if which == 'child_deadline': event['elapsed_seconds'] = 900.1
            if which == 'event_order': documents['hosted-events-original.json'][0]['elapsed_seconds'] = 501.0
            if which == 'sample_order': documents['hosted-samples-original.json'] += [{**documents['hosted-samples-original.json'][-1], 'parent_elapsed_seconds': 19.0}]
            if which == 'old_pool': event['observation']['health_connection_policy']['max_keepalive_connections'] = 20
            with self.subTest(which=which), self.assertRaises(v.Refused): self.verify(documents)

    def test_stderr_never_decodes_or_leaks_its_contents(self):
        documents = bundle(); documents['hosted-stderr-private.bin'] = b'private-marker'
        with self.assertRaisesRegex(v.Refused, '^stderr_present$'): self.verify(documents)

    def test_duplicate_keys_and_nonfinite_tokens_refuse(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}'):
            with self.subTest(raw=raw), self.assertRaises((v.Refused, ValueError)): v.decode(raw)

    def test_local_download_owner_is_local_uid_and_wrong_permissions_never_open(self):
        info = SimpleNamespace(st_dev=1, st_ino=2, st_uid=os.getuid(), st_gid=20,
            st_mode=stat.S_IFREG | 0o600, st_nlink=1, st_size=2, st_mtime_ns=1, st_ctime_ns=1)
        class FakePath:
            def __truediv__(self, _): return self
            def resolve(self, **_): return self
            def lstat(self): return info
        class Stream(io.BytesIO):
            def fileno(self): return 777
        with patch.object(v, 'LOCAL', FakePath()), patch.object(v.os, 'open', return_value=777),\
             patch.object(v.os, 'fdopen', return_value=Stream(b'{}')), patch.object(v.os, 'fstat', return_value=info):
            self.assertEqual(v.secure_read(v.FINAL), b'{}')
        for key, value in (('st_mode', stat.S_IFREG | 0o644), ('st_nlink', 2), ('st_uid', os.getuid()+1)):
            prior = getattr(info, key); setattr(info, key, value)
            with self.subTest(key=key), patch.object(v, 'LOCAL', FakePath()), patch.object(v.os, 'open') as opening:
                with self.assertRaisesRegex(v.Refused, 'receipt_metadata'): v.secure_read(v.FINAL)
                opening.assert_not_called()
            setattr(info, key, prior)

    def test_clock_and_final_context_tampering_fail_without_state_import(self):
        for which in ('parent_clock', 'partial_context', 'active_health'):
            documents = bundle(); event = documents['hosted-events-original.json'][-1]
            if which == 'parent_clock': documents['hosted-process-original.json']['whole_seconds'] = 499.0
            if which == 'partial_context': event['observation']['context']['initialized'] = False
            if which == 'active_health': event['observation']['health']['active_ordinal'] = 3
            with self.subTest(which=which), self.assertRaises(v.Refused): self.verify(documents)

    def test_mandatory_post_cleanup_sample_is_typed_on_same_clock_and_cannot_reset_peak(self):
        changes=({'parent_elapsed_seconds':19.0},{'parent_elapsed_seconds':499.0},
            {'parent_elapsed_seconds':float('inf')},
            {'parent_elapsed_seconds':True},{'parent_elapsed_seconds':521.0},
            {'memory_peak':479999999},{'memory_peak':v.CAP+1},{'memory_current':v.CAP+1},
            {'oom_kill':1},{'memory_max':500000000},{'cpu_quota_us':25000},
            {'cpu_period_us':50000},{'swap_max':1})
        for change in changes:
            documents=bundle();documents[v.FINAL]['parent_post_cleanup_sample'].update(change)
            with self.subTest(change=change),self.assertRaises((v.Refused,ValueError)):
                self.verify(documents)
        for key in ('parent_elapsed_seconds','memory_peak'):
            documents=bundle();del documents[v.FINAL]['parent_post_cleanup_sample'][key]
            with self.subTest(missing=key),self.assertRaises(v.Refused):self.verify(documents)
        documents=bundle();del documents[v.FINAL]['parent_post_cleanup_sample']
        with self.assertRaises(v.Refused):self.verify(documents)

    def test_peak_counters_cannot_drop_in_periodic_or_child_or_tail_samples(self):
        for which in ('periodic','child','post_after_child','nonzero_initial_oom'):
            documents=bundle();event=documents['hosted-events-original.json'][-1]
            if which=='periodic':documents['hosted-samples-original.json'][-1]['memory_peak']=468738047
            if which=='child':event['resource_after']['memory_peak']=468738047
            if which=='post_after_child':event['resource_after']['memory_peak']=480000001
            if which=='nonzero_initial_oom':
                for sample in documents['hosted-samples-original.json']:sample['oom_kill']=1
                documents[v.FINAL]['parent_post_cleanup_sample']['oom_kill']=1
                for name in ('resource_before','resource_after'):event[name]['memory_events']['oom_kill']=1
            with self.subTest(which=which),self.assertRaises(v.Refused):self.verify(documents)

    def test_exact_candidate_package_code_ci_and_prior_bindings_are_required(self):
        for section,key,value in [('verdict','public_package_sha256','0'*64),
                ('verdict','public_package_manifest_sha256','0'*64),('verdict','reviewed_head','3'*40),
                ('verdict','reviewed_ci_run','654321'),('attempt','candidate_files',142),
                ('attempt','candidate_bytes',2113754),('attempt','deployed_app_source_sha256',v.SOURCE),
                ('attempt','runtime_source_sha256',v.APP_SOURCE),('attempt','parent_operator_sha256','0'*64)]:
            documents=bundle();documents[v.FINAL if section=='verdict' else 'hosted-attempt-original.json'][key]=value
            with self.subTest(section=section,key=key),self.assertRaises(v.Refused):self.verify(documents)
        documents=bundle();documents['hosted-attempt-original.json']['code_sha256']={**v.PINS,'runtime-manifest.json':'0'*64}
        with self.assertRaises(v.Refused):self.verify(documents)

    def test_returned_read_counts_are_bounded_without_assuming_old_exact_pages(self):
        documents=bundle();event=documents['hosted-events-original.json'][-1]
        event['reads'].update(calls={'synthetic':900},pages=900)
        event['recovery'].update(pages=901,fetched_wire_bytes=120000000)
        self.assertTrue(self.verify(documents)['resource_recovery_qualified'])
        for section,key,value in [('recovery','replayed_entries',422),('recovery','max_seconds',900.),
                ('recovery','max_bytes',134217729),('recovery','pages',4097),
                ('recovery','elapsed_seconds',501.0),('reads','elapsed_seconds',501.0),
                ('reads','total_bytes',112000001)]:
            documents=bundle();documents['hosted-events-original.json'][-1][section][key]=value
            with self.subTest(section=section,key=key),self.assertRaises(v.Refused):self.verify(documents)

    def test_all_eight_receipts_are_rechecked_before_emitting_a_qualification(self):
        raw=encode(bundle());reads={}
        def loader(name):
            reads[name]=reads.get(name,0)+1
            return raw[name]+(b' ' if name==v.FINAL and reads[name]>1 else b'')
        with self.assertRaisesRegex(v.Refused,'receipt_set_changed'):v.verify(loader)
        self.assertEqual(set(reads),set(v.MAXIMUM))

    def test_unexpected_critical_fields_and_noncanonical_stdout_refuse(self):
        for name in (v.FINAL,'hosted-attempt-original.json','hosted-process-original.json'):
            documents=bundle();documents[name]['unexpected']=True
            with self.subTest(name=name),self.assertRaises(v.Refused):self.verify(documents)
        documents=bundle();documents['hosted-stdout-private.bin']=b''.join(
            b' '+v.canonical(event)+b'\n' for event in documents['hosted-events-original.json'])
        with self.assertRaisesRegex(v.Refused,'noncanonical_stdout'):self.verify(documents)


if __name__ == '__main__': unittest.main(verbosity=2)
