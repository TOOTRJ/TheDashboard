"""Isolated overhead controls for the synthetic trace, separate from replay timings."""
import asyncio
import json
from pathlib import Path
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from generate import guard
from measure import open_fixture, require
from recovery_progress import Progress, HEALTH_BEGIN, HEALTH_END, canonical, snapshot, MAX_PROGRESS


def progress_stream():
    progress = Progress()
    frames = [progress.frame('canonical_construction', 0, {})]
    for i in range(1, 182):
        at = min(900, i*5)
        progress.pages = min(423, i*3)
        progress.total, progress.longest = float(progress.pages), 1.0
        data = dict(verified_entries=progress.pages, recipe_originals=2178, retained_rolling_marks=915)
        context = dict(data, loop_lag={'max_lag_seconds': 4.5})
        for done in (False, True):
            health = {'ordinal': i, 'outcome': 'validated_success' if done else 'awaiting',
                      'context_before': context, 'context_after': context, 'request_seconds': .1}
            frames.append(progress.frame(HEALTH_END if done else HEALTH_BEGIN, at,
                {'health_attempt_ordinal': i, 'validated_health_successes': i-int(not done)},
                {'health_attempt': health}))
        if i % 4 == 0:
            frames.append(progress.frame('service_recovery', at, data))
    frames.append(progress.frame('final_verification', 900, data))
    require(len(frames) == MAX_PROGRESS)
    return b''.join(canonical(frame)+b'\n' for frame in frames)


def durations(operation):
    measured = []
    for _ in range(3):
        start = time.perf_counter_ns()
        operation()
        measured.append(time.perf_counter_ns()-start)
    return measured


async def controls(directory):
    from vonneumann.core.cooperative_work import run_async
    from vonneumann.core.prospective_runtime import _digest
    from vonneumann.core.prospective_recovery import RecoveryBudget, RecoveryPolicy
    baseline = json.loads((HERE/'baseline.json').read_bytes())
    constructor_start = time.perf_counter_ns()
    fixture, entries, _, recipes = open_fixture(directory, baseline['fixture_sha256'])
    read_and_validate = time.perf_counter_ns() - constructor_start
    require(fixture == baseline['reference'])
    pairs = [(entry, json.loads(entry)['candidate_wire'].encode()) for entry in entries]

    def hashes():
        last = None
        for raw, original in pairs:
            _digest(original)
            last = _digest(raw)
        require(last == fixture['oracle']['head'])

    progress = progress_stream()
    def parse_progress():
        frames = [json.loads(line) for line in progress.splitlines()]
        require(snapshot(frames)['highest_observed_entries'] == 423)

    def boundaries():
        for _ in range(25000):
            yield None

    samples = {}
    for label in ('sleep_only', 'sleep_and_budget'):
        samples[label] = []
        for _ in range(3):
            budget = RecoveryBudget(RecoveryPolicy())
            start = time.perf_counter_ns()
            await run_async(boundaries(), check=None if label == 'sleep_only' else budget.check)
            samples[label].append(time.perf_counter_ns() - start)
    return {'synthetic_only': True, 'hosted_qualification': False, 'fixture_sha256': baseline['fixture_sha256'],
        'runtime': json.loads((HERE/'repaired.json').read_bytes())['runtime']['sha256'],
        'recipe_count': len(recipes), 'fixture_open_and_validate_ns': read_and_validate,
        'hash_244_candidate_and_entry_pairs_ns': durations(hashes),
        'progress_frames': MAX_PROGRESS, 'progress_bytes': len(progress),
        'progress_emit_ns': durations(progress_stream), 'parse_and_snapshot_ns': durations(parse_progress),
        'empty_cooperative_boundaries': 25000, 'boundary_ns': samples}


if __name__ == '__main__':
    require(sys.flags.isolated and sys.dont_write_bytecode)
    signal.alarm(60)
    sys.addaudithook(guard)
    from tests.security_support import deny_network
    from vonneumann.server.runtime_identity import source_identity
    with deny_network():
        result = asyncio.run(controls(Path(sys.argv[1])))
        require(source_identity(HERE.parents[1])['sha256'] == result['runtime'])
    with Path(sys.argv[2]).open('x') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n')
