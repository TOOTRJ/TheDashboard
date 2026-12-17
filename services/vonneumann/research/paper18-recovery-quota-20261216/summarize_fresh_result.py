"""Prepared allowlisted publisher for ONE settled fresh-probe attempt.

Importing this file reads nothing. Root must review and invoke --publish-reviewed
only after the owned process has ended. No input/code leaf, raw original,
configuration, token, mount source or unselected private field is published.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat

ROOT=Path('/Users/redjester/Projects/Next/TheDashboard')
OUTER=ROOT/'ssl/paper18-fresh-probe-recovery-20261216-bt0tvzfw'
DESTINATION=ROOT/'supabase/audits/2026-12-16-paper-worker-recovery-fresh-probe.json'
IMAGE='sha256:ff65dcc9a8d56f61b82aadc49f1d1b2fb354c7d7579cc16e9fe3d10dd9d15f33'
OPERATOR_SHA='8de48d312ea03a412c965a401ace6585caf086a97ab9f93cbf55f704b6ea3872'
INPUT_SHA='e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
RUNTIME_SHA='50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
LOCK_SHA='35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'
CODE={'adapter.py':'905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
      'trial_fresh_probe.py':'9e69d0924ed3b543e9d19f1c31a7592784a5978d9ee1ef7443d0f578d3b54a9e',
      'runtime-manifest.json':'8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8'}
POLICY={'max_connections':100,'max_keepalive_connections':0,'keepalive_expiry':5.0}
CALLS={'inventory_metadata','head','get_closing','latest_control','get','scan','source_inventory',
       'artifact_inventory','get_source','get_artifact','get_rescue','config_selection','binding_selection'}
PHASES={'idle','recovering','warming_up','waiting_data','running','risk_halted','stopping',
        'stopped','pending','failed','unavailable'}
STAGES={'setup','input_validation','canonical_construction','service_recovery','final_verification','complete'}
MEMORY_STAT=('anon','file','shmem','kernel','slab','file_mapped','inactive_file','active_file')
MEMORY_EVENTS=('low','high','max','oom','oom_kill','oom_group_kill','sock_throttled')
CPU_STAT=('usage_usec','user_usec','system_usec','nr_periods','nr_throttled','throttled_usec','nr_bursts','burst_usec')
PUBLIC_FILES={'trial_fresh_probe.py','adapter.py','prospective_service.py','prospective_runtime.py',
    'prospective_artifacts.py','prospective_source_feed.py','prospective_recovery.py','prospective_capacity.py',
    'prospective_source_v3.py','provider_acquisition_v3.py','provider_derivation_v3.py','provider_decoder_v3.py',
    'prospective_ga_v3_model.py','prospective_ga_v3_policy.py','numeric_wire.py','paper_v6_api.py',
    '_client.py','default.py','connection_pool.py','connection.py','http11.py','http2.py',
    'anyio.py','_sockets.py','_asyncio.py','_exceptions.py','_synchronization.py'}
FAILURES={'trial_failed','whole_recovery_deadline','read_deadline','read_budget','partial_publication',
    'health_probe','http_server_stopped','http_not_started','anonymous_probe','health_sample_missing',
    'final_status','retained_economics','state_original_equality','final_originals','terminal_assessments',
    'recovery_policy','forbidden_operation','memory_result','health_observer_active','health_observer_missing',
    'observation_bound','input_unavailable','network_forbidden','dns_forbidden'}
EXCEPTIONS={'Exception','RuntimeError','ValueError','TypeError','AssertionError','KeyError','IndexError','AttributeError',
    'Refused','RuntimeRefused','RuntimePending','JournalClosing','JournalExcluded','JournalRejected','SourceFeedRefused',
    'SampleUnavailable','RecoveryLimit','AcquisitionError','CancelledError','TimeoutError','ReadTimeout','ConnectTimeout',
    'PoolTimeout','WriteTimeout','ReadError','WriteError','ConnectError','CloseError','RemoteProtocolError',
    'LocalProtocolError','BrokenResourceError','ClosedResourceError','EndOfStream','ConnectionResetError',
    'ConnectionRefusedError','BrokenPipeError','OSError','PermissionError','OperationalError','DatabaseError',
    'InterfaceError','DataError','ProgrammingError','IntegrityError','InternalError','NotSupportedError','JSONDecodeError',
    'OverflowError','RecursionError','MemoryError','SystemExit','KeyboardInterrupt'}
SERVICE_FAILURES={'recovery_closing_intent_unresolved','recovery_budget_exhausted','original_recovery_readback_unresolved',
    'paper_recovery_failed','original_transition_unresolved','paper_stop_reconciliation_failed','paper_operation_failed',
    'paper_shutdown_interrupted','stop_control_unresolved','fixed_failure_unavailable'}


class PublishRefused(RuntimeError):
    pass


def need(value,reason):
    if not value:raise PublishRefused(reason)


def number(value,*,integer=False,minimum=0,maximum=2**63-1):
    need(type(value) is int if integer else type(value) in (int,float),'numeric_type')
    need(minimum<=value<=maximum and math.isfinite(value),'numeric_bound')
    return value


def nums(value,names):
    need(type(value) is dict,'numeric_object')
    return {name:number(value[name]) for name in names if name in value}


def ints(value,names):
    need(type(value) is dict,'integer_object')
    return {name:number(value[name],integer=True) for name in names if name in value}


def flag(value):
    need(type(value) is bool,'boolean_type');return value


def symbol(value):
    need(type(value) is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,95}',value),'public_symbol')
    return value


def digest(value):
    need(type(value) is str and re.fullmatch('[a-f0-9]{64}',value),'digest_type');return value


def strict_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,'duplicate_receipt_key');result[key]=value
        return result
    def invalid(_):raise PublishRefused('nonfinite_receipt_number')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)


def read_owned(outer,name):
    # The caller supplies names from a literal list, never a private path field.
    path=outer/name
    need(path.resolve(strict=True)==path,'private_receipt_path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid() and before.st_nlink==1
            and stat.S_IMODE(before.st_mode)==0o600 and 0<before.st_size<=1048576,'private_receipt_metadata')
        raw=stream.read(1048577);after=os.fstat(stream.fileno())
    identity=lambda item:(item.st_dev,item.st_ino,item.st_size,item.st_mtime_ns,item.st_ctime_ns)
    need(identity(before)==identity(after)==identity(path.stat(follow_symlinks=False))
        and len(raw)==before.st_size,'private_receipt_changed')
    return strict_json(raw),hashlib.sha256(raw).hexdigest()


def resource(value):
    if value is None:return None
    result=ints(value,('cpu_quota_us','cpu_period_us','memory_requested','memory_max',
        'swap_max','memory_peak','memory_current','process_peak_rss_bytes'))
    if 'memory_rounding_delta' in value:
        result['memory_rounding_delta']=number(value['memory_rounding_delta'],integer=True,minimum=-4096)
    for key,names in (('memory_stat',MEMORY_STAT),('memory_events',MEMORY_EVENTS),('cpu_stat',CPU_STAT)):
        if key in value:result[key]=ints(value[key],names)
    return result


def read_counts(value):
    if value is None:return None
    result=ints(value,('pages','wire_bytes','metadata_bytes','total_bytes','integrity_file_bytes',
        'terminal_gets','mutation_attempts','provider_attempts'))
    if 'elapsed_seconds' in value:result['elapsed_seconds']=number(value['elapsed_seconds'])
    calls=value.get('calls');need(type(calls) is dict and set(calls)<=CALLS,'read_method_scope')
    result['calls']={name:number(calls[name],integer=True) for name in sorted(calls)}
    return result


def lag(value):
    return {**nums(value,('interval_seconds','max_lag_seconds','sum_lag_seconds')),
            **ints(value,('samples','over_one_second','over_five_seconds'))}


def page_record(value):
    need(type(value) is dict,'page_record_type')
    result={**ints(value,('ordinal','after_sequence','limit')),**nums(value,('wall_seconds','cpu_seconds'))}
    for key in ('rows','wire_bytes'):
        if key in value:result[key]=None if value[key] is None else number(value[key],integer=True)
    outcome=value.get('outcome');need(outcome in ('awaiting','returned','error'),'page_outcome')
    result['outcome']=outcome
    if 'exception_type' in value:result['exception_type']=exception_type(value['exception_type'])
    return result


def pages(value):
    if value is None:return None
    result={**ints(value,('attempts','completed','failed','rows','wire_bytes','inserted_yields','worker_threads')),
        **nums(value,('wall_seconds','cpu_seconds','max_page_wall_seconds','max_page_cpu_seconds'))}
    if 'query_changed' in value:result['query_changed']=flag(value['query_changed'])
    active=value.get('active');result['active']=None if active is None else page_record(active)
    if 'last_eight_pages' in value:
        records=value['last_eight_pages'];need(type(records) is list and len(records)<=8,'page_ring_bound')
        result['last_eight_pages']=[page_record(record) for record in records]
    return result


def context(value):
    need(type(value) is dict,'context_type')
    result=ints(value,('verified_entries','recipe_originals','retained_rolling_marks'))
    phase=value.get('service_phase');need(phase is None or phase in PHASES,'service_phase')
    result['service_phase']=phase
    initialized=value.get('initialized');result['initialized']=None if initialized is None else flag(initialized)
    result['artifact_reads']=pages(value.get('artifact_reads'))
    result['loop_lag']=lag(value.get('loop_lag',{}))
    return result


def last_success(value):
    if value is None:return None
    return {'ordinal':number(value['ordinal'],integer=True,minimum=1),
            'observed_end_elapsed_seconds':number(value['observed_end_elapsed_seconds'])}


def health_record(value):
    need(type(value) is dict,'health_record_type')
    result={**ints(value,('ordinal','successes_before_request')),
        **nums(value,('scheduled_pre_request_elapsed_seconds','observed_begin_elapsed_seconds',
                     'request_seconds','observed_end_elapsed_seconds','observed_failure_elapsed_seconds'))}
    kind=value.get('kind');need(kind in ('periodic_health','final_health'),'health_kind');result['kind']=kind
    outcome=value.get('outcome');need(outcome in ('awaiting','response_unvalidated','validated_success','error'),'health_outcome')
    result['outcome']=outcome
    for key in ('response_status','response_bytes'):
        if key in value:result[key]=None if value[key] is None else number(value[key],integer=True,maximum=1048576)
    result['last_success']=last_success(value.get('last_success'))
    if result['last_success'] is not None:
        result['observed_idle_from_previous_success_seconds']=number(
            value['observed_begin_elapsed_seconds']-result['last_success']['observed_end_elapsed_seconds'])
    for key in ('context_before','context_after'):
        if key in value:result[key]=context(value[key])
    if 'exception_type' in value:result['exception_type']=exception_type(value['exception_type'])
    return result


def observation(value):
    if value is None:return None
    need(type(value) is dict and value.get('parent_trial_sha256')=='c52c11fb005591610a5d8d1f651ebfcf4bc8f43d6462f8da22914476a7bc86cb'
        and value.get('parent_observed_trial_sha256')=='b291d4bebf3ed712bc0ea9c383c54d6a0f1c316753de49746793952d6cc52c32'
        and type(value.get('health_connection_policy')) is dict and all(
            type(value['health_connection_policy'].get(key)) is type(item)
            and value['health_connection_policy'][key]==item for key,item in POLICY.items()),'observation_pins')
    source=value.get('health');need(type(source) is dict,'health_summary')
    health=ints(source,('attempts','responses','validated_successes'))
    # None is meaningful when the anonymous GET was not reached.
    health['anonymous_status_observed']=(None if source.get('anonymous_status_observed') is None
        else number(source['anonymous_status_observed'],integer=True,maximum=599))
    health['anonymous_status_started']=flag(source['anonymous_status_started'])
    health['last_success']=last_success(source.get('last_success'))
    active=source.get('active_ordinal');health['active_ordinal']=None if active is None else number(active,integer=True,minimum=1)
    records=source.get('last_eight_health_attempts');need(type(records) is list and len(records)<=8,'health_ring_bound')
    health['last_eight_health_attempts']=[health_record(record) for record in records]
    ordinals=[record['ordinal'] for record in health['last_eight_health_attempts']]
    need(ordinals==sorted(set(ordinals)),'health_ring_order')
    return {'health_connection_policy':dict(POLICY),'health':health,
        'artifact_reads':pages(value.get('artifact_reads')),'context':context(value['context'])}


def error_chain(value):
    need(type(value) is list and len(value)<=8,'error_chain_bound');result=[]
    for item in value:
        need(type(item) is dict,'error_chain_type');row={'type':exception_type(item['type'])}
        if 'errno' in item:row['errno']=number(item['errno'],integer=True,minimum=-4096,maximum=4096)
        sites=item.get('sites',[]);need(type(sites) is list and len(sites)<=8,'trace_sites_bound')
        row['sites']=[]
        for site in sites:
            need(type(site) is dict,'trace_site_type')
            if site.get('file') not in PUBLIC_FILES:continue
            row['sites'].append({'file':site['file'],'function':symbol(site['function']),
                                 'line':number(site['line'],integer=True,minimum=1,maximum=10000000)})
        result.append(row)
    return result


def exception_type(value):
    symbol(value)
    return value if value in EXCEPTIONS else 'unlisted_exception_type'


def recovery(value):
    if value is None:return None
    expected={'method':'full_original_verification_and_replay','checkpoint_import':False,
        'max_seconds':900,'max_bytes':134217728,'max_pages':4096,'max_entries':1024}
    need(type(value) is dict and all(type(value.get(key)) is type(item) and value[key]==item
        for key,item in expected.items()),'recovery_policy')
    result={**expected,**nums(value,('elapsed_seconds',)),**ints(value,('fetched_wire_bytes','pages','replayed_entries'))}
    reason=value.get('limit_reason')
    need(reason is None or reason in {'recovery_time_limit','recovery_byte_limit','recovery_page_limit','recovery_entry_limit'},'recovery_reason')
    result['limit_reason']=reason;return result


def validate_identity(attempt,container,cleanup):
    need(attempt.get('format')=='dashboard-paper18-fresh-probe-full-resource-attempt-v1'
        and attempt.get('operator_sha256')==OPERATOR_SHA and attempt.get('helper_sha256')=='182e4af62c609c5f88a1f6bb9b04ddc181ab7cecc05325f56f9970aec2402eec'
        and attempt.get('code_sha256')==CODE and attempt.get('input_manifest_sha256')==INPUT_SHA
        and attempt.get('fresh_probe_validation_sha256')=='b87399878f9249315c14d7b0db54bd4954cf0cdc8a82de0a77a5c0931ef7dce9','attempt_pins')
    need(attempt.get('image')=={'id':IMAGE,'os':'linux','arch':'amd64','user':'10001:10001',
        'workdir':'/app','owner':'9a04f977-bd63-4b62-b851-2b95e4ca8ee4'},'image_identity')
    for key,item in {'requested_memory_bytes':500000000,'effective_memory_bytes':499998720,'cpu_quota':.5,
        'swap_bytes':0,'body_limit_seconds':900,'host_limit_seconds':1050,'health_max_keepalive_connections':0}.items():
        need(type(attempt.get(key)) is type(item) and attempt[key]==item,'attempt_resource_profile')
    for key,item in {'same_previously_sealed_input_copies':True,'cold_cache_claim':False,
        'outside_vm_filesystem_cache_and_emulation_included':False,'baseline_memory_subtracted':False,
        'automatic_retry':False,'bug_fixed_claim':False}.items():
        need(attempt.get(key) is item,'attempt_scope_profile')
    token=attempt.get('token');need(type(token) is str and re.fullmatch('[a-f0-9]{32}',token)
        and container.get('token')==token,'owned_token_identity')
    cid=container.get('container_id');need(type(cid) is str and re.fullmatch('[a-f0-9]{64}',cid)
        and cleanup.get('removed_exact_id')==cid,'owned_container_identity')
    profile=container.get('profile');need(type(profile) is dict,'container_profile')
    for key,item in {'network':'none','readonly':True,'cpu':500000000,'memory':500000000,
        'memory_swap':500000000,'pids':128,'user':'10001:10001'}.items():
        need(type(profile.get(key)) is type(item) and profile[key]==item,'container_resource_profile')
    need(profile.get('ports') in (None,{}),'published_port_refused')
    mounts=profile.get('mounts');need(type(mounts) is list,'container_mount_profile')
    binds={row.get('Destination'):row for row in mounts if type(row) is dict and row.get('Type')=='bind'}
    need(len(binds)==2 and set(binds)=={'/trial-code','/trial-input'}
        and binds['/trial-code'].get('Source')==str(OUTER/'code')
        and binds['/trial-input'].get('Source')==str(ROOT/'ssl/paper18-recovery-quota-20261216-a1xmqkem/input')
        and all(row.get('RW') is False for row in binds.values()),'container_mount_profile')
    need(all(cleanup.get(key) is True for key in ('owned_label_verified','inspect_absence','label_inventory_empty','stopped_before_removal')),
         'cleanup_unverified')
    number(cleanup['exit_code'],integer=True)
    flag(cleanup['oom_killed']);flag(cleanup['running_before_cleanup'])


def build_public(attempt,container,process,cleanup,events,samples,hashes,*,failure_present):
    """Pure selector/gate for synthetic tests; caller alone owns private reads."""
    validate_identity(attempt,container,cleanup)
    expected_hashes={'attempt','container','process','events','samples','cleanup'}
    if failure_present:expected_hashes.add('operator_failure')
    need(type(hashes) is dict and set(hashes)==expected_hashes,'receipt_hash_scope')
    need(type(process) is dict and type(events) is list and len(events)<=512
        and type(samples) is list and len(samples)<=128,'settled_receipt_schema')
    for key in ('exit_code','stdout_bytes','stderr_bytes'):number(process[key],integer=True)
    flag(process['oom_killed']);number(process['host_seconds'])
    need(process['stdout_bytes']+process['stderr_bytes']<=262144,'process_output_bound')
    finals=[row for row in events if type(row) is dict and row.get('event')=='result']
    need(len(finals)<=1,'duplicate_final_result')
    final=None if not finals else finals[0]
    stage='missing_driver_result' if final is None else final.get('stage')
    need(stage=='missing_driver_result' or stage in STAGES,'driver_stage')
    clean=(process['exit_code']==0 and process['oom_killed'] is False and process['stderr_bytes']==0
        and cleanup.get('exit_code')==0 and cleanup.get('oom_killed') is False
        and cleanup['running_before_cleanup'] is False and not failure_present)
    accepted=bool(clean and final is not None and final.get('ok') is True and stage=='complete')
    result={'format':'dashboard-paper18-worker-recovery-fresh-probe-v1','date_local':'2026-12-16',
        'timezone':'America/Denver','accepted':accepted,'full_prefix_recovery_accepted':accepted,
        'scope':'local Linux retained stopped-run full-service recovery using a read-only forensic adapter',
        'owner_id':'51406818-2224-4300-91ff-83fe73af40bd','run_id':'730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5',
        'native_protocol':18,'native_rpc_body_sha256':'68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a',
        'image_id':IMAGE,'runtime_source_sha256':RUNTIME_SHA,'lock_sha256':LOCK_SHA,
        'source_sha256':dict(CODE),'operator_sha256':OPERATOR_SHA,'input_manifest_sha256':INPUT_SHA,
        'health_connection_policy':dict(POLICY),'stage':stage,
        'quota':{'cpu':.5,'requested_memory_bytes':500000000,'effective_memory_bytes':499998720,'swap_bytes':0},
        'limits':{'first_input_open_through_settled_seconds':900,'host_seconds':1050,'bytes':134217728,'pages':4096,'economic_entries':1024},
        'process':{key:process[key] for key in ('exit_code','oom_killed','stdout_bytes','stderr_bytes','host_seconds')},
        'cleanup':{key:cleanup[key] for key in ('owned_label_verified','inspect_absence','label_inventory_empty',
            'stopped_before_removal','running_before_cleanup','exit_code','oom_killed')},
        'operator_failure_record_present':failure_present,
        'partial_peak_is_full_recovery_peak':accepted,
        'claims':{'hosted_acceptance':False,'fresh_native_authentication':False,'open_run_restart_acceptance':False,
            'unattended_continuity':False,'cold_cache_proven':False,'outside_vm_filesystem_cache_included':False,
            'outside_emulation_overhead_included':False,'baseline_subtracted':False,'profitability':False,
            'production_changes':False,'automatic_retry':False,'exclusive_reset_cause_proven':False},
        'private_receipt_sha256':{name:digest(value) for name,value in hashes.items()}}
    if final is not None:
        result['elapsed_seconds']=number(final['elapsed_seconds'])
        counts=final.get('validated_counts',{});result['verified_counts']=ints(counts,('verified_entries','accounts','held_positions'))
        result['resource_before']=resource(final.get('resource_before'));result['resource_after']=resource(final.get('resource_after'))
        result['reads']=read_counts(final.get('reads'));result['recovery']=recovery(final.get('recovery'))
        result['http']={**ints(final.get('http',{}),('health_samples','anonymous_status')),
                        **nums(final.get('http',{}),('max_health_seconds',))}
        result['observation']=observation(final.get('observation'))
        result['safe_exception_chain']=error_chain(final.get('safe_exception_chain',[]))
        if not accepted:
            reason=final.get('failure_reason')
            result['failure_reason']=reason if reason in FAILURES else 'unlisted_or_missing_fixed_driver_failure'
            if final.get('exception_type') is not None:result['exception_type']=exception_type(final['exception_type'])
            service_failure=final.get('service_last_failure')
            result['service_last_failure']=(None if service_failure is None else
                service_failure if service_failure in SERVICE_FAILURES else 'fixed_failure_unavailable')
    sample_peaks=[]
    for sample in samples:
        need(type(sample) is dict,'cgroup_sample_type')
        if sample.get('sample_unavailable') is True:continue
        sample_peaks.append(number(sample['memory_peak'],integer=True))
    result['cgroup_sampling']={'samples':len(samples),'available_samples':len(sample_peaks),
        'max_sampled_memory_peak_bytes':None if not sample_peaks else max(sample_peaks),
        'helpers_in_trial_cgroup':True,'baseline_subtracted':False}
    observed_peaks=list(sample_peaks)
    for key in ('resource_before','resource_after'):
        if result.get(key) is not None and 'memory_peak' in result[key]:observed_peaks.append(result[key]['memory_peak'])
    result['cgroup_sampling']['max_observed_memory_peak_bytes']=None if not observed_peaks else max(observed_peaks)
    result['cgroup_sampling']['observed_peak_scope']='maximum reported driver and host-sampler direct cgroup readings; an unsampled shutdown tail is not claimed'
    if accepted:
        need(result['elapsed_seconds']<=900 and process['host_seconds']<=1050,'accepted_elapsed_bound')
        need(result['verified_counts']=={'verified_entries':423,'accounts':8,'held_positions':2},'accepted_counts')
        need(final.get('runtime')=={'source_sha256':RUNTIME_SHA,'files':142,'lock_sha256':LOCK_SHA,
            'dependencies':51,'python':'3.12.14','machine':'x86_64','uid':10001},'accepted_runtime')
        policy=result['recovery'];reads=result['reads'];after=result['resource_after'];before=result['resource_before']
        need(policy is not None and policy['limit_reason'] is None and policy['elapsed_seconds']<=900
            and policy['fetched_wire_bytes']<=134217728 and policy['pages']<=4096
            and 423<=policy['replayed_entries']<=1024,'accepted_recovery')
        need(reads is not None and reads['mutation_attempts']==reads['provider_attempts']==0
            and reads['total_bytes']<=134217728 and reads['pages']<=4096 and reads['terminal_gets']>=3,'accepted_reads')
        need(after is not None and before is not None and after['memory_max']==before['memory_max']==499998720
            and after['memory_peak']<=after['memory_max'] and after['swap_max']==0
            and after['cpu_quota_us']*2==after['cpu_period_us']
            and after['memory_events']['oom_kill']==before['memory_events']['oom_kill'],'accepted_resources')
        need(bool(observed_peaks) and max(observed_peaks)<=499998720,'accepted_sampled_resources')
        obs=result['observation'];need(obs is not None,'accepted_observation')
        health=obs['health'];need(health['attempts']==health['responses']==health['validated_successes']
            and health['validated_successes']==result['http']['health_samples']>=1
            and health['anonymous_status_started'] is True and health['anonymous_status_observed']==401,'accepted_http')
        ring=health['last_eight_health_attempts']
        need(bool(ring) and [row['ordinal'] for row in ring]==list(range(max(1,health['attempts']-len(ring)+1),health['attempts']+1))
            and all(row['outcome']=='validated_success' and row['response_status']==200 for row in ring),'accepted_health_ring')
        need(obs['context']['service_phase']=='stopped' and obs['context']['initialized'] is True
            and obs['context']['verified_entries']==423,'accepted_terminal_context')
        expected_scope={'forensic_adapter':True,'fresh_native_authorization':False,'cloud_provider_calls':0,
            'native_writes':False,'checkpoint_import':False,'hosted_acceptance':False,'open_run_restart_acceptance':False,
            'cold_input_cache_proven':False,'service_interval_seconds':5,'source_interval_seconds':30,
            'terminal_unscored_assessments':8,'external_cgroup_sampler_included':True,'baseline_subtracted':False}
        scope=final.get('scope');need(type(scope) is dict and all(type(scope.get(key)) is type(value) and scope[key]==value
            for key,value in expected_scope.items()),'accepted_scope')
    result['proof']={'basis':'acceptance requires the pinned driver success branch; original/state bodies are not published',
        'full_423_entry_replay':accepted,'native_head_and_original_after_state_equal':accepted,
        'terminal_model_revision_424':accepted,'eight_accounts_two_held_positions':accepted,
        'eight_aborted_unscored_assessments':accepted,'no_database_or_provider_write':accepted,
        'checkpoint_import':False}
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=65536,'public_receipt_bound');return result,raw


def publish(outer):
    need(outer==OUTER and outer.resolve()==outer and outer.parent==ROOT/'ssl','exact_attempt_scope')
    info=outer.stat(follow_symlinks=False)
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==os.getuid() and stat.S_IMODE(info.st_mode)==0o700,'private_outer_metadata')
    # Read cleanup FIRST. No active event/input data is inspected before this
    # settled-owned-container proof exists. Missing records refuse publication.
    cleanup,cleanup_hash=read_owned(outer,'cleanup-original.json')
    need(cleanup.get('inspect_absence') is True and cleanup.get('label_inventory_empty') is True,'attempt_not_settled')
    names={'attempt':'attempt-original.json','container':'container-original.json','process':'process-original.json',
           'events':'events-original.json','samples':'cgroup-samples-original.json'}
    values={};hashes={'cleanup':cleanup_hash}
    for key,name in names.items():values[key],hashes[key]=read_owned(outer,name)
    failure_path=outer/'failure-original.json';failure_present=failure_path.exists()
    if failure_present:
        _,hashes['operator_failure']=read_owned(outer,'failure-original.json')
    result,raw=build_public(values['attempt'],values['container'],values['process'],cleanup,
        values['events'],values['samples'],hashes,failure_present=failure_present)
    need(DESTINATION.parent.resolve()==DESTINATION.parent,'public_destination_path')
    fd=os.open(DESTINATION,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
    with os.fdopen(fd,'wb') as stream:stream.write(raw)
    return {'accepted':result['accepted'],'public_receipt':str(DESTINATION),
            'sha256':hashlib.sha256(raw).hexdigest(),'stage':result['stage'],
            'elapsed_seconds':result.get('elapsed_seconds')}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outer',type=Path,required=True)
    parser.add_argument('--publish-reviewed',action='store_true')
    args=parser.parse_args()
    try:
        need(args.publish_reviewed,'explicit_reviewed_publish_required')
        summary=publish(args.outer)
    except Exception as error:
        summary={'published':False,'fixed_failure':str(error) if type(error) is PublishRefused else 'publisher_failed',
                 'exception_type':type(error).__name__ if type(error).__name__ in EXCEPTIONS else 'Exception'}
        print(json.dumps(summary,sort_keys=True));raise SystemExit(1)
    print(json.dumps(summary,sort_keys=True))
