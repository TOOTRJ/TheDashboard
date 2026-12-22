"""Check the four local synthetic receipts. No Docker or service is needed."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parent / 'paper-recovery-profile-20261220'
BASE = '7ce0dcf9f798c7451e2ce6fdbf964802d91f628ffb814dad656ebfb6e26d48c9'
CANDIDATE = '7a824c170b6d6552328073b71d8fe9d81289bacbce9696101e3b1c59fd6b3cfd'
IMAGE = 'sha256:b99ea5eafeb87a0cbc45ab321a0199e8c6a58157eec2768ac7d0250f06e0a5e6'
TRACES = {
    244: ('5a79a8d9042aa4fc0b434bce8373fe878ab6296fcc3fab4cc0ed24239f162e19', 45_790_138, 0),
    423: ('f376ae27437d189fd0bc22b892f3cf6e91dd942d74365ecd59630e632aac45d3', 75_021_692, 8),
}


def require(ok):
    if not ok:
        raise ValueError('native_profile_mismatch')


def read(path):
    require(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= 65536)
    return path.read_bytes()


def check(profile, version, count):
    manifest, wire_bytes, held = TRACES[count]
    require(profile['format'] == 'public-native-recovery-profile-v1')
    require(profile['profiler_sha256'] == sha256(read(HERE/'native.py')).hexdigest())
    require(profile['machine'] == 'aarch64' and profile['python'] == '3.12.14')
    require(profile['hosted_qualification'] is False and all(profile[key] is True for key in (
        'network_denied', 'instrumented', 'public_synthetic', 'every_state_and_head_matched',
        'whole_history_and_identities_matched')))
    require(profile['runtime'] == {'format': 'dashboard-runtime-public-source-v1', 'files': 143,
        'sha256': version, 'bytes': 2162940 if version == BASE else 2164880})
    reference = profile['reference']
    require(sha256(json.dumps(reference, sort_keys=True).encode()).hexdigest()
            == profile['fixture_sha256'] == manifest)
    require(reference['oracle']['sequence'] == count and profile['held_at_stop'] == held)
    require(profile['completed_eligible'] == profile['aborted_ineligible'] == 8
            and type(profile['generation']) is int and profile['generation'] == 1)
    budget = profile['budget']
    require(budget['method'] == 'full_original_verification_and_replay' and budget['checkpoint_import'] is False)
    require(budget['limit_reason'] is None and budget['fetched_wire_bytes'] == wire_bytes)
    require(budget['replayed_entries'] == count and budget['pages'] == count+1)
    require((budget['max_seconds'], budget['max_bytes'], budget['max_entries'], budget['max_pages'])
            == (900, 128*1024*1024, 1024, 4096))
    quota = profile['local_quota']
    require(quota['image'] == IMAGE and quota['cpu_max'] == '50000 100000')
    require(quota['memory_max'] == 499998720 and quota['swap_max'] == quota['oom_kill'] == 0)
    require(quota['cleanup_verified'] is True and quota['pinned_dependencies'] == 51)
    require(0 < quota['synthetic_tmpfs_bytes'] <= 100663296)
    require(0 < quota['process_peak_rss_bytes'] <= quota['memory_max'])
    require(0 < quota['memory_peak_including_public_tmpfs'] <= quota['memory_max'])
    elapsed = budget['elapsed_seconds']
    require(0 < elapsed <= 900 and elapsed <= quota['outer_seconds'] < 960)
    kinds = profile['by_kind']
    require(kinds['bootstrap']['count'] == kinds['stop']['count'] == 1)
    require(sum(row['count'] for row in kinds.values()) == count)
    require(sum(row['budget_checks'] for row in kinds.values()) < profile['checkpoints'])
    stats = profile['timings']
    require(all(stats[name]['calls'] == count for name in
        ('journal_decode', 'runtime_restore', 'first_model', 'second_model', 'ledger')))
    require(stats['candidate_validation']['calls'] == 3*count)
    require(stats['fork']['calls'] == 2*(count-1))
    require(stats['ledger_preimage' if version == BASE else 'ledger_wire']['calls'] == 6*count-2)
    for row in stats.values():
        for scale in ('cpu_ns', 'wall_ns'):
            require(0 <= row['exclusive_'+scale] <= row[scale] and math.isfinite(row[scale]))
    return elapsed, sum(v['cpu_ns'] for v in kinds.values()) / 1e9


def compare(before, after, count):
    old = check(before, BASE, count)
    new = check(after, CANDIDATE, count)
    require(before['reference'] == after['reference'] and before['resolver'] == after['resolver'])
    for key in ('count', 'wire_bytes'):
        require({k: v[key] for k, v in before['by_kind'].items()}
                == {k: v[key] for k, v in after['by_kind'].items()})
    for field, per_row in [('state_decode', 4), ('numeric_decode', 4), ('numeric_encode', 6)]:
        require(before['timings'][field]['calls'] - after['timings'][field]['calls'] == per_row*(count-1))
    # Speed is reported, never used to admit or discard a sample.
    return {name: round(100*(1 - new[i]/old[i]), 2)
            for i, name in enumerate(('elapsed_reduction_percent', 'entry_cpu_reduction_percent'))}


def verify():
    for path, pin in [
        (HERE/'baseline.json', 'c3f1de83d28265d42cda1dad348c37b58733fb8101bfa3bd362f193cfa16374c'),
        (HERE/'candidate.json', '119058ffac65a664cfa07a17f948776c5b1e697cb12da6e40f18bf93f3eec727'),
        (HERE/'extended-baseline.json', 'fc10c3989316caf1a99edf822865a14e35c8b6922f0dbe6da56f5bc74f5c3451'),
        (HERE/'extended.json', 'bb432debfafef7a432f195f5a1055a82e8057db5a79d1dc13b1e11649bc5d8a6'),
        (HERE/'native.py', 'cf0b9712f555eb3f6c49c9c9bea5cbeaa53c1a1324f2288c25f4181a987b971a'),
        (HERE/'native.Dockerfile', '7d7b429a8dccc8c94378a7ade3fce1f557ccb90223338aea7ceb05437eaad494'),
        (PROFILE/'generate.py', '711bf17e31ebb54b63980ed2d21e22e3ef72dbd2fd26e4a4a32eabf350b4ba27'),
        (PROFILE/'measure.py', 'e4e4ec6eb3b947f65fb8ff96b408af66f9ccf49e41cedca841c94088f3191cfa'),
    ]:
        require(sha256(read(path)).hexdigest() == pin)
    return {count: compare(json.loads(read(HERE/baseline)), json.loads(read(HERE/candidate)), count)
            for count, baseline, candidate in [(244, 'baseline.json', 'candidate.json'),
                                                (423, 'extended-baseline.json', 'extended.json')]}


if __name__ == '__main__':
    require(sys.flags.isolated and sys.dont_write_bytecode)
    print(json.dumps(verify(), sort_keys=True))
