#!/usr/bin/env python3
"""Reproducible synthetic-kernel/replay and OPTIONAL owned PostgreSQL measurements.

No application environment, existing database, provider or cloud API is used.
The real mathematical kernel runs the maintained literal provider-clock fixture.
Measurements are representative source-bound evidence, never admitted maxima.
"""
from __future__ import annotations
import argparse
import asyncio
import base64
import hashlib
import json
from pathlib import Path
import platform
import resource
import sys
import time

WORKER = Path(__file__).resolve().parents[1]
ROOT = WORKER.parents[1]


async def kernel_trace(*, held_prefix=False, native_uuid4=False, account_loss_bps=None):
    from tests.security_support import deny_network
    with deny_network():
        from tests import test_prospective_runtime as fixture
        from tests import test_prospective_source_v3 as observations
        from tests import test_prospective_ga_v3_model as inputs
        from vonneumann.core.prospective_runtime import ProspectiveRuntime
        from vonneumann.market import prospective_source_v3 as source
        from uuid import UUID, uuid4
        fixture.ProspectiveRuntimeTests.setUpClass()
        case = fixture.ProspectiveRuntimeTests()
        case.setUp()
        if account_loss_bps is not None:
            from dataclasses import replace
            case.config = replace(case.config, account_loss_bps=account_loss_bps)
        if native_uuid4:
            async def commit(candidate):
                case.serial += 1
                return await case.runtime.submit(candidate, command_id=str(uuid4()))
            case.commit = commit
        try:
            await case.bootstrap()
            history, all_marks = case.initial_history, list(case.marks)
            trajectory = ('100', '80', '120', '100', '120', '80', '120', '100', '120')
            position_counts = []
            for bar, price in enumerate(trajectory):
                series = None
                if bar:
                    added = tuple(observations.mark(index, price=trajectory[bar-1])
                        for index in range(915+(bar-1)*15, 915+bar*15))
                    all_marks.extend(added)
                    end = observations.END+bar*900
                    history = source.derive_sampled_history(observations.seal(tuple(all_marks[-30:]),
                        start=end-1800, end=end, seal_id=str(UUID(int=100_000+bar))),
                        previous=history, expected_previous_sha256=history.sha256)
                    series = source.derive_close_series(history, expected_history_sha256=history.sha256)
                for later in (False, True):
                    observation = observations.mark(915+bar*15+int(later), price=price)
                    await case.observe(observation, history=history if bar and not later else None,
                        series=series if bar and not later else None)
                    position_counts.append(len(case.runtime.state.to_dict()['positions']))
                    if held_prefix and position_counts[-1] == 8:
                        return {'entries': tuple(case.journal.rows), 'runtime': case.runtime,
                            'artifacts': dict(case.artifacts), 'config': case.config,
                            'last_observation': observation, 'serial': case.serial,
                            'owner_id': observations.OWNER, 'run_id': observations.RUN}
            generation = case.runtime.state.to_dict()['engine']['generation']
            # Genuine no-new-data terminal command after the last original mark.
            last = observation.to_dict()
            event = int(last['reference']['available_at_upper_us'])+1_000_000
            mono = int(last['original_observation_clock']['monotonic_us'])+2_000_000
            terminal = case.runtime.prepare_control('stop', inputs.new_inputs(event, mono,
                serial=1000, generation=generation+1))
            await case.commit(terminal)
            entries = tuple(case.journal.rows)
            before = time.perf_counter(); cpu = time.process_time()
            replay = ProspectiveRuntime(observations.OWNER, observations.RUN, fixture.MemoryJournal(),
                lambda kind, digest: case.artifacts[kind, digest])
            restored = replay.restore(entries)
            elapsed, cpu_seconds = time.perf_counter()-before, time.process_time()-cpu
            if restored.to_dict() != case.runtime.state.to_dict() or replay.history != case.runtime.history:
                raise RuntimeError('representative_replay_changed_original_state')
            kinds = {}
            for entry in entries:
                kind = entry.to_dict()['witness']['kind']
                kinds.setdefault(kind, []).append(len(entry.wire))
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            summary = {'format': 'dashboard-paper-capacity-measurement-v1',
                'python': platform.python_version(), 'platform': platform.platform(),
                'network': 'denied', 'production_writes': False, 'representative_only': True,
                'warmup_minutes': 915, 'generations': generation,
                'journal_entries': len(entries), 'journal_wire_bytes': sum(len(row.wire) for row in entries),
                'journal_max_wire_bytes': max(len(row.wire) for row in entries),
                'journal_by_kind': {kind: {'count': len(values), 'bytes': sum(values), 'max_bytes': max(values)}
                    for kind, values in sorted(kinds.items())},
                'max_observed_positions': max(position_counts),
                'replay_seconds': round(elapsed, 6), 'replay_cpu_seconds': round(cpu_seconds, 6),
                'replay_state_and_history_equal': True,
                'peak_process_rss_bytes': rss if sys.platform == 'darwin' else rss*1024,
                'rss_scope': 'complete_fixture_generation_and_replay_process',
                'history_fixture_is_native_admission': False,
                'terminal_wire_bytes': len(entries[-1].wire),
                'terminal_after_status': restored.to_dict()['status'],
                'wire_sha256': hashlib.sha256(b''.join(entry.wire for entry in entries)).hexdigest()}
            return summary, entries
        finally:
            case.doCleanups()


async def genuine_held_prefix(*, native_uuid4=False, account_loss_bps=None):
    """Shared literal eight-held-position fixture; no state cast or native write.

    Returns actual original entries and public sealed artifacts for independent
    native/terminal tests. No TestCase class is exported for suite discovery.
    """
    return await kernel_trace(held_prefix=True, native_uuid4=native_uuid4,
        account_loss_bps=account_loss_bps)


async def dense_kernel_trace(sample_count):
    """Genuine 30-second observations with BOTH model phases, never sparse bars.

    This more expensive benchmark uses the same public source constructors and
    exact mathematical kernel. All 915 warmup minutes remain literal originals;
    no evaluation span, protective check or history-completion rule is shortened.
    """
    if type(sample_count) is not int or sample_count not in (120, 121, 240, 241):
        raise ValueError('one_or_two_full_hours_required')
    from tests.security_support import deny_network
    with deny_network():
        from tests import test_prospective_runtime as fixture
        from tests import test_prospective_source_v3 as observations
        from tests import test_prospective_ga_v3_model as inputs
        from vonneumann.market import prospective_source_v3 as source
        from uuid import UUID
        fixture.ProspectiveRuntimeTests.setUpClass()
        case = fixture.ProspectiveRuntimeTests(); case.setUp()
        try:
            await case.bootstrap()
            all_marks = list(case.marks); history = case.initial_history
            history_end = observations.END; prior = None; held = 0
            trajectory = ('100', '80', '120', '100', '120', '80', '120', '100', '120')
            for step in range(sample_count):
                price = trajectory[min(step//30, len(trajectory)-1)]
                if prior is None:
                    observation = observations.mark(915, price=price)
                else:
                    old = prior.to_dict()
                    observation = inputs.subsecond_mark(prior, delta=30_000_000,
                        identity=1_000_000+step*10, sequence=916+step,
                        price=price, block=int(old['block_ref'])+1,
                        source_second=int(old['estimated_source_second'])+30)
                all_marks.append(observation)
                accepted = int(observation.to_dict()['reference']['accepted_at_us'])
                completed = ((accepted-source.COMPLETION_MARGIN_US)//1_000_000//900)*900
                series = None; changed_history = None
                if completed > history_end:
                    if completed != history_end+900: raise RuntimeError('dense_fixture_gap')
                    selected = tuple(mark for mark in all_marks
                        if (completed-1800)*1_000_000 <= int(mark.to_dict()['reference']['accepted_at_us'])
                        < completed*1_000_000)
                    history = source.derive_sampled_history(observations.seal(selected,
                        start=completed-1800, end=completed,
                        seal_id=str(UUID(int=2_000_000+step))), previous=history,
                        expected_previous_sha256=history.sha256)
                    series = source.derive_close_series(history, expected_history_sha256=history.sha256)
                    changed_history, history_end = history, completed
                await case.observe(observation, history=changed_history, series=series)
                held = max(held, len(case.runtime.state.to_dict()['positions']))
                prior = observation
            entries = tuple(case.journal.rows)
            before = time.perf_counter(); cpu = time.process_time()
            replay = case.fresh(); replay.restore(entries)
            replay_wall, replay_cpu = time.perf_counter()-before, time.process_time()-cpu
            if (replay.state.to_dict() != case.runtime.state.to_dict()
                or replay.history != case.runtime.history):
                raise RuntimeError('dense_replay_changed_original')
            by_kind = {}
            for entry in entries:
                by_kind.setdefault(entry.to_dict()['witness']['kind'], []).append(len(entry.wire))
            return {'format': 'dashboard-dense-paper-capacity-measurement-v1',
                'python': platform.python_version(), 'platform': platform.platform(),
                'network': 'denied', 'production_writes': False, 'representative_only': True,
                'warmup_minutes': 915, 'sampling_interval_seconds': 30,
                'fresh_samples': sample_count, 'protective_checks': sample_count,
                'decision_checks': sample_count, 'configured_sample_budget_hours': sample_count/120,
                'observed_first_to_last_seconds': (sample_count-1)*30,
                'generations': case.runtime.state.to_dict()['engine']['generation'],
                'journal_entries': len(entries), 'journal_wire_bytes': sum(len(row.wire) for row in entries),
                'journal_max_wire_bytes': max(len(row.wire) for row in entries),
                'journal_by_kind': {kind: {'count': len(values), 'bytes': sum(values), 'max_bytes': max(values)}
                    for kind, values in sorted(by_kind.items())},
                'max_observed_positions': held, 'replay_seconds': round(replay_wall, 6),
                'replay_cpu_seconds': round(replay_cpu, 6), 'replay_state_and_history_equal': True,
                'wire_sha256': hashlib.sha256(b''.join(entry.wire for entry in entries)).hexdigest()}, entries
        finally:
            case.doCleanups()


async def rescue_overhead():
    """Measure the real paired-submit path on a genuine eight-held prefix.

    The supplied clocks remain literal fixture clocks, not a claim about hosted
    freshness. Source construction and prefix restore are excluded from timing.
    """
    from tests.security_support import deny_network
    with deny_network():
        from tests import test_prospective_ga_v3_model as inputs
        from tests.prospective_v18_support import NativeJournal
        from vonneumann.core.prospective_runtime import ProspectiveRuntime
        from vonneumann.core.prospective_terminal import prepare_rescue
        from uuid import uuid4
        prefix = await genuine_held_prefix(native_uuid4=True)
        observation = inputs.subsecond_mark(prefix['last_observation'], delta=1_000_000,
            identity=8_000_000, sequence=10000)
        artifacts = dict(prefix['artifacts']); artifacts['mark', observation.sha256] = observation
        rows = []
        for paired in (False, True):
            journal = NativeJournal(prefix['entries'])
            runtime = ProspectiveRuntime(prefix['owner_id'], prefix['run_id'], journal,
                lambda kind, digest: artifacts[kind, digest])
            runtime.restore(prefix['entries'])
            generation = runtime.state.to_dict()['engine']['generation']+1
            ordinary_inputs = inputs.inputs_for_mark(observation, serial=2000, generation=generation)
            def rescue_factory(shadow, entry):
                original = ordinary_inputs
                clock = inputs.new_inputs(original.event_us+1_000_000,
                    original.clock.monotonic_us+1_000_000, serial=3000, generation=generation)
                return prepare_rescue(shadow, clock)
            wall, cpu = time.perf_counter(), time.process_time()
            candidate = runtime.prepare_protective(observation, inputs=ordinary_inputs)
            await runtime.submit(candidate, command_id=str(uuid4()),
                rescue_factory=rescue_factory if paired else None)
            rows.append({'paired_rescue': paired,
                'seconds': round(time.perf_counter()-wall, 6),
                'cpu_seconds': round(time.process_time()-cpu, 6),
                'economic_entry_bytes': len(journal.rows[-1].wire),
                'rescue_wire_bytes': 0 if journal.rescue is None else len(journal.rescue['wire']),
                'accounted_bytes': journal.accounted})
        return {'format': 'dashboard-rescue-submit-measurement-v1',
            'network': 'denied', 'database_writes': False, 'production_writes': False,
            'representative_only': True, 'python': platform.python_version(),
            'platform': platform.platform(), 'held_positions': 8,
            'timing_scope': 'one_protective_prepare_and_submit_after_prefix_restore',
            'actual_submit_rescue_factory_used': True, 'variants': rows,
            'source_sha256': {name: hashlib.sha256((WORKER/name).read_bytes()).hexdigest()
                for name in ('vonneumann/core/prospective_runtime.py',
                    'vonneumann/core/prospective_terminal.py')}}


async def history_publication():
    """Measure the real feed publication path with a warm original-mark cache.

    Native seal/recipe calls return exact in-memory fixture originals. Database,
    provider and scheduling latency are excluded, so this is a CPU/path probe.
    """
    from tests.security_support import deny_network
    with deny_network():
        from tests import test_provider_recorded_transport_v3 as provider
        from tests import test_prospective_source_v3 as observations
        from tests import test_prospective_ga_v3_model as inputs
        from tests.test_prospective_source_feed import SourceJournal
        from vonneumann.core.prospective_artifacts import SourceRecipeStore
        from vonneumann.server.prospective_source_feed import ProspectiveSourceFeed
        from vonneumann.market import prospective_source_v3 as source
        journal = SourceJournal(); binding = provider.prepared().binding
        store = SourceRecipeStore(journal, binding.owner_id, binding.run_id)
        def no_provider(): raise RuntimeError('history_measurement_must_not_collect')
        feed = ProspectiveSourceFeed(binding, observations.PACKAGE, journal, store,
            no_provider, interval_seconds=30)
        def minute(index):
            first = observations.mark(index,
                accepted=(observations.START+index*60+10)*1_000_000,
                price='100', block=348004023+index*2,
                sequence=index*2+1, identity=10_000_000+index*100)
            second = inputs.subsecond_mark(first, delta=30_000_000,
                identity=20_000_000+index*100, sequence=index*2+2,
                block=348004024+index*2,
                source_second=int(first.to_dict()['estimated_source_second'])+30)
            return first, second
        feed._marks = [mark for index in range(915) for mark in minute(index)]
        for mark in feed._marks: feed._mark_clock(mark)
        outcomes = []
        for label, end in (('first_915_minute_publication', observations.END),
                ('following_15_minute_publication', observations.END+900)):
            if outcomes:
                for index in range(915, 930):
                    for mark in minute(index):
                        feed._marks.append(mark); feed._mark_clock(mark)
            journal.seal_clock = end*1_000_000+source.COMPLETION_MARGIN_US
            wall, cpu = time.perf_counter(), time.process_time()
            history, series = await feed._history_update(journal.seal_clock)
            elapsed, cpu_seconds = time.perf_counter()-wall, time.process_time()-cpu
            if history is None or series is None:
                raise RuntimeError('complete_history_publication_refused')
            outcomes.append({'phase': label, 'seconds': round(elapsed, 6),
                'cpu_seconds': round(cpu_seconds, 6), 'observed_minutes': int(history.to_dict()['range']['observed_minutes']),
                'history_original_bytes': len(journal.artifacts['history', history.sha256]['wire']),
                'series_original_bytes': len(journal.artifacts['series', series.sha256]['wire']),
                'retained_mark_cache': len(feed._marks)})
        await feed.close()
        return {'format': 'dashboard-history-publication-measurement-v1',
            'python': platform.python_version(), 'platform': platform.platform(),
            'network': 'denied', 'native_responses': 'exact_in_memory_originals',
            'database_writes': False, 'production_writes': False, 'sampling_seconds': 30,
            'initial_mark_count': 1830, 'provider_requests': 0,
            'source_clock_is_literal_fixture': True, 'warm_mark_bookkeeping_cache': True,
            'measurements': outcomes}


PHYSICAL_SQL = """SELECT coalesce(jsonb_agg(jsonb_build_object(
 'table',c.relname,'heap_bytes',pg_relation_size(c.oid),'table_bytes',pg_table_size(c.oid),
 'index_bytes',pg_indexes_size(c.oid),'toast_bytes',CASE WHEN c.reltoastrelid=0 THEN 0
 ELSE pg_total_relation_size(c.reltoastrelid) END,'total_bytes',pg_total_relation_size(c.oid))
 ORDER BY c.relname),'[]'::jsonb)::text FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 WHERE n.nspname='vn_paper_v6' AND c.relkind='r'"""


def physical_snapshot(db):
    rows = json.loads(db.scalar(PHYSICAL_SQL))
    for row in rows:
        if (any(type(row[key]) is not int or row[key] < 0 for key in
            ('heap_bytes', 'table_bytes', 'index_bytes', 'toast_bytes', 'total_bytes'))
            or row['total_bytes'] != row['table_bytes']+row['index_bytes']
            or row['table_bytes'] < max(row['heap_bytes'], row['toast_bytes'])):
            raise RuntimeError('physical_storage_measurement_inconsistent')
    return rows


def insert_fixture_entries(db, entries):
    """Admin-only disposable fixture inserts, not production native acceptance."""
    values = []
    for entry in entries:
        row = entry.to_dict()
        # Values are public UUIDs/hashes and standard base64 from literal bytes.
        from uuid import UUID
        for key in ('owner_id', 'run_id', 'command_id'):
            if str(UUID(row[key])) != row[key]: raise RuntimeError('fixture_scope_invalid')
        values.append("('%s','%s','%s',%d,'%s',decode('%s','base64'))" %
            (row['owner_id'], row['run_id'], row['command_id'], int(row['sequence']),
            entry.sha256, base64.b64encode(entry.wire).decode()))
    db.sql('INSERT INTO vn_paper_v6.entries(owner_id,run_id,command_id,sequence,sha256,wire) VALUES '
        + ','.join(values)+';', timeout=30)


def measure_physical(entries):
    from tests.postgres import harness
    with harness.IsolatedPostgres() as db:
        for name in ('20261117010000_vonneumann_paper_v6.sql',
                '20261118010000_vonneumann_paper_v6_search_path.sql'):
            db.sql((ROOT/'supabase/migrations'/name).read_text())
        before = physical_snapshot(db)
        insert_fixture_entries(db, entries)
        after = physical_snapshot(db)
        return {'scope': 'owned_network_none_postgres17_base16_forward17_fixture',
            'identity': db.identity, 'before': before, 'after': after,
            'logical_entry_wire_bytes': sum(len(entry.wire) for entry in entries),
            'insertion': 'admin_only_literal_fixture_not_native_admission',
            'toast_already_included_in_table_bytes': True, 'production_writes': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-isolated-postgres', action='store_true')
    parser.add_argument('--dense-samples', type=int, choices=(120, 121, 240, 241))
    parser.add_argument('--rescue-overhead', action='store_true')
    parser.add_argument('--history-publication', action='store_true')
    args = parser.parse_args()
    if tuple(sys.version_info[:3]) != (3, 12, 14):
        raise RuntimeError('locked_cpython_3_12_14_required')
    if args.rescue_overhead or args.history_publication:
        if args.dense_samples or args.allow_isolated_postgres or (args.rescue_overhead and args.history_publication):
            parser.error('rescue overhead is an independent network-denied measurement')
        operation = rescue_overhead() if args.rescue_overhead else history_publication()
        print(json.dumps(asyncio.run(operation), sort_keys=True)); return
    summary, entries = asyncio.run(dense_kernel_trace(args.dense_samples) if args.dense_samples
        else kernel_trace())
    if args.allow_isolated_postgres:
        summary['physical'] = measure_physical(entries)
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__': main()
