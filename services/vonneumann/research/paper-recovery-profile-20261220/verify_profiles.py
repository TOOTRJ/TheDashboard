"""Cross-check the archived synthetic comparisons offline, without reading any originals."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
OLD = 'a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e'
NEW = '7ce0dcf9f798c7451e2ce6fdbf964802d91f628ffb814dad656ebfb6e26d48c9'
TRACE = '5a79a8d9042aa4fc0b434bce8373fe878ab6296fcc3fab4cc0ed24239f162e19'
EXTENDED = 'f376ae27437d189fd0bc22b892f3cf6e91dd942d74365ecd59630e632aac45d3'


def require(value):
    if not value:
        raise ValueError('inconsistent_profile')


def read(name):
    path = HERE/(name+'.json')
    require(path.resolve(strict=True) == path and path.stat().st_size <= 32768)
    return json.loads(path.read_bytes())


def inspect(profile, runtime, instrumented, count):
    require(profile['format'] == 'public-dense-recovery-profile-v1')
    require(profile['hosted_qualification'] is False and profile['public_synthetic'] is True)
    require(profile['network_denied'] is True and profile['instrumented'] is instrumented)
    require(profile['every_state_and_head_matched'] is True and profile['whole_history_and_identities_matched'] is True)
    require(profile['completed_eligible'] == 8 and profile['generation'] == 1)
    require(profile['runtime']['sha256'] == runtime and profile['reference']['runtime']['sha256'] == OLD)
    require(sha256(json.dumps(profile['reference'], sort_keys=True).encode()).hexdigest() == profile['fixture_sha256'])
    require(profile['reference']['oracle']['sequence'] == count and profile['reference']['peak_held'] > 0)
    budget = profile['budget']
    require(budget['replayed_entries'] == count and budget['pages'] == count + 1)
    require((budget['max_bytes'], budget['max_pages'], budget['max_entries'], budget['max_seconds'])
            == (134217728, 4096, 1024, 900))
    require(budget['limit_reason'] is None and budget['checkpoint_import'] is False)
    require(0 < budget['elapsed_seconds'] <= 900 and 0 < budget['fetched_wire_bytes'] <= budget['max_bytes'])
    kinds = profile['by_kind']
    require(kinds['stop']['count'] == kinds['bootstrap']['count'] == 1)
    require(sum(v['count'] for v in kinds.values()) == count)
    require(sum(v['budget_checks'] for v in kinds.values()) < profile['checkpoints'])
    require(all(0 < v['max_ns'] <= v['wall_ns'] and v['cpu_ns'] > 0 for v in kinds.values()))
    if instrumented:
        for label in ('first_model', 'second_model', 'ledger'):
            require(profile['timings'][label]['calls'] == count)
        require(profile['timings']['candidate_validation']['calls'] == 3*count)
        require(all(math.isfinite(v['wall_ns']) and 0 <= v['exclusive_wall_ns'] <= v['wall_ns']
                    for v in profile['timings'].values()))
    return budget['elapsed_seconds']


def verify():
    profiler = sha256((HERE/'measure.py').read_bytes()).hexdigest()
    generator = sha256((HERE/'dense_fixture.py').read_bytes()).hexdigest()
    results = {}
    for suffix in ('', '-plain'):
        before, after = read('baseline'+suffix), read('repaired'+suffix)
        for receipt in (before, after):
            require(receipt['profiler_sha256'] == profiler and receipt['reference']['generator'] == generator)
            require(receipt['fixture_sha256'] == TRACE and receipt['held_at_stop'] == 0)
        require(before['reference'] == after['reference'])
        require(before['machine'] == after['machine'] and before['python'] == after['python'])
        require(before['budget']['fetched_wire_bytes'] == after['budget']['fetched_wire_bytes'])
        require({k: (v['count'], v['wire_bytes']) for k, v in before['by_kind'].items()} ==
                {k: (v['count'], v['wire_bytes']) for k, v in after['by_kind'].items()})
        old = inspect(before, OLD, not suffix, 244)
        new = inspect(after, NEW, not suffix, 244)
        if not suffix:
            require(before['resolver'] == after['resolver'])
            require(before['timings']['numeric_decode']['calls'] - after['timings']['numeric_decode']['calls'] == 7*244)
        results['plain' if suffix else 'instrumented'] = round(100*(1-new/old), 2)
    quota = read('quota-incomplete')
    require(quota['local_quota_sha256'] == sha256((HERE/'local_quota.py').read_bytes()).hexdigest())
    require(quota['manifest_sha256'] == TRACE and quota['requested_runtime_sha256'] == NEW)
    require(quota['full_replay_verified'] is False and quota['hosted_qualification'] is False)
    require(quota['container_exit_code'] == 142 and quota['child_alarm_seconds'] == 900)
    require(quota['cleanup_verified'] is True and quota['final_count'] is None)
    require(quota['last_observed_is_final_count'] is False and quota['terminal_result_absent'] is True)
    require(quota['complete_stdout_samples'][-1]['matched_prefix'] == 80)
    extended = read('extended')
    require(extended['fixture_sha256'] == EXTENDED)
    require(extended['profiler_sha256'] == '69e7d005716a2f938b93b0dc050889de173c03aaa167b4c24d43daf054511b1f')
    require(extended['held_at_stop'] == extended['aborted_ineligible'] == 8)
    results['extended_seconds'] = round(inspect(extended, NEW, True, 423), 3)
    return results


def inspect_public_transitions(directory):
    """Check the expected generation and holdings directly on sealed public bytes."""
    require(sys.flags.isolated and sys.dont_write_bytecode)
    sys.path[:0] = [str(HERE), str(HERE.parents[1])]
    from generate import guard, digest, root
    sys.addaudithook(guard)
    directory = directory.resolve(strict=True)
    require(directory.name.startswith('dashboard-public-replay-'))
    def sealed(name, expected, maximum):
        path = directory/name
        require(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= maximum)
        raw = path.read_bytes()
        require(digest(raw) == expected)
        return json.loads(raw)
    manifest = sealed('manifest.json', EXTENDED, 4096)
    entries = sealed('entries', manifest['entries'], 128*1024*1024)
    require(len(entries) == 423 and root(e.encode() for e in entries) == manifest['entry_root'])
    from tests.security_support import deny_network
    with deny_network():
        from vonneumann.research import numeric_wire
        def original(sequence):
            row = json.loads(entries[sequence-1])
            candidate = row['candidate_wire'].encode()
            require(digest(candidate) == row['candidate_sha256'])
            value = numeric_wire.decode(candidate)
            return row['witness']['kind'], value['transition']['after'], value['history']
        action, replaced, history = original(243)
        require(action == 'decision' and replaced['engine']['generation'] == 1)
        require(len(history['selection']['offspring']) == len(history['assessments']) == 8)
        require(all(a['status'] == 'completed' and a['selection_eligible'] is True for a in history['assessments']))
        action, following, _ = original(245)
        require(action == 'decision' and following['engine']['generation'] == 1
                and following['engine']['cohort']['phase'] == 'evaluating')
        _, before, _ = original(422)
        action, stopped, history = original(423)
        require(action == 'control' and stopped['status'] == 'stopped')
        require(len(stopped['positions']) == 8 and len(history['assessments']) == 8)
        require(numeric_wire.encode(before['positions']) == numeric_wire.encode(stopped['positions']))
        require(all(a['status'] == 'aborted' and a['selection_eligible'] is False for a in history['assessments']))


if __name__ == '__main__':
    if len(sys.argv) == 2:
        inspect_public_transitions(Path(sys.argv[1]))
    print(json.dumps(verify()))
