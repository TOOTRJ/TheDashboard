"""Publish an allowlisted resource receipt; never print raw private records."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat

ROOT = Path('/Users/redjester/Projects/Next/TheDashboard')
DESTINATION = ROOT / 'supabase/audits/2026-12-16-paper-worker-recovery-resource.json'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    info = path.lstat()
    need(path.resolve() == path and stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
         and stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink == 1
         and 0 < info.st_size <= 1024 * 1024, 'private_receipt_metadata')
    raw = path.read_bytes()
    need(len(raw) == info.st_size, 'private_receipt_size')
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def numeric_tree(value):
    need(type(value) is dict and len(value) <= 100, 'numeric_resource_schema')
    result = {}
    for key, item in value.items():
        need(type(key) is str and key.replace('_', '').replace('.', '').isalnum() and len(key) <= 80,
             'numeric_resource_key')
        if type(item) is dict:
            result[key] = numeric_tree(item)
        else:
            need(type(item) in (int, float) and -2**63 <= item < 2**63, 'numeric_resource_value')
            result[key] = item
    return result


def summarize(outer):
    need(outer.resolve() == outer and outer.parent == ROOT / 'ssl'
         and outer.name.startswith('paper18-recovery-quota-20261216-'), 'receipt_scope')
    attempt, attempt_hash = read(outer / 'trial-attempt-original.json')
    process, process_hash = read(outer / 'trial-process-original.json')
    cleanup, cleanup_hash = read(outer / 'trial-cleanup-original.json')
    events, events_hash = read(outer / 'trial-events-original.json')
    need(type(events) is list and len(events) <= 512, 'event_count')
    finals = [row for row in events if type(row) is dict and row.get('event') == 'result']
    need(len(finals) == 1, 'unique_result')
    final = finals[0]
    failure_exists = (outer / 'trial-failure-original.json').exists()
    accepted = (not failure_exists and final.get('ok') is True and process['exit_code'] == 0
                and process['oom_killed'] is False and cleanup.get('inspect_absence') is True
                and cleanup.get('label_inventory_empty') is True)
    result = {
        'format': 'dashboard-paper18-worker-recovery-resource-v1',
        'date_local': '2026-12-16', 'timezone': 'America/Denver',
        'accepted': accepted,
        'scope': 'attempted complete retained stopped-prefix local Linux service recovery with forensic storage',
        'owner_id': '51406818-2224-4300-91ff-83fe73af40bd',
        'run_id': '730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5',
        'native_protocol': 18,
        'native_rpc_body_sha256': '68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a',
        'image_id': attempt['image']['id'],
        'source_sha256': '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb',
        'input_manifest_sha256': attempt['input_manifest_sha256'],
        'source_files': attempt['code'],
        'selector_sha256': attempt['selector_sha256'],
        'operator_sha256': attempt['operator_sha256'],
        'quota': {'cpu': 0.5, 'requested_memory_bytes': 500000000,
                  'effective_memory_bytes': 499998720, 'swap_bytes': 0},
        'limits': {'first_input_open_through_shutdown_seconds': 900,
                   'host_deadline_seconds': 1050, 'bytes': 134217728,
                   'pages': 4096, 'economic_entries': 1024, 'checkpoint_import': False},
        'stage': final['stage'], 'elapsed_seconds': final['elapsed_seconds'],
        'full_prefix_recovery_accepted': accepted,
        'partial_peak_is_full_recovery_peak': False if not accepted else True,
        'verified_counts': numeric_tree(final['validated_counts']),
        'process': {key: process[key] for key in ('exit_code', 'oom_killed', 'host_seconds', 'stdout_bytes', 'stderr_bytes')},
        'cleanup': {key: cleanup[key] for key in ('owned_label_verified', 'inspect_absence', 'label_inventory_empty')},
        'claims': {'hosted_acceptance': False, 'fresh_native_authentication': False,
                   'open_run_restart_acceptance': False, 'unattended_continuity': False,
                   'cold_cache_proven': False, 'outside_vm_filesystem_cache_included': False,
                   'outside_emulation_overhead_included': False, 'profitability': False,
                   'production_changes': False, 'automatic_retry': False},
        'private_receipt_sha256': {'attempt': attempt_hash, 'process': process_hash,
                                   'events': events_hash, 'cleanup': cleanup_hash},
    }
    for key in ('resource_before', 'resource_after'):
        if final.get(key) is not None:
            result[key] = numeric_tree(final[key])
    if final.get('reads') is not None:
        result['reads'] = numeric_tree(final['reads'])
    if final.get('http') is not None:
        result['http'] = numeric_tree(final['http'])
    if final.get('recovery') is not None:
        recovery = final['recovery']
        result['recovery'] = {key: recovery[key] for key in (
            'method', 'checkpoint_import', 'max_seconds', 'max_bytes', 'max_pages',
            'max_entries', 'elapsed_seconds', 'fetched_wire_bytes', 'pages',
            'replayed_entries', 'limit_reason')}
    if not accepted:
        reason = final.get('failure_reason', 'missing_driver_failure_reason')
        need(type(reason) is str and reason.replace('_', '').isalnum() and len(reason) <= 100, 'failure_reason')
        result['failure_reason'] = reason
        for key in ('exception_type', 'service_last_failure'):
            value = final.get(key)
            need(value is None or (type(value) is str and value.replace('_', '').isalnum()
                                  and len(value) <= 100), 'failure_metadata')
            result[key] = value
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    need(len(raw) <= 65536, 'public_receipt_bound')
    with DESTINATION.open('xb') as stream:
        stream.write(raw)
    return {'accepted': accepted, 'public_receipt': str(DESTINATION),
            'sha256': hashlib.sha256(raw).hexdigest(), 'stage': final['stage'],
            'elapsed_seconds': final['elapsed_seconds']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--outer', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(summarize(args.outer), sort_keys=True))
