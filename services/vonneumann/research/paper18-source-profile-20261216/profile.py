"""One bounded native-arm64 synthetic source profile; never hosted acceptance.

The supervisor owns one child process group. Only the child imports the public
930-record fixture. Imports of this file and the small guard tests do not build
that fixture. Function timings are inclusive: nested measurements cannot be
added together as exclusive CPU attribution.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import selectors
import signal
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
WORKER = HERE.parents[1]
ROOT = WORKER.parents[1]
PYTHON = Path('/private/tmp/dashboard-paper-recovery-runtime-20261214-w1f0sw3p/venv/bin/python')
PARENT_SECONDS = 180
CHILD_SECONDS = 175
CLEANUP_RESERVE_SECONDS = 3
OPTIONAL_MIN_REMAINING_SECONDS = 30
MAX_EVENTS = 48
MAX_EVENT_BYTES = 12_288
MAX_CHILD_BYTES = 65_536
MAX_RECEIPT_BYTES = 81_920
SLOW_CALLS = 8
FORMAT = 'dashboard-paper18-source-profile-event-v1'
PHASES = ('fixture', 'direct_initial', 'direct_following', 'cold_marks',
          'warm_mark_hits', 'warm_history_initial', 'warm_history_following',
          'cold_store_load', 'cold_store_history_initial', 'cold_store_history_following')
UNITS = ('literal_recipe', 'freeze_records', 'derive_sampled_history',
         'derive_close_series', 'reader_mark', 'reader_history', 'reader_series')
COUNTS = ('marks', 'recipes', 'cache_count', 'wire_checks')
CLAIMS = {'synthetic_only': True, 'native_arm64': True, 'target_quota_acceptance': False,
          'actual_forensic_acceptance': False, 'hosted_acceptance': False,
          'full_service_recovery': False, 'exclusive_cpu_attribution': False,
          'deadline_responsiveness_proven': False}
PIN_PATHS = ('tests/security_support.py', 'tests/test_prospective_artifacts.py',
             'tests/test_prospective_source_v3.py', 'vonneumann/core/prospective_artifacts.py',
             'vonneumann/core/prospective_runtime.py', 'vonneumann/market/prospective_source_v3.py',
             'vonneumann/market/provider_acquisition_v3.py', 'vonneumann/market/provider_derivation_v3.py')


class Refused(RuntimeError):
    pass


def need(condition):
    if not condition:
        raise Refused('profile_refused')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def number(value):
    need(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1_000_000)


def counter(value, maximum=100_000):
    need(type(value) is int and 0 <= value <= maximum)


def validate_event(value):
    need(type(value) is dict and value.get('format') == FORMAT)
    kind = value.get('kind')
    if kind in ('phase_begin', 'phase_skip'):
        need(set(value) == {'format', 'kind', 'phase'} and value['phase'] in PHASES)
    elif kind == 'phase_complete':
        need(set(value) == {'format', 'kind', 'phase', 'wall_seconds', 'cpu_seconds', 'units', 'counts'})
        need(value['phase'] in PHASES)
        number(value['wall_seconds']); number(value['cpu_seconds'])
        need(type(value['units']) is list and len(value['units']) <= len(UNITS))
        seen = set()
        for unit in value['units']:
            need(type(unit) is dict and set(unit) == {'unit', 'calls', 'completed', 'failed',
                'wall_seconds', 'cpu_seconds', 'max_wall_seconds', 'max_cpu_seconds', 'slowest_eight'})
            name = unit['unit']; need(name in UNITS and name not in seen); seen.add(name)
            for key in ('calls', 'completed', 'failed'): counter(unit[key])
            need(unit['calls'] == unit['completed'] + unit['failed'])
            for key in ('wall_seconds', 'cpu_seconds', 'max_wall_seconds', 'max_cpu_seconds'): number(unit[key])
            need(type(unit['slowest_eight']) is list and len(unit['slowest_eight']) <= SLOW_CALLS)
            call_ids = set()
            for call in unit['slowest_eight']:
                need(type(call) is dict and set(call) == {'call', 'outcome', 'wall_seconds', 'cpu_seconds'})
                counter(call['call']); need(1 <= call['call'] <= unit['calls'] and call['call'] not in call_ids)
                call_ids.add(call['call']); need(call['outcome'] in ('complete', 'failed'))
                number(call['wall_seconds']); number(call['cpu_seconds'])
        need(type(value['counts']) is dict and set(value['counts']) == set(COUNTS))
        for count in value['counts'].values(): counter(count)
    elif kind == 'result':
        need(set(value) == {'format', 'kind', 'outcome', 'completed_phases'})
        need(value['outcome'] in ('complete', 'failed', 'time_budget'))
        need(type(value['completed_phases']) is list and len(value['completed_phases']) <= len(PHASES))
        need(len(set(value['completed_phases'])) == len(value['completed_phases']))
        need(all(phase in PHASES for phase in value['completed_phases']))
    else:
        raise Refused('profile_refused')
    return value


def bounded_event(value):
    validate_event(value)
    wire = canonical(value) + b'\n'
    need(len(wire) <= MAX_EVENT_BYTES)
    return wire


class Events:
    def __init__(self):
        self.events, self.total = [], 0
        self.active, self.completed, self.next_phase, self.finished = None, [], 0, False

    def add_line(self, raw):
        need(type(raw) is bytes and raw.endswith(b'\n') and len(raw) <= MAX_EVENT_BYTES)
        def pairs(items):
            result = {}
            for key, value in items:
                need(key not in result); result[key] = value
            return result
        value = json.loads(raw, object_pairs_hook=pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(Refused('profile_refused')))
        wire = bounded_event(value)
        need(raw == wire and len(self.events) < MAX_EVENTS and self.total + len(raw) <= MAX_CHILD_BYTES)
        need(not self.finished)
        kind = value['kind']
        if kind == 'phase_begin':
            need(self.active is None and self.next_phase < len(PHASES)
                 and value['phase'] == PHASES[self.next_phase])
            self.active = value['phase']
        elif kind == 'phase_complete':
            need(self.active == value['phase'])
            self.completed.append(self.active); self.active = None; self.next_phase += 1
        elif kind == 'phase_skip':
            need(self.active is None and 7 <= self.next_phase < len(PHASES)
                 and value['phase'] == PHASES[self.next_phase])
            self.next_phase += 1
        else:
            need(value['completed_phases'] == self.completed)
            if value['outcome'] == 'complete':
                need(self.active is None and self.next_phase == len(PHASES)
                     and self.completed[:7] == list(PHASES[:7]))
            self.finished = True
        self.events.append(value); self.total += len(raw)


class Meter:
    def __init__(self, emit):
        self.emit, self.units, self.completed = emit, {}, []

    def call(self, name, function, *args, **kwargs):
        need(name in UNITS)
        unit = self.units.setdefault(name, {'unit': name, 'calls': 0, 'completed': 0, 'failed': 0,
            'wall_seconds': 0.0, 'cpu_seconds': 0.0, 'max_wall_seconds': 0.0,
            'max_cpu_seconds': 0.0, 'slowest_eight': []})
        unit['calls'] += 1; ordinal = unit['calls']
        wall, cpu, outcome = time.perf_counter(), time.process_time(), 'failed'
        try:
            result = function(*args, **kwargs); outcome = 'complete'; return result
        finally:
            elapsed, used = time.perf_counter()-wall, time.process_time()-cpu
            unit['completed' if outcome == 'complete' else 'failed'] += 1
            unit['wall_seconds'] += elapsed; unit['cpu_seconds'] += used
            unit['max_wall_seconds'] = max(unit['max_wall_seconds'], elapsed)
            unit['max_cpu_seconds'] = max(unit['max_cpu_seconds'], used)
            unit['slowest_eight'].append({'call': ordinal, 'outcome': outcome,
                'wall_seconds': elapsed, 'cpu_seconds': used})
            unit['slowest_eight'].sort(key=lambda item: (-item['wall_seconds'], item['call']))
            del unit['slowest_eight'][SLOW_CALLS:]

    @contextmanager
    def phase(self, name, counts):
        need(name in PHASES and name not in self.completed)
        self.units = {}; self.emit({'format': FORMAT, 'kind': 'phase_begin', 'phase': name})
        wall, cpu = time.perf_counter(), time.process_time()
        yield
        self.emit({'format': FORMAT, 'kind': 'phase_complete', 'phase': name,
            'wall_seconds': time.perf_counter()-wall, 'cpu_seconds': time.process_time()-cpu,
            'units': list(self.units.values()), 'counts': counts()})
        self.completed.append(name)


def sources():
    paths = {name: WORKER/name for name in PIN_PATHS}
    paths['profile.py'] = HERE/'profile.py'
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}


def child_guard(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.fork', 'os.posix_spawn'):
        raise Refused('profile_refused')
    if event == 'open' and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0]))
        need('ssl' not in path.parts and not any(part.startswith('.env') for part in path.parts))


def profile_child():
    # No fixture or application module has been imported before this boundary.
    started = time.monotonic()
    sys.addaudithook(child_guard)
    sys.path.insert(0, str(WORKER))
    from tests.security_support import deny_network
    emit = lambda value: (sys.stdout.buffer.write(bounded_event(value)), sys.stdout.buffer.flush())
    meter = Meter(emit)
    try:
        with deny_network():
            import asyncio
            from unittest.mock import patch
            from uuid import UUID
            from tests.test_prospective_artifacts import literal_recipe, RecipeJournal
            from tests.test_prospective_source_v3 import OWNER, RUN, MARKET, PACKAGE, START, END
            from vonneumann.core import prospective_artifacts as artifacts
            from vonneumann.market import prospective_source_v3 as source
            marks, recipes, checks = [], {}, 0
            def counts(reader=None):
                return dict(marks=len(marks), recipes=len(recipes), wire_checks=checks,
                            cache_count=0 if reader is None else reader.cached_count)
            def remaining(): return CHILD_SECONDS-(time.monotonic()-started)
            def check(): need(remaining() > 0)
            def timed(name, function):
                def wrapper(*args, **kwargs):
                    return meter.call(name, function, *args, **kwargs)
                return wrapper
            original_reader = artifacts.SourceRecipeReader.__call__
            def read(reader, kind, digest):
                return meter.call('reader_'+kind, original_reader, reader, kind, digest)
            with (patch.object(source, 'freeze_records', timed('freeze_records', source.freeze_records)),
                  patch.object(source, 'derive_sampled_history', timed('derive_sampled_history', source.derive_sampled_history)),
                  patch.object(source, 'derive_close_series', timed('derive_close_series', source.derive_close_series)),
                  patch.object(artifacts.SourceRecipeReader, '__call__', read)):
                with meter.phase('fixture', counts):
                    for serial in range(930):
                        check(); mark, recipe = meter.call('literal_recipe', literal_recipe, serial)
                        marks.append(mark); recipes['mark', mark.sha256] = recipe.wire
                histories = []
                for name, window, start, end, serial in (
                    ('direct_initial', marks[:915], START, END, 0),
                    ('direct_following', marks[900:930], END-900, END+900, 1)):
                    check()
                    with meter.phase(name, counts):
                        window = tuple(window)
                        reference = source.SealReference(OWNER, RUN, MARKET, str(UUID(int=10_000+serial)),
                            source.record_set_digest(window),
                            max(int(mark.to_dict()['reference']['ingest_sequence']) for mark in window),
                            start, end, end*1_000_000+source.COMPLETION_MARGIN_US, PACKAGE)
                        history, recipe = artifacts.history_recipe(window, reference,
                            previous=None if not histories else histories[-1])
                        series, series_recipe = artifacts.series_recipe(history)
                        recipes['history', history.sha256] = recipe.wire
                        recipes['series', series.sha256] = series_recipe.wire
                        histories.append(history)
                reader = artifacts.SourceRecipeReader(OWNER, RUN, lambda kind, digest: recipes[kind, digest])
                for phase in ('cold_marks', 'warm_mark_hits'):
                    check()
                    with meter.phase(phase, lambda: counts(reader)):
                        for mark in marks:
                            check(); need(reader('mark', mark.sha256).wire == mark.wire); checks += 1
                for phase, history in zip(('warm_history_initial', 'warm_history_following'), histories):
                    check()
                    with meter.phase(phase, lambda: counts(reader)):
                        need(reader('history', history.sha256).wire == history.wire); checks += 1
                if remaining() < OPTIONAL_MIN_REMAINING_SECONDS:
                    for phase in PHASES[7:]: emit({'format': FORMAT, 'kind': 'phase_skip', 'phase': phase})
                else:
                    journal = RecipeJournal()
                    journal.rows = [{'sequence': index+1, 'kind': key[0], 'sha256': key[1], 'wire': wire}
                                    for index, (key, wire) in enumerate(recipes.items())]
                    store = artifacts.SourceRecipeStore(journal, OWNER, RUN)
                    with meter.phase('cold_store_load', lambda: counts(store.reader)):
                        asyncio.run(store.restore())
                    for phase, history in zip(PHASES[8:], histories):
                        check()
                        with meter.phase(phase, lambda: counts(store.reader)):
                            need(store.reader('history', history.sha256).wire == history.wire); checks += 1
            emit({'format': FORMAT, 'kind': 'result', 'outcome': 'complete', 'completed_phases': meter.completed})
            return 0
    except BaseException:
        emit({'format': FORMAT, 'kind': 'result', 'outcome': 'time_budget' if time.monotonic()-started >= CHILD_SECONDS else 'failed',
              'completed_phases': meter.completed})
        return 1


def finish_child(child, deadline):
    """Stop and reap only our exact child group before any receipt persistence."""
    if child is None:
        return {'started': False, 'reaped': True, 'exit_code': None, 'kill_sent': False}
    # Pipe EOF can precede waitpid observing normal interpreter exit briefly.
    if child.poll() is None:
        try: child.wait(timeout=max(.01, min(.2, deadline-time.monotonic())))
        except subprocess.TimeoutExpired: pass
    killed = child.poll() is None
    if killed:
        try: os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError: pass
    reaped = False
    try:
        child.wait(timeout=max(.01, min(2.0, deadline-time.monotonic())))
        reaped = True
    except subprocess.TimeoutExpired:
        pass
    for pipe in (child.stdout, child.stderr):
        if pipe is not None: pipe.close()
    return {'started': True, 'reaped': reaped, 'exit_code': child.returncode, 'kill_sent': killed}


def save_new(path, value):
    wire = canonical(value)+b'\n'; need(len(wire) <= MAX_RECEIPT_BYTES)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(wire); stream.flush(); os.fsync(stream.fileno())


def minimal_environment():
    return {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'LC_CTYPE': 'C',
            'PYTHONUTF8': '1', 'PYTHONCOERCECLOCALE': '0', 'PYTHONDONTWRITEBYTECODE': '1',
            'PYTHON_DOTENV_DISABLED': '1', 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1',
            '__CF_USER_TEXT_ENCODING': f'0x{os.getuid():X}:0x0:0x0'}


def run_once(directory):
    started = time.monotonic(); deadline = started+PARENT_SECONDS
    need(sys.version_info[:3] == (3, 12, 14) and sys.platform == 'darwin' and platform.machine() == 'arm64')
    need(Path(sys.executable).resolve() == PYTHON.resolve())
    need(directory.parent == Path('/private/tmp') and directory.name.startswith('dashboard-paper18-source-profile-20261216-'))
    directory.mkdir(mode=0o700)  # Existing attempts are never replaced or resumed.
    need(stat.S_IMODE(directory.stat().st_mode) == 0o700)
    pins = sources(); save_new(directory/'attempt.json', {'format': 'dashboard-paper18-source-profile-attempt-v1',
        'source_sha256': pins, 'parent_seconds': PARENT_SECONDS, 'child_seconds': CHILD_SECONDS})
    child = None; events = Events(); pending = b''; stderr_bytes = 0; failure = None; cleanup = None
    def interrupted(*_): raise InterruptedError()
    previous = {sig: signal.signal(sig, interrupted) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        child = subprocess.Popen([str(PYTHON), '-I', '-B', str(HERE/'profile.py'), '--child',
                                  str(os.getpid()), pins['profile.py']], cwd=WORKER,
                                 env=minimal_environment(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 start_new_session=True)
        with selectors.DefaultSelector() as selector:
            for pipe in (child.stdout, child.stderr):
                os.set_blocking(pipe.fileno(), False); selector.register(pipe, selectors.EVENT_READ)
            while selector.get_map():
                if time.monotonic() >= deadline-CLEANUP_RESERVE_SECONDS:
                    failure = 'parent_deadline'; break
                for key, _ in selector.select(timeout=min(.1, max(0, deadline-CLEANUP_RESERVE_SECONDS-time.monotonic()))):
                    chunk = os.read(key.fileobj.fileno(), 4096)
                    if not chunk:
                        selector.unregister(key.fileobj); continue
                    if key.fileobj is child.stderr:
                        stderr_bytes += len(chunk); raise Refused('profile_refused')
                    pending += chunk; need(len(pending) + events.total <= MAX_CHILD_BYTES)
                    while b'\n' in pending:
                        line, pending = pending.split(b'\n', 1); events.add_line(line+b'\n')
                    need(len(pending) <= MAX_EVENT_BYTES)
            need(not pending)
    except BaseException as error:
        if failure is None:
            failure = 'interrupted' if isinstance(error, (KeyboardInterrupt, InterruptedError)) else 'supervisor_refused'
    finally:
        # A failed receipt write must never strand this child.
        for sig in previous: signal.signal(sig, signal.SIG_IGN)
        cleanup = finish_child(child, deadline)
        for sig, handler in previous.items(): signal.signal(sig, handler)
    unchanged = sources() == pins
    elapsed = time.monotonic()-started
    if elapsed > PARENT_SECONDS and failure is None: failure = 'parent_deadline'
    result = {'format': 'dashboard-paper18-source-profile-result-v1', 'claims': CLAIMS,
        'python': '3.12.14', 'platform': 'darwin-arm64', 'timings_are_inclusive': True,
        'source_sha256': pins, 'source_unchanged': unchanged, 'elapsed_seconds': elapsed,
        'parent_seconds': PARENT_SECONDS, 'child_seconds': CHILD_SECONDS, 'stderr_bytes': stderr_bytes,
        'output_bytes': events.total, 'events': events.events, 'failure': failure, 'cleanup': cleanup,
        'completed': failure is None and cleanup['reaped'] and cleanup['exit_code'] == 0 and unchanged
                     and bool(events.events) and events.events[-1].get('outcome') == 'complete'}
    save_new(directory/'result.json', result)
    sys.stdout.buffer.write(canonical(result)+b'\n'); sys.stdout.buffer.flush()
    return 0 if result['completed'] else 1


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--child':
        need(os.getppid() == int(sys.argv[2]) and hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == sys.argv[3])
        return profile_child()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt-dir', type=Path, required=True)
    args = parser.parse_args()
    return run_once(args.attempt_dir)


if __name__ == '__main__':
    try: raise SystemExit(main())
    except (Exception, KeyboardInterrupt): raise SystemExit(2)
