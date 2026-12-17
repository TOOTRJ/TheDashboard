"""PREPARED ONLY: recipe-store restore with SIX scheduled fresh-connection health requests.

Separate authorization is required before execution.  The five sealed input
copies are integrity-checked in full; ONLY artifact inventory is semantically
restored afterward.  No feed, model, configuration selection or economic replay
is constructed.  The measured failed adapter/trial and earlier diagnostics stay
unchanged.  Never mount a parent ssl directory or original/private config.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import os
from pathlib import Path
import socket
import sys
import time
import types

import trial
from adapter import digest, open_inputs

REFERENCE_SHA = '2b264c47e3331004b528559cab6c9017ba052197afe619d7ed1df8851e29f3f1'
PARENT_RECIPE_SOURCE_SHA = '482212a8285bfae6de4dff5497cf8a2f1ceb10e935c34397f69be21abdf1f58e'
PARENT_PERIODIC_SOURCE_SHA = '073ba7d60af2b480f4379f9085a2807ebe262fd17e7c2c0a1d4bc2122e9e6624'
HEALTH_SAMPLES = 6
INPUT_MANIFEST_SHA = 'e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
BODY_SECONDS, HOST_SECONDS = 150, 200
EXPECTED_RECIPES, EXPECTED_RECIPE_BYTES, EXPECTED_RECIPE_CURSOR = 2178, 15583492, 4161


def reference():
    path = Path('/diagnostic/http_diagnostic.py')
    raw = path.read_bytes()
    trial.need(len(raw) == 10056 and hashlib.sha256(raw).hexdigest() == REFERENCE_SHA,
               'http_reference_changed')
    module = types.ModuleType('verified_recipe_http_reference')
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def own_sites(error):
    sites = []
    trace = error.__traceback__
    for _ in range(64):
        if trace is None:
            break
        code = trace.tb_frame.f_code
        if Path(code.co_filename).name == 'recipe_fresh_http_diagnostic.py' and code.co_name.isidentifier():
            sites.append({'file': 'recipe_fresh_http_diagnostic.py', 'function': code.co_name,
                          'line': trace.tb_lineno})
        trace = trace.tb_next
    return sites[-8:]


class TimedArtifactInventory:
    """Composition only: no new yield, query, worker or canonical monkeypatch.

    The measured frozen async method performs synchronous SQLite work.  Its
    await remains exactly where the maintained store places it.  Duration is
    aggregate SQLite/read/hash/JSON CPU + scheduling, not an I/O-only metric.
    """
    def __init__(self, archive):
        self.archive = archive
        self.pages = self.rows = self.wire_bytes = 0
        self.wall_seconds = self.cpu_seconds = self.max_wall_seconds = 0.0
        self.max_cpu_seconds = 0.0
        self.empty_pages = self.failed_pages = 0
        self.last_cursor = 0

    async def artifact_inventory(self, after_sequence=0, limit=100):
        started, cpu_started = time.monotonic(), time.process_time()
        try:
            rows = await self.archive.artifact_inventory(after_sequence=after_sequence, limit=limit)
        except BaseException:
            self.failed_pages += 1
            raise
        finally:
            wall, cpu = time.monotonic()-started, time.process_time()-cpu_started
            self.pages += 1
            self.wall_seconds += wall
            self.cpu_seconds += cpu
            self.max_wall_seconds = max(self.max_wall_seconds, wall)
            self.max_cpu_seconds = max(self.max_cpu_seconds, cpu)
        self.rows += len(rows)
        self.wire_bytes += sum(len(row['wire']) for row in rows)
        if rows:
            self.last_cursor = rows[-1]['sequence']
        else:
            self.empty_pages += 1
        return rows

    def snapshot(self):
        return {'pages': self.pages, 'rows': self.rows, 'wire_bytes': self.wire_bytes,
            'empty_pages': self.empty_pages, 'failed_pages': self.failed_pages,
            'last_cursor': self.last_cursor, 'wall_seconds': self.wall_seconds,
            'cpu_seconds': self.cpu_seconds, 'max_page_wall_seconds': self.max_wall_seconds,
            'max_page_cpu_seconds': self.max_cpu_seconds,
            'added_yields': 0, 'worker_threads': 0, 'query_changed': False}


async def measure_loop_lag(stop, stats):
    interval = 0.25
    stats.update({'samples': 0, 'interval_seconds': interval, 'max_lag_seconds': 0.0,
                  'sum_lag_seconds': 0.0, 'over_one_second': 0, 'over_five_seconds': 0})
    while not stop.is_set():
        expected = time.monotonic()+interval
        await asyncio.sleep(interval)
        lag = max(0.0, time.monotonic()-expected)
        stats['samples'] += 1
        stats['max_lag_seconds'] = max(stats['max_lag_seconds'], lag)
        stats['sum_lag_seconds'] += lag
        stats['over_one_second'] += int(lag > 1)
        stats['over_five_seconds'] += int(lag > 5)


def store_snapshot(store, task, proxy):
    return {'retained_recipe_count': 0 if store is None else len(store._wires),
        'through_sequence': 0 if store is None else store._sequence,
        'task_done': None if task is None else task.done(),
        'task_cancelled': None if task is None else task.cancelled(),
        'inventory': None if proxy is None else proxy.snapshot()}


def verify_store_only_calls(archive):
    calls = archive.audit_snapshot()['calls']
    trial.need(set(calls) <= {'inventory_metadata', 'artifact_inventory'}
        and calls.get('inventory_metadata') == 3, 'recipe_only_call_scope')
    trial.need(archive.mutation_attempts == archive.provider_attempts == archive.terminal_gets == 0,
               'recipe_only_forbidden_operation')


async def diagnose(ref, identity_info, seal):
    archive = store = proxy = server = server_task = restore_task = lag_task = budget = None
    stop_lag = asyncio.Event()
    lag_stats = {}
    stage = 'whole_handoff_integrity'
    input_read_attempted = False
    client_result = {'planned_health_samples': HEALTH_SAMPLES, 'attempted_requests': 0,
        'health_samples': 0, 'requests': [], 'last_success_ordinal': None,
        'last_success_end_elapsed': None, 'failed_or_in_flight_request': None}
    setup_times = {}
    error = None
    cleanup_complete = False
    restore_complete = False
    resources_before = ref.resources()
    loop = asyncio.get_running_loop()
    previous_handler = loop.get_exception_handler()

    def safe_loop_handler(_loop, context):
        ref.LOOP_ERRORS['events'] += 1
        item = context.get('exception')
        if item is not None:
            name = type(item).__name__
            if name.isidentifier() and len(name) <= 80:
                ref.LOOP_ERRORS[name] += 1

    loop.set_exception_handler(safe_loop_handler)
    logger = logging.getLogger('uvicorn.error')
    old_level, old_handlers, old_propagate = logger.level, tuple(logger.handlers), logger.propagate
    logger.handlers = [ref.SafeServerLog(level=logging.ERROR)]
    logger.propagate = False
    try:
        async with asyncio.timeout_at(ref.STARTED+BODY_SECONDS):
            # Includes whole SQLite file SHA, all category metadata, descriptor
            # and terminal/rescue OUTER wrappers.  This is NOT a recipe-only
            # filesystem read.  No config_and_binding or economic getter follows.
            input_read_attempted = True
            before, cpu_before = time.monotonic(), time.process_time()
            archive = open_inputs(Path('/trial-input'), seal, started_at=ref.STARTED)
            setup_times['whole_handoff_integrity_wall_seconds'] = time.monotonic()-before
            setup_times['whole_handoff_integrity_cpu_seconds'] = time.process_time()-cpu_before
            ref.emit('progress', 'whole_handoff_verified', reads=archive.audit_snapshot(),
                setup_times=dict(setup_times), semantic_scope='recipe-store-only')

            stage = 'canonical_store_and_http_construction'
            before, cpu_before = time.monotonic(), time.process_time()
            from vonneumann.core.prospective_artifacts import SourceRecipeStore
            from vonneumann.core.prospective_recovery import RecoveryBudget, RecoveryPolicy
            from vonneumann.server.paper_v6_api import create_app
            import httpx
            import uvicorn

            proxy = TimedArtifactInventory(archive)
            store = SourceRecipeStore(proxy, archive.owner_id, archive.run_id)
            budget = RecoveryBudget(RecoveryPolicy())
            store.set_recovery_budget(budget)
            probe = socket.socket()
            probe.bind(('127.0.0.1', 8080))
            probe.close()
            config = uvicorn.Config(create_app(None), host='127.0.0.1', port=8080, workers=1,
                loop='uvloop', lifespan='on', access_log=False, log_config=None,
                log_level='critical', timeout_graceful_shutdown=20, limit_concurrency=32)
            server = uvicorn.Server(config)
            setup_times['canonical_construction_wall_seconds'] = time.monotonic()-before
            setup_times['canonical_construction_cpu_seconds'] = time.process_time()-cpu_before
            ref.emit('progress', 'recipe_store_start', setup_times=dict(setup_times),
                reads=archive.audit_snapshot(), maintained_recovery_budget=budget.to_dict(),
                service_none=True, mathematical_replay=False)

            # The source task and HTTP server share this exact uvloop.  Schedule
            # both without inserting a yield inside the frozen paging method.
            server_task = asyncio.create_task(server.serve())
            restore_task = asyncio.create_task(store.restore())
            lag_task = asyncio.create_task(measure_loop_lag(stop_lag, lag_stats))
            logger.setLevel(logging.ERROR)
            stage = 'recipe_restore_periodic_health'
            last_health = 0.0
            previous_stream = None
            held_streams = []
            # This is the ORIGINAL primary trial schedule and client lifetime:
            # one client with no retained idle connections, five seconds from PRE-request elapsed,
            # last_health updated only after a successful validated response.
            async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=60,
                    limits=httpx.Limits(max_connections=100, max_keepalive_connections=0, keepalive_expiry=5.0)) as client:
                while client_result['health_samples'] < HEALTH_SAMPLES:
                    archive.check()
                    elapsed = time.monotonic()-ref.STARTED
                    if server_task.done():
                        await server_task
                        raise trial.Refused('recipe_http_server_stopped')
                    if restore_task.done():
                        await restore_task
                        restore_complete = True
                        raise trial.Refused('recipe_restore_finished_before_all_probes')
                    if server.started and elapsed-last_health >= 5:
                        trial.need(proxy.rows > 0 and len(store._wires) > 0,
                                   'recipe_restore_not_active_at_probe')
                        ordinal = client_result['attempted_requests']+1
                        trial.need(1 <= ordinal <= HEALTH_SAMPLES, 'recipe_health_attempt_bound')
                        page_start, recipe_start = proxy.pages, len(store._wires)
                        request_started = time.monotonic()
                        begin_elapsed = request_started-ref.STARTED
                        prior_end = client_result['last_success_end_elapsed']
                        record = {'request_ordinal': ordinal,
                            'successful_samples_before_request': client_result['health_samples'],
                            'scheduled_pre_request_elapsed_seconds': elapsed,
                            'last_health_schedule_elapsed_seconds': last_health,
                            'request_begin_elapsed_seconds': begin_elapsed,
                            'since_last_success_end_seconds': None if prior_end is None else begin_elapsed-prior_end,
                            'load_active_at_begin': not restore_task.done()}
                        client_result['attempted_requests'] = ordinal
                        client_result['failed_or_in_flight_request'] = record
                        ref.emit('progress', 'health_request_begin', request_ordinal=ordinal,
                            health_samples=client_result['health_samples'],
                            last_success_ordinal=client_result['last_success_ordinal'],
                            request=dict(record), service_none=True,
                            http_protocol=config.http_protocol_class.__name__,
                            keepalive_server_seconds=config.timeout_keep_alive,
                            keepalive_client_seconds=5.0,max_connections=100,max_keepalive_connections=0,
                            health_timeout_seconds=60,
                            restore=store_snapshot(store, restore_task, proxy), loop_lag=dict(lag_stats),
                            audit_counts=dict(ref.AUDIT), server_errors=dict(ref.SERVER_ERRORS),
                            loop_errors=dict(ref.LOOP_ERRORS))
                        response = await client.get('http://127.0.0.1:8080/health')
                        record['response_status'] = response.status_code
                        record['response_bytes'] = len(response.content)
                        trial.need(response.status_code == 200 and len(response.content) <= 4096
                            and response.headers.get('cache-control') == 'no-store'
                            and response.json().get('runtime', {}).get('sha256') == trial.RUNTIME_SHA,
                            'recipe_health_response')
                        stream = response.extensions.get('network_stream')
                        same_stream = (None if stream is None else
                            False if previous_stream is None else stream is previous_stream)
                        distinct_stream = (stream is not None
                            and all(stream is not retained for retained in held_streams))
                        trial.need(distinct_stream,
                                   'fresh_health_stream_reused_or_unobserved')
                        if stream is not None:
                            # Six bounded references avoid object-id reuse
                            # ambiguity. No socket operation or pool change.
                            held_streams.append(stream)
                        previous_stream = stream
                        record.update({'request_seconds': time.monotonic()-request_started,
                            'request_end_elapsed_seconds': time.monotonic()-ref.STARTED,
                            'same_network_stream_as_last_success': same_stream,
                            'network_stream_distinct_from_all_prior_successes': distinct_stream,
                            'load_active_at_response': not restore_task.done(),
                            'inventory_pages_during_request': proxy.pages-page_start,
                            'recipes_retained_during_request': len(store._wires)-recipe_start})
                        client_result['health_samples'] += 1
                        client_result['last_success_ordinal'] = ordinal
                        client_result['last_success_end_elapsed'] = record['request_end_elapsed_seconds']
                        client_result['requests'].append(dict(record))
                        client_result['failed_or_in_flight_request'] = None
                        # Crucial: original code uses elapsed from BEFORE GET,
                        # not response time, so a slow request changes the idle gap.
                        last_health = elapsed
                        ref.emit('progress', 'health_request_complete', request_ordinal=ordinal,
                            health_samples=client_result['health_samples'],
                            last_success_ordinal=client_result['last_success_ordinal'],
                            request=dict(record), restore=store_snapshot(store, restore_task, proxy),
                            loop_lag=dict(lag_stats), audit_counts=dict(ref.AUDIT),
                            server_errors=dict(ref.SERVER_ERRORS), loop_errors=dict(ref.LOOP_ERRORS))
                    await asyncio.sleep(0.25)
            trial.need(client_result['attempted_requests'] == client_result['health_samples'] == HEALTH_SAMPLES,
                       'recipe_health_sample_count')
            if restore_task.done():
                await restore_task
                restore_complete = True
            stage = 'recipe_diagnostic_verification'
            verify_store_only_calls(archive)
            archive.verify_input_identities()
            if restore_complete:
                trial.need((len(store._wires), store._sequence, proxy.rows, proxy.wire_bytes,
                    proxy.empty_pages) == (EXPECTED_RECIPES, EXPECTED_RECIPE_CURSOR,
                    EXPECTED_RECIPES, EXPECTED_RECIPE_BYTES, 1), 'recipe_restore_final_inventory')
            trial.need(not ref.SERVER_ERRORS and not ref.LOOP_ERRORS
                and not any(key.startswith('predicted_') for key in ref.AUDIT),
                'recipe_http_observed_errors')
    except BaseException as caught:
        error = caught
    finally:
        # No connection can be closed while an owned recipe task is unfinished.
        # It is the SAME thread throughout.  There is no executor/to_thread.
        stop_lag.set()
        tasks = [task for task in (restore_task, lag_task) if task is not None]
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            await asyncio.wait(tasks, timeout=2)
            for task in tasks:
                if task.done() and not task.cancelled():
                    task_error = task.exception()  # Never format private text.
                    if task_error is not None and error is None:
                        error = task_error
        if server is not None:
            server.should_exit = True
        if server_task is not None and not server_task.done():
            done, _ = await asyncio.wait({server_task}, timeout=25)
            if not done:
                server_task.cancel()
                await asyncio.wait({server_task}, timeout=2)
        if server_task is not None and server_task.done() and not server_task.cancelled():
            task_error = server_task.exception()
            if task_error is not None and error is None:
                error = task_error
        tasks_stopped = all(task.done() for task in tasks)
        server_stopped = server_task is None or server_task.done()
        if archive is not None and tasks_stopped:
            await archive.close()
        cleanup_complete = tasks_stopped and server_stopped
        logger.handlers = list(old_handlers)
        logger.setLevel(old_level)
        logger.propagate = old_propagate
        loop.set_exception_handler(previous_handler)

    elapsed = time.monotonic()-ref.STARTED
    if error is None and (not cleanup_complete or elapsed > BODY_SECONDS):
        error = trial.Refused('recipe_diagnostic_cleanup_or_deadline')
    after = ref.resources()
    restored = store_snapshot(store, restore_task, proxy)
    completed_under_load = (client_result['health_samples'] == HEALTH_SAMPLES
        and all(record['load_active_at_response']
            and record['recipes_retained_during_request'] > 0
            for record in client_result['requests']))
    common = {'service_none': True, 'input_read_attempted': input_read_attempted,
        'whole_five_file_integrity_read_required': True,
        'whole_five_file_integrity_verified': archive is not None,
        'semantic_scope': 'recipe-store-only',
        'feed_constructed': False, 'configuration_selected': False,
        'economic_getter_calls': 0 if archive is None else sum(
            archive.calls[name] for name in ('get', 'scan', 'config_selection', 'binding_selection')),
        'replayed_entries': 0,
        'provider_calls': 0 if archive is None else archive.provider_attempts,
        'mutation_attempts': 0 if archive is None else archive.mutation_attempts,
        'retry_performed': False,
        'restore_complete_before_cleanup': restore_complete,
        'partial_recipe_projection_published': False,
        'all_health_samples_under_active_restore_observed': completed_under_load,
        'client': client_result, 'restore': restored, 'setup_times': setup_times,
        'reads': None if archive is None else archive.audit_snapshot(),
        'maintained_recovery_budget': None if budget is None else budget.to_dict(),
        'loop_lag': dict(lag_stats), 'audit_counts': dict(ref.AUDIT),
        'server_errors': dict(ref.SERVER_ERRORS), 'loop_errors': dict(ref.LOOP_ERRORS),
        'resources_before': resources_before, 'resources_after': after,
        'cleanup_complete': cleanup_complete, 'body_limit_seconds': BODY_SECONDS,
        'host_limit_seconds': HOST_SECONDS, 'runtime': identity_info,
        'parent_recipe_source_sha256': PARENT_RECIPE_SOURCE_SHA,
        'parent_periodic_source_sha256': PARENT_PERIODIC_SOURCE_SHA,
        'health_connection_policy': {'max_connections':100,'max_keepalive_connections':0,'keepalive_expiry':5.0},
        'full_service_recovery_acceptance': False}
    if error is not None:
        ref.emit('result', stage, ok=False, safe_exception_chain=ref.safe_chain(error),
                 diagnostic_sites=own_sites(error), **common)
        return 1
    ref.emit('result', 'complete', ok=True, **common)
    return 0


def main():
    ref = reference()
    try:
        for name, expected in ref.FROZEN.items():
            trial.need(hashlib.sha256((Path('/trial-code')/name).read_bytes()).hexdigest() == expected,
                       'diagnostic_frozen_code_mismatch')
        identity_info = trial.verify_runtime()
        trial.cgroup_snapshot()
        trial.mounts()
        seal = os.environ.get('TRIAL_INPUT_MANIFEST_SHA256')
        digest(seal)
        trial.need(seal == INPUT_MANIFEST_SHA, 'diagnostic_input_profile')
        ref.observe_audit()
        trial.guard_network()
        import uvloop
        # Identical convention to the primary trial: runtime verification is
        # preflight, then the timer begins BEFORE the first handoff stat/open.
        ref.STARTED = time.monotonic()
        result = uvloop.run(diagnose(ref, identity_info, seal))
    except BaseException as error:
        if not ref.RESULT_SENT:
            ref.emit('result', 'setup', ok=False, input_read_attempted=None,
                safe_exception_chain=ref.safe_chain(error), diagnostic_sites=own_sites(error),
                audit_counts=dict(ref.AUDIT), full_service_recovery_acceptance=False)
        result = 1
    raise SystemExit(result)


if __name__ == '__main__':
    main()
