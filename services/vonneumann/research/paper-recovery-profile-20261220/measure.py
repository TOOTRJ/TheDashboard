"""Profile the canonical cooperative reader and journal on a sealed public trace."""
from collections import Counter, defaultdict
from contextlib import contextmanager, ExitStack
import argparse
import asyncio
import json
import os
from pathlib import Path
import platform
import signal
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from generate import guard, root, digest, oracle, WORKER


def require(condition):
    if not condition:
        raise ValueError('replay_profile_invariant')


def open_fixture(directory, expected):
    directory = directory.resolve(strict=True)
    require(directory.name.startswith('dashboard-public-replay-') and directory.stat().st_uid == os.getuid())
    def read(name, sha, limit=128*1024*1024):
        path = directory/name
        require(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= limit)
        raw = path.read_bytes()
        require(digest(raw) == sha)
        return json.loads(raw)
    manifest = read('manifest.json', expected, 4096)
    require(manifest['generator'] == digest((HERE/'dense_fixture.py').read_bytes()))
    entries = [w.encode() for w in read('entries', manifest['entries'])]
    trajectory = read('trajectory', manifest['trajectory'])
    recipes = {(k, d): w.encode() for k, d, w in read('recipes', manifest['recipes'])}
    require(len(entries) == len(trajectory) == 244 and root(entries) == manifest['entry_root'])
    require(root(s.encode() for s, _ in trajectory) == manifest['state_root'])
    require(manifest['peak_held'] > 0 and trajectory[-1][1] == 'stop')
    return manifest, entries, trajectory, recipes


class Timings:
    """Nested inclusive timings. Only exclusive times can be added together."""
    def __init__(self):
        self.stats = defaultdict(Counter)
        self.stack = []
        self.kinds = defaultdict(Counter)
        self.cache = Counter()
        self.seen = set()

    @contextmanager
    def measure(self, label):
        current = [label, 0, 0]
        self.stack.append(current)
        wall, cpu = time.perf_counter_ns(), time.process_time_ns()
        try:
            yield
        finally:
            cpu = time.process_time_ns()-cpu
            wall = time.perf_counter_ns()-wall
            self.stack.pop()
            if self.stack:
                self.stack[-1][1] += wall
                self.stack[-1][2] += cpu
            self.stats[label].update(calls=1, wall_ns=wall, cpu_ns=cpu,
                exclusive_wall_ns=wall-current[1], exclusive_cpu_ns=cpu-current[2])

    def wrapper(self, original, label):
        def timed(*args, **kwargs):
            # Capture call-time pins at the same point as the uninstrumented API.
            work = original(*args, **kwargs)
            key = label
            if label == 'model':
                key = 'second_model' if any(item[0] == 'ledger' for item in self.stack) else 'first_model'
            if label == 'resolve':
                reader, kind, sha = args
                self.cache[kind + ('_hit' if (kind, sha) in reader._cache else '_miss')] += 1
            if label == 'numeric_decode':
                raw = args[0]
                self.stats[key]['bytes'] += len(raw)
                self.stats[key]['repeated_within_entry'] += int(raw in self.seen)
                self.seen.add(raw)
            def instrument():
                with self.measure(key):
                    value = yield from work
                    if label in ('numeric_encode', 'canonical_json'):
                        self.stats[key]['bytes'] += len(value)
                    return value
            return instrument()
        return timed

    def instrument(self, stack):
        from vonneumann.core import prospective_runtime as rt
        from vonneumann.core.prospective_artifacts import SourceRecipeReader
        from vonneumann.market import provider_acquisition_v3 as acquisition
        from vonneumann.research import prospective_ga_v3_model as model, numeric_wire
        for target, name, label in (
            (rt, '_replay_pinned_steps', 'witness_replay'),
            (rt, '_source_steps', 'source_resolution'),
            (SourceRecipeReader, '_resolve_steps', 'resolve'),
            (model, '_pinned_model_steps', 'model'),
            (model, '_series_steps', 'series'),
            (model.V3State, '_fork_steps', 'fork'),
            (model.V3State, 'to_dict_steps', 'state_decode'),
            (model.V3Candidate, 'validate_steps', 'candidate_validation'),
            (model.V3Candidate, 'value_steps', 'candidate_value'),
            (model.OfflineLedger, 'check_steps', 'ledger_preimage'),
            (model.OfflineLedger, '_accept_proof_steps', 'ledger'),
            (numeric_wire, 'decode_steps', 'numeric_decode'),
            (numeric_wire, 'encode_steps', 'numeric_encode'),
            (acquisition, 'canonical_steps', 'canonical_json'),
            (acquisition, 'read_json_steps', 'parse_json'),
        ):
            stack.enter_context(patch.object(target, name, self.wrapper(getattr(target, name), label)))


async def replay(directory, expected, instrument):
    from tests.test_prospective_source_v3 import OWNER, RUN
    from tests.test_prospective_runtime import MemoryJournal
    from vonneumann.core.prospective_artifacts import SourceRecipeReader
    from vonneumann.core.prospective_runtime import JournalEntry, ProspectiveRuntime
    from vonneumann.core.prospective_recovery import RecoveryBudget, RecoveryPolicy
    from vonneumann.server.runtime_identity import source_identity

    runtime_id = source_identity(WORKER)
    fixture, entries, trajectory, recipes = open_fixture(directory, expected)
    meter = Timings()
    reader = SourceRecipeReader(OWNER, RUN, lambda k, d: recipes[k, d])
    runtime = ProspectiveRuntime(OWNER, RUN, MemoryJournal(), reader)
    budget = RecoveryBudget(RecoveryPolicy())
    # One logical, in-memory recipe inventory and one journal row per page.
    budget.check(bytes=sum(map(len, recipes.values())), pages=1)
    checkpoints = 0
    def check():
        nonlocal checkpoints
        checkpoints += 1
        budget.check()
    runtime.begin_restore()
    with ExitStack() as stack:
        if instrument:
            meter.instrument(stack)
        for i, (wire, (state_sha, kind)) in enumerate(zip(entries, trajectory), 1):
            meter.seen.clear()
            start, cpu, calls = time.perf_counter_ns(), time.process_time_ns(), checkpoints
            budget.check(bytes=len(wire), pages=1, entries=1)
            with meter.measure('journal_decode'):
                entry = await JournalEntry.from_wire_async(wire, check=check)
            with meter.measure('runtime_restore'):
                await runtime.restore_page_async((entry,), check=check)
            wall, cpu = time.perf_counter_ns()-start, time.process_time_ns()-cpu
            require(runtime.sequence == i and runtime.head_sha256 == digest(wire))
            require(digest(runtime.state._V3State__wire) == state_sha and reader.cached_count <= 3)
            require(len(runtime._ledger._accepted) == 1 and entry.wire == wire)
            bucket = meter.kinds[kind]
            bucket.update(count=1, wall_ns=wall, cpu_ns=cpu, wire_bytes=len(wire), budget_checks=checkpoints-calls)
            bucket['max_ns'] = max(bucket['max_ns'], wall)
            if i == 1 or i % 40 == 0:
                print('observed', i, round(budget.to_dict()['elapsed_seconds'], 3), flush=True)
        runtime.finish_restore()
    require(oracle(runtime) == fixture['oracle'] and source_identity(WORKER) == runtime_id)
    state = runtime.state.to_dict()
    require(state['status'] == 'stopped' and state['engine']['generation'] == 1)
    require(len(state['accounts']) == 8)
    history = await runtime.history_async(check=check)
    completed = sum(a['status'] == 'completed' and a['selection_eligible']
                    for row in history for a in row['assessments'])
    require(completed == 8)
    budget.check()
    return {'format': 'public-dense-recovery-profile-v1', 'runtime': runtime_id, 'fixture_sha256': expected,
            'profiler_sha256': digest(Path(__file__).read_bytes()), 'reference': fixture,
            'instrumented': instrument, 'machine': platform.machine(), 'python': platform.python_version(),
            'public_synthetic': True, 'network_denied': True, 'hosted_qualification': False,
            'every_state_and_head_matched': True, 'whole_history_and_identities_matched': True,
            'completed_eligible': completed, 'held_at_stop': len(state['positions']),
            'generation': state['engine']['generation'], 'checkpoints': checkpoints,
            'budget': budget.to_dict(), 'by_kind': meter.kinds,
            'timings': meter.stats, 'resolver': meter.cache}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('manifest_sha256')
    parser.add_argument('output', type=Path)
    parser.add_argument('--instrument', action='store_true')
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode)
    signal.alarm(900)
    sys.addaudithook(guard)
    from tests.security_support import deny_network
    with deny_network():
        result = asyncio.run(replay(args.directory, args.manifest_sha256, args.instrument))
    with args.output.open('x') as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')
    print('elapsed', result['budget']['elapsed_seconds'], 'eligible', result['completed_eligible'])


if __name__ == '__main__':
    main()
