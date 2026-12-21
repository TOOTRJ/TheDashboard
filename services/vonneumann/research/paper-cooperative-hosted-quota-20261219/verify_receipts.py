"""Local eight-receipt consistency verifier; never read inputs or use network.

Model424/terminal/original-state equality are assertion-basis evidence from the
pinned2762 success branch, not state fields independently present in the DTO.
This is not remote attestation or native-authentication/MVP qualification.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[3]/'ssl/paper-cooperative-hosted-20261219-attempt01'
SEVEN = ('hosted-cleanup-original.json', 'hosted-process-original.json', 'hosted-attempt-original.json',
         'hosted-events-original.json', 'hosted-samples-original.json',
         'hosted-stdout-private.bin', 'hosted-stderr-private.bin')
FINAL = 'hosted-parent-verdict-original.json'
MAXIMUM = {name: 262144 if name.endswith('.bin') else 1048576 for name in (*SEVEN, FINAL)}
OPERATOR = 'c22bc951f6d10b6088451d6a33e3fff72cb5a0a4321dfa0d68677927e51a1518'  # Literal-only repin after final helper/CI review.
REVIEWED_HEAD = '54c5cbdfd8e1b8dcda7f6f711067911bbda0625c'
REVIEWED_CI_RUN = '50576934260'
PARENT_OPERATOR = 'fa3d8972dcdb80a5980baf3d3ec31b30ab978e02a91623fbc5832ec9a4ace670'
PARENT_VERIFIER = '33ccad098d2a80e7bcb59661d131831925f5d4ccf06ffcbc2af4b8ec710adc1b'
PINS = {'trial_cooperative.py': '2762b6a2b576fa2b4a04b592bd3be3c93e561563220a27c57f0ee7215e7dbf26',
        'adapter.py': '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
        'runtime-manifest.json': '6191a6cc905018c534708d48b1abfe81c99af5bd6eed4b2d03abd596d8e7bd7a'}
PACKAGE = '280991be94f37cd8ae1136a9471bafae3137c50449b6ee2189518018b4d0474e'
PACKAGE_MANIFEST = 'e05c6c088864eabd3905f021c1cf572b7ac93a393f0c8889ee521594a79ebc43'
TARGET = {'RAILWAY_PROJECT_ID': '38facb49-4de9-4d66-85aa-2861e0306dcf',
          'RAILWAY_ENVIRONMENT_ID': '9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
          'RAILWAY_SERVICE_ID': '8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
          'RAILWAY_DEPLOYMENT_ID': '6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
SOURCE = 'a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e'
APP_SOURCE = '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
LOCK = '35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'
SEAL = 'e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
PRIOR = {'first': '468dd332b466b6f63d203ef95583713662e69518d5db2532e3bec0092cbe3828',
         'attempt02': '23c1e0d40d13e6f8898b3b368071338baa222fad3e44c433aa34f73b5fa46f00'}
CAP = 499998720
STAGES = {'setup', 'input_validation', 'canonical_construction', 'service_recovery',
          'final_verification', 'complete', 'health_request_begin', 'health_request_complete'}
POLICY = {'method': 'full_original_verification_and_replay', 'checkpoint_import': False,
          'max_seconds': 900, 'max_bytes': 134217728, 'max_pages': 4096, 'max_entries': 1024}
SCOPE = {'forensic_adapter': True, 'fresh_native_authorization': False, 'cloud_provider_calls': 0,
         'native_writes': False, 'checkpoint_import': False, 'hosted_acceptance': False,
         'open_run_restart_acceptance': False, 'cold_input_cache_proven': False,
         'service_interval_seconds': 5, 'source_interval_seconds': 30, 'terminal_unscored_assessments': 8,
         'external_cgroup_sampler_included': True, 'baseline_subtracted': False,
         'whole_current_execution_cgroup': True, 'app_pid_cgroup_correlated': False, 'isolated_docker_claim': False}


class Refused(RuntimeError): pass


def need(value, reason):
    if not value: raise Refused(reason)


def canonical(value): return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
def sha(raw): return hashlib.sha256(raw).hexdigest()


def ready_pins():
    need(type(OPERATOR) is str and len(OPERATOR)==64 and OPERATOR!='0'*64
         and set(OPERATOR)<=set('0123456789abcdef')
         and type(REVIEWED_HEAD) is str and len(REVIEWED_HEAD)==40 and REVIEWED_HEAD!='0'*40
         and set(REVIEWED_HEAD)<=set('0123456789abcdef')
         and type(REVIEWED_CI_RUN) is str and REVIEWED_CI_RUN.isascii() and REVIEWED_CI_RUN.isdecimal(),
         'pending_reviewed_public_pins')


def strict(value, expected, reason):
    need(type(value) is type(expected), reason)
    if type(expected) is dict:
        need(set(value) == set(expected), reason)
        for key, item in expected.items(): strict(value[key], item, reason)
    else: need(value == expected, reason)


def uint(value, maximum=2**64-1, minimum=0):
    need(type(value) is int and minimum <= value <= maximum, 'numeric_field'); return value


def seconds(value, maximum=100000, strict_upper=False):
    need(type(value) in (int, float) and math.isfinite(value) and 0 <= value
         and (value < maximum if strict_upper else value <= maximum), 'time_field'); return value


def decode(raw):
    def unique(items):
        value = {}
        for key, item in items: need(key not in value, 'duplicate_json_key'); value[key] = item
        return value
    def integral(token): need(len(token) <= 20, 'numeric_token'); return int(token)
    def decimal(token): need(len(token) <= 64, 'numeric_token'); return seconds(float(token), 2**64)
    def invalid(_): raise Refused('nonfinite_json')
    return json.loads(raw, object_pairs_hook=unique, parse_int=integral, parse_float=decimal, parse_constant=invalid)


def secure_read(name):
    need(name in MAXIMUM, 'receipt_name')
    path = LOCAL/name; need(path.resolve(strict=True) == path, 'receipt_path')
    before = path.lstat()
    def identity(info): return (info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode,
                               info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    need(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid() and before.st_nlink == 1
         and stat.S_IMODE(before.st_mode) == 0o600 and 0 <= before.st_size <= MAXIMUM[name], 'receipt_metadata')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        need(identity(os.fstat(stream.fileno())) == identity(before), 'receipt_changed')
        raw = stream.read(MAXIMUM[name]+1); after = os.fstat(stream.fileno())
    need(len(raw) == before.st_size and identity(before) == identity(after) == identity(path.lstat()), 'receipt_changed')
    return raw


def resource(value, baseline_oom=None, parent=False):
    need(type(value) is dict, 'resource_schema')
    if parent:
        need(set(value) in ({'cpu_quota_us','cpu_period_us','memory_max','swap_max','memory_current','memory_peak','oom_kill'},
             {'cpu_quota_us','cpu_period_us','memory_max','swap_max','memory_current','memory_peak','oom_kill','parent_elapsed_seconds'}),
             'parent_resource_schema')
    for key, expected in {'cpu_quota_us': 50000, 'cpu_period_us': 100000, 'memory_max': CAP, 'swap_max': 0}.items():
        strict(value.get(key), expected, 'resource_limits')
    uint(value.get('memory_current'), CAP); uint(value.get('memory_peak'), CAP)
    if parent: oom = uint(value.get('oom_kill'))
    else:
        strict(value.get('memory_requested'), 500000000, 'resource_requested')
        strict(value.get('memory_rounding_delta'), -1280, 'resource_rounding')
        need(type(value.get('memory_events')) is dict, 'resource_events')
        oom = uint(value['memory_events'].get('oom_kill')); uint(value.get('process_peak_rss_bytes'))
        need(type(value.get('memory_stat')) is dict and type(value.get('cpu_stat')) is dict, 'resource_stat')
        for values in (value['memory_stat'], value['cpu_stat']):
            for item in values.values(): uint(item)
    if baseline_oom is not None: strict(oom, baseline_oom, 'oom_delta')
    return oom


def verify(loader=secure_read):
    ready_pins()
    def get(name):
        value = loader(name)
        need(type(value) is bytes and len(value) <= MAXIMUM[name], 'receipt_bound'); return value
    # Stop on unsettled cleanup before reading any other receipt contents.
    raw = {'hosted-cleanup-original.json': get('hosted-cleanup-original.json')}
    cleanup = decode(raw['hosted-cleanup-original.json']); need(type(cleanup) is dict, 'cleanup_schema')
    need(set(cleanup)=={'child_created','child_pid','reaped','group_absent','forced_kill','returncode'},'cleanup_schema')
    for key in ('child_created', 'reaped', 'group_absent'): strict(cleanup.get(key), True, 'cleanup_unsettled')
    strict(cleanup.get('forced_kill'), False, 'cleanup_forced_kill')
    strict(cleanup.get('returncode'), 0, 'child_exit'); uint(cleanup.get('child_pid'), 2**31-1, 2)
    raw[FINAL] = get(FINAL); verdict = decode(raw[FINAL]); need(type(verdict) is dict, 'parent_verdict_schema')
    need(set(verdict)=={'format','attempt','ok','fixed_reason','monitor_reason','whole_seconds',
        'prior_inventory_sha256','candidate_source_sha256','public_package_sha256','public_package_manifest_sha256',
        'parent_post_cleanup_sample','reviewed_head','reviewed_ci_run','events','stdout_bytes','stderr_bytes',
        'reaped','group_absent','all_seven_originals_verified','input_metadata_unchanged','prior_originals_unchanged',
        'automatic_retry','production_changes','receipt_sha256'},'parent_verdict_schema')
    for key, expected in {'format': 'paper18-cooperative-hosted-parent-verdict-v1', 'attempt': 1, 'ok': True,
        'fixed_reason': None, 'monitor_reason': None, 'prior_inventory_sha256': PRIOR,
        'reaped': True, 'group_absent': True, 'all_seven_originals_verified': True,
        'input_metadata_unchanged': True, 'prior_originals_unchanged': True,
        'automatic_retry': False, 'production_changes': 0,
        'candidate_source_sha256':SOURCE,'public_package_sha256':PACKAGE,
        'public_package_manifest_sha256':PACKAGE_MANIFEST,'reviewed_head':REVIEWED_HEAD,
        'reviewed_ci_run':REVIEWED_CI_RUN}.items(): strict(verdict.get(key), expected, 'parent_verdict')
    parent_seconds = seconds(verdict.get('whole_seconds'), 1050, True)
    for name in SEVEN:
        if name not in raw: raw[name] = get(name)
    hashes = {name: sha(raw[name]) for name in SEVEN}
    strict(verdict.get('receipt_sha256'), hashes, 'receipt_hash_binding')
    need(raw['hosted-stderr-private.bin'] == b'', 'stderr_present')
    documents = {name: decode(raw[name]) for name in SEVEN if name.endswith('.json')}
    for name,value in {**documents,FINAL:verdict}.items():
        need(raw[name]==canonical(value)+b'\n','noncanonical_receipt')
    attempt, process = documents['hosted-attempt-original.json'], documents['hosted-process-original.json']
    need(type(attempt) is type(process) is dict, 'attempt_process_schema')
    need(set(process)=={'reason','whole_seconds','stdout_bytes','stderr_bytes'},'process_schema')
    need(set(attempt)=={'format','parent_operator_sha256','candidate_files','candidate_bytes','deployed_app_source_sha256',
        'code_sha256','runtime_source_sha256','input_manifest_sha256','target','child_seconds','whole_seconds',
        'automatic_retry','app_pid_cgroup_correlated','readonly_root_claim','readonly_mount_claim','whole_current_cgroup',
        'peak_may_predate_attempt','baseline_subtracted','prior_inventory_sha256','public_package_sha256',
        'public_package_manifest_sha256','reviewed_head','reviewed_ci_run'},'attempt_schema')
    for key, expected in {'format': 'paper18-cooperative-hosted-attempt-v1', 'parent_operator_sha256': PARENT_OPERATOR,
        'code_sha256': PINS, 'runtime_source_sha256': SOURCE, 'input_manifest_sha256': SEAL,
        'target': TARGET, 'child_seconds': 900, 'whole_seconds': 1050, 'automatic_retry': False,
        'app_pid_cgroup_correlated': False, 'readonly_root_claim': False, 'readonly_mount_claim': False,
        'whole_current_cgroup': True, 'peak_may_predate_attempt': True, 'baseline_subtracted': False,
        'prior_inventory_sha256': PRIOR,'candidate_files':143,'candidate_bytes':2162536,
        'deployed_app_source_sha256':APP_SOURCE,'public_package_sha256':PACKAGE,
        'public_package_manifest_sha256':PACKAGE_MANIFEST,'reviewed_head':REVIEWED_HEAD,
        'reviewed_ci_run':REVIEWED_CI_RUN}.items(): strict(attempt.get(key), expected, 'attempt_binding')
    strict(process.get('reason'), None, 'process_reason')
    seconds(process.get('whole_seconds'), parent_seconds)
    for name, key in (('hosted-stdout-private.bin', 'stdout_bytes'), ('hosted-stderr-private.bin', 'stderr_bytes')):
        strict(process.get(key), len(raw[name]), 'process_stream_count')
        strict(verdict.get(key), len(raw[name]), 'parent_stream_count')
    stdout = raw['hosted-stdout-private.bin']; need(stdout.endswith(b'\n'), 'stdout_truncated')
    lines = stdout.splitlines(); need(0 < len(lines) <= 512 and all(0 < len(line) <= 65535 for line in lines), 'stdout_framing')
    events = [decode(line) for line in lines]
    need(stdout==b''.join(canonical(event)+b'\n' for event in events),'noncanonical_stdout')
    need(canonical(events) == canonical(documents['hosted-events-original.json']), 'stdout_event_binding')
    previous_elapsed = 0
    for event in events:
        need(type(event) is dict and event.get('event') in ('progress', 'result') and event.get('stage') in STAGES, 'event_schema')
        elapsed = seconds(event.get('elapsed_seconds'), 900)
        need(elapsed >= previous_elapsed, 'event_time_order'); previous_elapsed = elapsed
    finals = [event for event in events if event['event'] == 'result']
    need(len(finals) == 1 and finals[0] is events[-1], 'final_event_lifecycle')
    event = finals[0]; strict(event.get('stage'), 'complete', 'final_stage'); strict(event.get('ok'), True, 'child_result')
    need(set(event)=={'event','stage','elapsed_seconds','validated_counts','ok','runtime','recovery','reads',
        'resource_before','resource_after','staging','http','observation','scope'},'complete_event_schema')
    seconds(event['elapsed_seconds'], process['whole_seconds'])
    strict(event.get('validated_counts'), {'verified_entries': 423, 'accounts': 8, 'held_positions': 2}, 'canonical_counts')
    strict(verdict.get('events'), len(events), 'parent_event_count')
    expected_runtime = {'source_sha256': SOURCE, 'files': 143, 'lock_sha256': LOCK, 'dependencies': 51,
                        'python': '3.12.14', 'machine': 'x86_64', 'uid': 10001}
    strict(event.get('runtime'), expected_runtime, 'runtime_binding')
    strict(event.get('scope'), SCOPE, 'event_scope')
    recovery, reads = event.get('recovery'), event.get('reads')
    need(type(recovery) is type(reads) is dict, 'recovery_reads_schema')
    need(set(recovery)==set(POLICY)|{'limit_reason','replayed_entries','elapsed_seconds','fetched_wire_bytes','pages'},
         'recovery_schema')
    for key, expected in {**POLICY, 'limit_reason': None, 'replayed_entries': 423}.items(): strict(recovery.get(key), expected, 'recovery_policy')
    seconds(recovery.get('elapsed_seconds'),event['elapsed_seconds'])
    uint(recovery.get('fetched_wire_bytes'), 134217728, 1); uint(recovery.get('pages'), 4096, 1)
    wire, metadata_bytes = uint(reads.get('wire_bytes'), 134217728, 1), uint(reads.get('metadata_bytes'), 134217728, 1)
    need(set(reads)=={'calls','pages','wire_bytes','metadata_bytes','total_bytes','integrity_file_bytes',
        'terminal_gets','mutation_attempts','provider_attempts','elapsed_seconds'},'reads_schema')
    need(type(reads['calls']) is dict and 0<len(reads['calls'])<=64,'read_calls_schema')
    for name,count in reads['calls'].items():
        need(type(name) is str and name.isascii() and name.isidentifier() and len(name)<=64,'read_call_name');uint(count,4096)
    strict(sum(reads['calls'].values()),reads['pages'],'read_call_accounting')
    strict(reads.get('total_bytes'), wire+metadata_bytes, 'read_accounting'); uint(reads['total_bytes'], 134217728)
    uint(reads.get('pages'), 4096, 1); uint(reads.get('integrity_file_bytes'), minimum=1)
    uint(reads.get('terminal_gets'), minimum=3); seconds(reads.get('elapsed_seconds'),event['elapsed_seconds'])
    strict(reads.get('mutation_attempts'), 0, 'mutation_attempts'); strict(reads.get('provider_attempts'), 0, 'provider_attempts')
    samples = documents['hosted-samples-original.json']; need(type(samples) is list and 1 <= len(samples) <= 100, 'samples_schema')
    baseline_oom = resource(samples[0], parent=True)
    strict(baseline_oom,0,'initial_oom_kill')
    need('parent_elapsed_seconds' not in samples[0],'initial_sample_schema')
    previous_sample = 0;previous_peak=samples[0]['memory_peak']
    for sample in samples:
        resource(sample, baseline_oom, parent=True)
        need(sample['memory_peak']>=previous_peak,'sample_peak_reset');previous_peak=sample['memory_peak']
        if 'parent_elapsed_seconds' in sample:
            elapsed = seconds(sample['parent_elapsed_seconds'], 900)
            need(elapsed >= previous_sample, 'sample_time_order'); previous_sample = elapsed
        else:need(sample is samples[0],'sample_elapsed_missing')
    resource(event.get('resource_before'), baseline_oom); resource(event.get('resource_after'), baseline_oom)
    need(samples[0]['memory_peak']<=event['resource_before']['memory_peak']<=event['resource_after']['memory_peak'],
         'child_peak_reset')
    post=verdict.get('parent_post_cleanup_sample')
    need(type(post) is dict and set(post)=={'cpu_quota_us','cpu_period_us','memory_max','swap_max',
        'memory_current','memory_peak','oom_kill','parent_elapsed_seconds'},'post_cleanup_resource_schema')
    resource(post,baseline_oom,parent=True)
    post_elapsed=seconds(post['parent_elapsed_seconds'],parent_seconds)
    need(post_elapsed>=max(previous_sample,event['elapsed_seconds']),'post_cleanup_time_order')
    need(post['memory_peak']>=max([row['memory_peak'] for row in samples]
        +[event['resource_before']['memory_peak'],event['resource_after']['memory_peak']]),'post_cleanup_peak_reset')
    http = event.get('http'); need(type(http) is dict, 'http_schema')
    uint(http.get('health_samples'), minimum=1); seconds(http.get('max_health_seconds'), 900)
    strict(http.get('anonymous_status'), 401, 'anonymous_status')
    observation = event.get('observation'); need(type(observation) is dict, 'observation_schema')
    strict(observation.get('health_connection_policy'),
           {'max_connections': 100, 'max_keepalive_connections': 0, 'keepalive_expiry': 5.0}, 'health_connection_policy')
    context, health = observation.get('context'), observation.get('health')
    need(type(context) is type(health) is dict, 'observation_schema')
    for key, expected in {'initialized': True, 'verified_entries': 423, 'service_phase': 'stopped'}.items():
        strict(context.get(key), expected, 'settled_context')
    for key in ('attempts', 'responses', 'validated_successes'): strict(health.get(key), http['health_samples'], 'health_counts')
    for key, expected in {'active_ordinal': None, 'anonymous_status_started': True, 'anonymous_status_observed': 401}.items():
        strict(health.get(key), expected, 'settled_health')
    last_success = health.get('last_success'); need(type(last_success) is dict, 'settled_health')
    strict(last_success.get('ordinal'), http['health_samples'], 'settled_health')
    seconds(last_success.get('observed_end_elapsed_seconds'), event['elapsed_seconds'])
    staging = event.get('staging'); need(type(staging) is dict, 'staging_schema')
    for key, expected in {'contract': 'owned-cooperative-host-copies-v1', 'code_files': 3, 'input_files': 5,
        'runtime_files':143,'candidate_runtime_sha256':SOURCE,'expected_deployed_app_source_sha256':APP_SOURCE,
        'outer_mode': 448, 'leaf_mode': 365, 'file_mode': 292, 'probe_port': 8081,
        'root_readonly_claim': False, 'readonly_mount_claim': False, 'whole_cgroup_measurement': True,
        'app_pid_cgroup_correlated': False, 'other_same_cgroup_processes_excluded': False,
        'baseline_subtracted': False, 'before_after_identity_hash_verified': True,
        'post_replay_integrity_bytes': 105538478}.items(): strict(staging.get(key), expected, 'staging_proof')
    # Re-read the same bounded eight files; no receipt may change during review.
    for name in (*SEVEN,FINAL):need(get(name)==raw[name],'receipt_set_changed')
    return {'format': 'paper18-cooperative-local-verification-v1', 'resource_recovery_qualified': True,
        'durable_parent_verdict_verified': True, 'console_final_required': False, 'receipt_sha256': hashes,
        'parent_verdict_sha256': sha(raw[FINAL]), 'reviewed_operator_sha256': OPERATOR,
        'proof_basis': 'reviewed_2762_driver_success_branch_and_hash_bound_receipts',
        'candidate_source_sha256':SOURCE,'public_package_sha256':PACKAGE,
        'public_package_manifest_sha256':PACKAGE_MANIFEST,'code_sha256':PINS,
        'reviewed_head':REVIEWED_HEAD,'reviewed_ci_run':REVIEWED_CI_RUN,
        'parent_verifier_source_sha256':PARENT_VERIFIER,
        'model424_terminal_original_equality_checked_by_pinned_driver': True,
        'model_state_independently_present_in_receipts': False, 'prior_originals_rehashed_by_this_verifier': False,
        'parent_attests_prior_inventory': PRIOR, 'parent_seconds': parent_seconds, 'child_seconds': event['elapsed_seconds'],
        'verified_entries': 423, 'accounts': 8, 'held_positions': 2,
        'max_recorded_cgroup_peak_bytes': max([sample['memory_peak'] for sample in samples]
            + [event['resource_before']['memory_peak'], event['resource_after']['memory_peak'],post['memory_peak']]),
        'parent_post_cleanup_sample_verified':True,'recorded_peak_reset_detected':False,
        'cumulative_peak_may_predate_attempt': True, 'baseline_subtracted': False,
        'child_peak_rss_bytes': event['resource_after']['process_peak_rss_bytes'],
        'health_samples': http['health_samples'], 'max_health_seconds': http['max_health_seconds'],
        'public_package_rehashed_by_this_verifier':False,
        'runtime_manifest_file_independently_parsed_by_this_verifier':False,
        'fresh_native_authentication': False, 'mvp_ready': False, 'unattended_continuity': False,
        'profitability_assessed':False,'live_trading_authorized':False,'new_start_authorized':False}


def main():
    ready_pins()
    need(sys.flags.isolated and sys.dont_write_bytecode, 'isolated_verifier_required')
    need(LOCAL.resolve(strict=True) == LOCAL, 'local_directory_path')
    info = LOCAL.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700, 'local_directory_metadata')
    need({path.name for path in LOCAL.iterdir()} == set(MAXIMUM), 'eight_receipt_inventory')
    for name, expected in {**{name:pin for name,pin in PINS.items() if name!='runtime-manifest.json'},
                           'hosted_operator.py': OPERATOR}.items():
        need(sha((HERE/name).read_bytes()) == expected, 'reviewed_public_source_changed')
    return verify()


if __name__ == '__main__':
    try: result = main()
    except Refused as error:
        result = {'format': 'paper18-cooperative-local-verification-v1', 'resource_recovery_qualified': False, 'fixed_reason': str(error)}
    except BaseException:
        result = {'format': 'paper18-cooperative-local-verification-v1', 'resource_recovery_qualified': False, 'fixed_reason': 'receipt_verification_unavailable'}
    print(json.dumps(result, sort_keys=True, separators=(',', ':'), allow_nan=False), flush=True)
    raise SystemExit(0 if result['resource_recovery_qualified'] else 1)
