"""Pure synthetic metadata tests; never read the active attempt or publish."""
from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('fresh_public_selector',HERE/'summarize_fresh_result.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)


def fixture():
    token='a'*32;cid='b'*64
    attempt={'format':'dashboard-paper18-fresh-probe-full-resource-attempt-v1',
        'operator_sha256':p.OPERATOR_SHA,'helper_sha256':'182e4af62c609c5f88a1f6bb9b04ddc181ab7cecc05325f56f9970aec2402eec',
        'code_sha256':dict(p.CODE),'input_manifest_sha256':p.INPUT_SHA,
        'fresh_probe_validation_sha256':'b87399878f9249315c14d7b0db54bd4954cf0cdc8a82de0a77a5c0931ef7dce9',
        'image':{'id':p.IMAGE,'os':'linux','arch':'amd64','user':'10001:10001','workdir':'/app',
                 'owner':'9a04f977-bd63-4b62-b851-2b95e4ca8ee4'},
        'requested_memory_bytes':500000000,'effective_memory_bytes':499998720,'cpu_quota':.5,
        'swap_bytes':0,'body_limit_seconds':900,'host_limit_seconds':1050,'health_max_keepalive_connections':0,
        'same_previously_sealed_input_copies':True,'cold_cache_claim':False,
        'outside_vm_filesystem_cache_and_emulation_included':False,'baseline_memory_subtracted':False,
        'automatic_retry':False,'bug_fixed_claim':False,'token':token}
    container={'container_id':cid,'token':token,'profile':{'network':'none','readonly':True,
        'cpu':500000000,'memory':500000000,'memory_swap':500000000,'pids':128,'user':'10001:10001','ports':None,
        'mounts':[{'Type':'bind','Destination':'/trial-code','Source':str(p.OUTER/'code'),'RW':False},
            {'Type':'bind','Destination':'/trial-input','Source':str(p.ROOT/'ssl/paper18-recovery-quota-20261216-a1xmqkem/input'),'RW':False}]}}
    cleanup={'removed_exact_id':cid,'owned_label_verified':True,'inspect_absence':True,'label_inventory_empty':True,
        'stopped_before_removal':True,'running_before_cleanup':False,'exit_code':0,'oom_killed':False}
    process={'exit_code':0,'oom_killed':False,'stdout_bytes':100000,'stderr_bytes':0,'host_seconds':620.0}
    resource={'cpu_quota_us':50000,'cpu_period_us':100000,'memory_requested':500000000,'memory_max':499998720,
        'memory_rounding_delta':-1280,'swap_max':0,'memory_peak':210000000,'memory_current':190000000,
        'process_peak_rss_bytes':180000000,'memory_stat':{'anon':100000000,'file':100000000},
        'memory_events':{'oom_kill':0,'oom':0,'max':0},'cpu_stat':{'usage_usec':200000000,'nr_throttled':100}}
    page={'attempts':89,'completed':89,'failed':0,'rows':2178,'wire_bytes':15583492,
        'wall_seconds':5.0,'cpu_seconds':2.0,'max_page_wall_seconds':.1,'max_page_cpu_seconds':.05,
        'active':None,'query_changed':False,'inserted_yields':0,'worker_threads':0}
    lag={'interval_seconds':.25,'samples':2000,'max_lag_seconds':.5,'sum_lag_seconds':10.0,
         'over_one_second':0,'over_five_seconds':0}
    ctx={'service_phase':'stopped','initialized':True,'verified_entries':423,'recipe_originals':2178,
         'retained_rolling_marks':1000,'artifact_reads':deepcopy(page),'loop_lag':dict(lag)}
    health_records=[]
    for ordinal in range(1,6):
        health_records.append({'ordinal':ordinal,'kind':'periodic_health','outcome':'validated_success',
            'successes_before_request':ordinal-1,'scheduled_pre_request_elapsed_seconds':ordinal*5.0,
            'observed_begin_elapsed_seconds':ordinal*5.0,'response_status':200,'response_bytes':289,
            'request_seconds':.1,'observed_end_elapsed_seconds':ordinal*5.0+.1,
            'last_success':None if ordinal==1 else {'ordinal':ordinal-1,'observed_end_elapsed_seconds':(ordinal-1)*5.0+.1},
            'context_before':deepcopy(ctx),'context_after':deepcopy(ctx)})
    observation={'parent_trial_sha256':'c52c11fb005591610a5d8d1f651ebfcf4bc8f43d6462f8da22914476a7bc86cb',
        'parent_observed_trial_sha256':'b291d4bebf3ed712bc0ea9c383c54d6a0f1c316753de49746793952d6cc52c32',
        'health_connection_policy':dict(p.POLICY),'health':{'attempts':5,'responses':5,'validated_successes':5,
            'last_success':{'ordinal':5,'observed_end_elapsed_seconds':25.1},'active_ordinal':None,
            'last_eight_health_attempts':health_records,'anonymous_status_started':True,'anonymous_status_observed':401},
        'artifact_reads':{**deepcopy(page),'last_eight_pages':[{'ordinal':89,'after_sequence':4161,'limit':100,
            'outcome':'returned','rows':0,'wire_bytes':0,'wall_seconds':.01,'cpu_seconds':.005}]},'context':ctx}
    final={'event':'result','stage':'complete','ok':True,'elapsed_seconds':600.0,
        'validated_counts':{'verified_entries':423,'accounts':8,'held_positions':2},
        'runtime':{'source_sha256':p.RUNTIME_SHA,'files':142,'lock_sha256':p.LOCK_SHA,'dependencies':51,
                   'python':'3.12.14','machine':'x86_64','uid':10001},
        'resource_before':deepcopy(resource),'resource_after':deepcopy(resource),
        'reads':{'pages':2500,'wire_bytes':100000000,'metadata_bytes':500000,'total_bytes':100500000,
            'integrity_file_bytes':104000000,'terminal_gets':4,'mutation_attempts':0,'provider_attempts':0,
            'elapsed_seconds':600.0,'calls':{'inventory_metadata':3,'artifact_inventory':89,'get':4,'scan':18,'get_source':2207}},
        'recovery':{'method':'full_original_verification_and_replay','checkpoint_import':False,
            'max_seconds':900,'max_bytes':134217728,'max_pages':4096,'max_entries':1024,'elapsed_seconds':590.0,
            'fetched_wire_bytes':100000000,'pages':2400,'replayed_entries':423,'limit_reason':None},
        'http':{'health_samples':5,'max_health_seconds':.5,'anonymous_status':401},'observation':observation,
        'scope':{'forensic_adapter':True,'fresh_native_authorization':False,'cloud_provider_calls':0,
            'native_writes':False,'checkpoint_import':False,'hosted_acceptance':False,'open_run_restart_acceptance':False,
            'cold_input_cache_proven':False,'service_interval_seconds':5,'source_interval_seconds':30,
            'terminal_unscored_assessments':8,'external_cgroup_sampler_included':True,'baseline_subtracted':False}}
    hashes={key:'c'*64 for key in ('attempt','container','process','events','samples','cleanup')}
    return {'attempt':attempt,'container':container,'process':process,'cleanup':cleanup,'events':[final],
            'samples':[{'memory_peak':210000000}],'hashes':hashes,'failure_present':False}


class Publisher(unittest.TestCase):
    def test_positive_exact_metadata_requires_complete_proof(self):
        data=fixture();before=deepcopy(data);result,raw=p.build_public(**data)
        self.assertIs(result['accepted'],True)
        self.assertTrue(all(result['proof'][key] for key in ('full_423_entry_replay','native_head_and_original_after_state_equal',
            'eight_accounts_two_held_positions','eight_aborted_unscored_assessments','no_database_or_provider_write')))
        self.assertEqual(result['resource_after']['memory_rounding_delta'],-1280)
        self.assertLessEqual(len(raw),65536);self.assertEqual(data,before)

    def test_unknown_private_fields_and_tokens_never_published(self):
        data=fixture();sentinel='DO_NOT_PUBLISH_PRIVATE_PAYLOAD'
        for value in (data['attempt'],data['container'],data['process'],data['cleanup'],data['events'][0],
                data['events'][0]['observation']['context'],data['events'][0]['observation']['health']['last_eight_health_attempts'][0]):
            value['private_unknown']=sentinel
        data['events'][0]['resource_after']['memory_stat']['private_unknown']=123
        result,raw=p.build_public(**data)
        self.assertIs(result['accepted'],True)
        for text in (sentinel,'private_unknown','"token"','"Source"',str(p.OUTER),str(p.ROOT/'ssl')):
            self.assertNotIn(text,raw.decode())

    def test_failed_timeout_retains_partial_counts_without_full_claim(self):
        data=fixture();final=data['events'][0]
        final.update(ok=False,stage='service_recovery',elapsed_seconds=900.1,
            failure_reason='whole_recovery_deadline',exception_type='TimeoutError',service_last_failure=None,
            validated_counts={'verified_entries':0})
        final.pop('runtime');final.pop('scope');final.pop('recovery');final.pop('resource_before')
        final['observation']['health'].update(anonymous_status_started=False,anonymous_status_observed=None)
        final['observation']['context'].update(service_phase='recovering',initialized=False,verified_entries=0)
        data['process'].update(exit_code=1,host_seconds=925.0);data['cleanup']['exit_code']=1
        data['failure_present']=True;data['hashes']['operator_failure']='d'*64
        result,raw=p.build_public(**data)
        self.assertIs(result['accepted'],False);self.assertEqual(result['verified_counts'],{'verified_entries':0})
        self.assertEqual(result['failure_reason'],'whole_recovery_deadline')
        self.assertFalse(result['proof']['full_423_entry_replay'])
        self.assertIsNone(result['observation']['health']['anonymous_status_observed'])

    def test_oom_without_final_result_is_negative_not_success(self):
        data=fixture();data['events']=[];data['process'].update(exit_code=137,oom_killed=True)
        data['cleanup'].update(exit_code=137,oom_killed=True);data['failure_present']=True
        data['hashes']['operator_failure']='d'*64
        result,_=p.build_public(**data)
        self.assertFalse(result['accepted']);self.assertEqual(result['stage'],'missing_driver_result')
        self.assertFalse(result['proof']['full_423_entry_replay'])

    def test_cleanup_intervention_is_negative_and_later_peaks_are_honest(self):
        data=fixture();data['cleanup']['running_before_cleanup']=True
        result,_=p.build_public(**data)
        self.assertFalse(result['accepted']);self.assertFalse(result['proof']['full_423_entry_replay'])
        data=fixture();data['samples'][0]['memory_peak']=220000000
        result,_=p.build_public(**data)
        self.assertTrue(result['accepted'])
        self.assertEqual(result['resource_after']['memory_peak'],210000000)
        self.assertEqual(result['cgroup_sampling']['max_observed_memory_peak_bytes'],220000000)
        data['samples'][0]['memory_peak']=499998721
        with self.assertRaises(RuntimeError):p.build_public(**data)

    def test_type_confusion_nonfinite_and_complete_count_mismatch_refuse(self):
        changes=[lambda d:d['events'][0]['validated_counts'].update(verified_entries=True),
            lambda d:d['events'][0]['validated_counts'].update(verified_entries=423.0),
            lambda d:d['events'][0].update(elapsed_seconds=float('nan')),
            lambda d:d['events'][0]['observation']['health_connection_policy'].update(max_keepalive_connections=False),
            lambda d:d['cleanup'].update(exit_code=False),
            lambda d:d['events'][0]['validated_counts'].update(held_positions=0),
            lambda d:d['events'][0]['reads'].update(mutation_attempts=1),
            lambda d:d['events'][0]['recovery'].update(max_seconds=901)]
        for change in changes:
            with self.subTest(change=change):
                data=fixture();change(data)
                with self.assertRaises(RuntimeError):p.build_public(**data)

    def test_all_identity_and_cleanup_pins_are_required(self):
        changes=[lambda d:d['attempt'].update(operator_sha256='0'*64),
            lambda d:d['attempt']['code_sha256'].update(adapter_py='0'*64),
            lambda d:d['attempt'].update(input_manifest_sha256='0'*64),
            lambda d:d['attempt']['image'].update(id='sha256:'+'0'*64),
            lambda d:d['container'].update(token='e'*32),
            lambda d:d['container']['profile'].update(network='bridge'),
            lambda d:d['container']['profile']['mounts'][0].update(Source='/other/project'),
            lambda d:d['cleanup'].update(inspect_absence=False)]
        for change in changes:
            with self.subTest(change=change):
                data=fixture();change(data)
                with self.assertRaises(RuntimeError):p.build_public(**data)

    def test_duplicates_bounds_unknown_errors_are_safe(self):
        for raw in (b'{"ok":true,"ok":false}',b'{"metric":NaN}'):
            with self.assertRaises(RuntimeError):p.strict_json(raw)
        data=fixture();data['events']*=2
        with self.assertRaises(RuntimeError):p.build_public(**data)
        data=fixture();data['events'][0]['observation']['health']['last_eight_health_attempts']*=2
        with self.assertRaises(RuntimeError):p.build_public(**data)
        chain=p.error_chain([{'type':'UnexpectedSecretSymbol','message':'DO_NOT_PUBLISH',
            'sites':[{'file':'private.env','function':'DO_NOT_PUBLISH','line':1}]}])
        self.assertEqual(chain,[{'type':'unlisted_exception_type','sites':[]}])


if __name__=='__main__':unittest.main()
