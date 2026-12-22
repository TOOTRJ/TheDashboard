"""Pure lifecycle/resource faults; no child, host, private receipt or input read."""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
import ast
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import signal
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import call, patch


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('_cooperative_operator_guards', HERE/'hosted_operator.py')
operator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(operator)
OLD_SOURCE = '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'


def sample(**changes):
    value = dict(cpu_quota_us=50000, cpu_period_us=100000, memory_max=499998720,
                 swap_max=0, memory_current=100, memory_peak=200, oom_kill=0)
    value.update(changes); return value


def complete():
    return {'event': 'result', 'stage': 'complete', 'elapsed_seconds': 60.0, 'ok': True,
        'validated_counts': {'verified_entries': 423, 'accounts': 8, 'held_positions': 2},
        'runtime': {'source_sha256': operator.SOURCE, 'files': 143, 'lock_sha256': operator.LOCK,
                    'dependencies': 51, 'python': '3.12.14', 'machine': 'x86_64', 'uid': 10001}}


def metadata(names):
    return {name: {'bytes': 1, 'sha256': hashlib.sha256(name.encode()).hexdigest(),
                   'identity': (1, 2, 1, 3, 4)} for name in names}


class OperatorGuards(unittest.TestCase):
    @contextmanager
    def verdict(self, *, event=None, interrupted=False, after=None, final_time=100.0, launched=10.0):
        snapshots = metadata(operator.RECEIPT_MAX)
        identities = {name: (1, 2, 3, 4, 5) for name in operator.INPUT_MAX}
        prior = {'first': {'fixed': True}, 'attempt02': {'fixed': True}}
        public = {'public-fixed': True}; writes = []; order = []
        events = [complete() if event is None else event]
        records = {'hosted-stdout-private.bin': b'bounded synthetic event\n',
            'hosted-stderr-private.bin': b'', 'hosted-events-original.json': events,
            'hosted-samples-original.json': [sample()], 'hosted-process-original.json': {'reason': None}}
        cleanup = {'child_created': True, 'child_pid': 1234, 'reaped': True,
                   'group_absent': True, 'forced_kill': False, 'returncode': 0}
        samples = [sample()]; before = sample()
        def finish(*_): order.append('settled-and-seven-originals'); return cleanup
        def files(path, *_args, **_kwargs):
            self.assertEqual(path.parent, operator.INPUT)
            return identities[path.name]
        def sampler(): order.append('post-cleanup-sample'); return sample() if after is None else deepcopy(after)
        with ExitStack() as stack:
            stack.enter_context(patch.object(operator, 'finish', side_effect=finish))
            stack.enter_context(patch.object(operator, 'receipt_snapshot', side_effect=lambda *_: deepcopy(snapshots)))
            stack.enter_context(patch.object(operator, 'file_metadata', side_effect=files))
            stack.enter_context(patch.object(operator, 'prior_snapshot', return_value=prior))
            stack.enter_context(patch.object(operator, 'public_snapshot', return_value=public))
            stack.enter_context(patch.object(operator, '_PUBLIC_BEFORE', public))
            stack.enter_context(patch.object(operator, '_PUBLIC_RECORDS', [{'path': 'synthetic'}]))
            deployed = stack.enter_context(patch.object(operator, 'deployed_source', side_effect=lambda: order.append('deployed-source-recheck')))
            stack.enter_context(patch.object(operator, 'sample_cgroup', side_effect=sampler))
            stack.enter_context(patch.object(operator, '_interrupted', interrupted))
            stack.enter_context(patch.object(operator.time, 'monotonic', return_value=final_time))
            stack.enter_context(patch.object(operator, 'save', side_effect=lambda path, value: (order.append('eighth'), writes.append((path, deepcopy(value))))))
            stack.enter_context(patch('builtins.print'))
            yield SimpleNamespace(records=records, events=events, identities=identities, prior=prior,
                cleanup=cleanup, writes=writes, order=order, deployed=deployed, samples=samples, before=before,
                invoke=lambda reason=None: operator.final_parent_verdict(object(), records,
                    identities=identities, prior=prior, samples=samples, before=before,
                    events=events, reason=reason, whole_started=0.0, whole_deadline=1050.0, launched=launched))

    def test_final_acceptance_is_after_cleanup_all_originals_and_post_cleanup_resources(self):
        with self.verdict() as run:
            self.assertEqual(run.invoke(), 0)
            self.assertEqual(run.order[0], 'settled-and-seven-originals')
            self.assertLess(run.order.index('post-cleanup-sample'), run.order.index('eighth'))
            self.assertLess(run.order.index('deployed-source-recheck'), run.order.index('post-cleanup-sample'))
            self.assertEqual(len(run.writes), 1)
            path, value = run.writes[0]
            self.assertEqual(path, operator.ATTEMPT/'hosted-parent-verdict-original.json')
            self.assertTrue(value['ok']); self.assertTrue(value['all_seven_originals_verified'])
            self.assertEqual(set(value['receipt_sha256']), set(operator.RECEIPT_MAX))
            self.assertEqual(value['parent_post_cleanup_sample'], sample(parent_elapsed_seconds=90.0))
            self.assertFalse(value['automatic_retry']); self.assertEqual(value['production_changes'], 0)

    def test_partial_missing_wrong_runtime_or_forced_cleanup_never_qualifies(self):
        for kind in ('partial', 'missing', 'runtime', 'forced', 'stderr'):
            with self.subTest(kind=kind), self.verdict() as run:
                if kind == 'partial': run.events[0]['validated_counts']['verified_entries'] = 352
                elif kind == 'missing': run.events.clear()
                elif kind == 'runtime': run.events[0]['runtime']['source_sha256'] = OLD_SOURCE
                elif kind == 'forced': run.cleanup['forced_kill'] = True
                else: run.records['hosted-stderr-private.bin'] = b'synthetic failure'
                self.assertEqual(run.invoke(), 1)
                self.assertFalse(run.writes[-1][1]['ok'])
                self.assertEqual(run.order[0], 'settled-and-seven-originals')

    def test_late_interrupt_and_exact_whole_deadline_cannot_publish_good(self):
        with self.verdict(final_time=1050.0) as run:
            self.assertEqual(run.invoke(), 1)
            self.assertEqual(run.writes[-1][1]['fixed_reason'], 'whole_deadline')
        with self.verdict() as run:
            run.deployed.side_effect = lambda: setattr(operator, '_interrupted', True)
            self.assertEqual(run.invoke(), 1)
            self.assertEqual(run.writes[-1][1]['fixed_reason'], 'operator_interrupted')

    def test_post_cleanup_oom_or_cumulative_peak_does_not_qualify_or_reset_baseline(self):
        for after in (sample(oom_kill=1), sample(memory_peak=499998721), sample(memory_current=499998721),
                      sample(cpu_quota_us=25000), sample(cpu_period_us=50000),
                      sample(memory_max=500000000), sample(swap_max=1)):
            with self.subTest(after=after), self.verdict(after=after) as run:
                self.assertEqual(run.invoke(), 1)
                self.assertFalse(run.writes[-1][1]['ok'])
                self.assertEqual(run.writes[-1][1]['parent_post_cleanup_sample'], dict(after, parent_elapsed_seconds=90.0))
                self.assertEqual(run.order[0], 'settled-and-seven-originals')
        with self.verdict() as run:
            run.before['memory_peak'] = run.samples[0]['memory_peak'] = 499998721
            self.assertEqual(run.invoke(), 1)
            self.assertFalse(run.writes[-1][1]['ok'])
        for after in ({}, sample(cpu_quota_us=True), sample(oom_kill=-1)):
            with self.subTest(after=after), self.verdict(after=after) as run:
                with self.assertRaisesRegex(operator.Refused, 'post_cleanup_resource_schema'): run.invoke()
                self.assertEqual(run.order[0], 'settled-and-seven-originals')
                self.assertEqual(run.writes, [])

    def test_post_cleanup_peak_clock_and_zero_oom_are_not_rebased(self):
        with self.verdict(after=sample(memory_peak=199)) as run:
            self.assertEqual(run.invoke(), 1)
            self.assertEqual(run.writes[-1][1]['fixed_reason'], 'post_cleanup_resource_mismatch')
        with self.verdict() as run:
            run.samples.append(sample(parent_elapsed_seconds=91.0))
            self.assertEqual(run.invoke(), 1)
            self.assertFalse(run.writes[-1][1]['ok'])
        with self.verdict(after=sample(oom_kill=1)) as run:
            run.before['oom_kill'] = run.samples[0]['oom_kill'] = 1
            self.assertEqual(run.invoke(), 1)
            self.assertFalse(run.writes[-1][1]['ok'])
        with self.verdict(after=sample(memory_peak=220)) as run:
            run.samples.append(sample(parent_elapsed_seconds=90.0, memory_peak=220))
            self.assertEqual(run.invoke(), 0)
            self.assertEqual(run.writes[-1][1]['parent_post_cleanup_sample']['parent_elapsed_seconds'], 90.0)
        for kwargs, reason in [({'launched': float('nan')}, 'launch_clock'),
                               ({'final_time': 9.0}, 'post_cleanup_clock')]:
            with self.subTest(kwargs=kwargs), self.verdict(**kwargs) as run:
                with self.assertRaisesRegex(operator.Refused, reason): run.invoke()
                self.assertEqual(run.order[0], 'settled-and-seven-originals')
                self.assertEqual(run.writes, [])

    def test_post_cleanup_sampler_failure_still_keeps_owned_cleanup_first(self):
        with self.verdict() as run, patch.object(operator, 'sample_cgroup', side_effect=operator.Refused('actual_cgroup_profile')):
            with self.assertRaises(operator.Refused): run.invoke()
            self.assertEqual(run.order[0], 'settled-and-seven-originals')
            self.assertEqual(run.writes, [])

    def test_finish_settles_before_even_the_first_failing_receipt_write(self):
        calls = []
        def settled(child): calls.append(('settled', child)); return {'reaped': True}
        def failed(*_): calls.append(('write', None)); raise OSError('synthetic EIO')
        owned = object()
        with self.assertRaises(OSError): operator.finish(owned, {'other': {}}, writer=failed, settler=settled)
        self.assertEqual(calls, [('settled', owned), ('write', None)])

    def test_only_exact_owned_child_group_can_be_killed_and_reaped(self):
        child = SimpleNamespace(pid=1234, poll=lambda: None, wait=lambda **_: -signal.SIGKILL)
        calls = []
        def kill(pid, number):
            calls.append((pid, number))
            if number == 0: raise ProcessLookupError
        with patch.object(operator.os, 'getpid', return_value=9999),\
             patch.object(operator.os, 'getpgid', return_value=1234),\
             patch.object(operator.os, 'killpg', side_effect=kill):
            result = operator.settle_child(child)
        self.assertTrue(result['reaped']); self.assertTrue(result['group_absent'])
        self.assertEqual(calls, [(1234, signal.SIGKILL), (1234, 0)])
        with patch.object(operator.os, 'getpid', return_value=9999),\
             patch.object(operator.os, 'getpgid', return_value=7777),\
             patch.object(operator.os, 'killpg') as kill:
            with self.assertRaisesRegex(operator.Refused, 'owned_session_required'): operator.settle_child(child)
            kill.assert_not_called()

    @contextmanager
    def launch_hooks(self):
        calls = []; identities = {name: ('metadata only',) for name in operator.INPUT_MAX}
        with ExitStack() as stack:
            for name, value in [('ready_pins', None), ('enter_owned_identity', None),
                ('preflight', identities), ('prior_cleanup_verified', {'old15': True}),
                ('create_attempt_directory', None)]:
                stack.enter_context(patch.object(operator, name, side_effect=lambda *_, n=name, v=value: (calls.append(n), v)[1]))
            stack.enter_context(patch.object(operator, 'sample_cgroup', return_value=sample()))
            stack.enter_context(patch.object(operator, 'save', side_effect=lambda *_: calls.append('attempt-original')))
            stack.enter_context(patch.object(operator.time, 'monotonic', side_effect=[0., 1., 2., 3.]))
            stack.enter_context(patch.object(operator, '_interrupted', False))
            final = stack.enter_context(patch.object(operator, 'final_parent_verdict', return_value=1))
            yield calls, final

    def test_failed_constructor_is_single_dispatch_after_latch_and_enters_settled_verdict(self):
        with self.launch_hooks() as (calls, final),\
             patch.object(operator.subprocess, 'Popen', side_effect=OSError('never print private exception')) as spawn:
            self.assertEqual(operator.run_once(), 1)
            spawn.assert_called_once()
            self.assertLess(calls.index('create_attempt_directory'), calls.index('attempt-original'))
            self.assertIsNone(final.call_args.args[0])
            self.assertEqual(final.call_args.kwargs['reason'], 'hosted_operator_failed')

    def test_monitor_refusal_finalizes_exact_returned_child_and_closes_its_pipes(self):
        out, err = SimpleNamespace(close=unittest.mock.Mock()), SimpleNamespace(close=unittest.mock.Mock())
        child = SimpleNamespace(stdout=out, stderr=err)
        with self.launch_hooks() as (_, final), patch.object(operator.subprocess, 'Popen', return_value=child) as spawn,\
             patch.object(operator, 'monitor', side_effect=operator.Refused('child_deadline')):
            self.assertEqual(operator.run_once(), 1)
            self.assertIs(final.call_args.args[0], child)
            self.assertEqual(final.call_args.kwargs['reason'], 'child_deadline')
            out.close.assert_called_once(); err.close.assert_called_once()
            self.assertTrue(spawn.call_args.kwargs['start_new_session'])
            self.assertEqual(spawn.call_args.kwargs['env'], operator.child_environment())
            self.assertEqual(spawn.call_args.kwargs['cwd'], str(operator.STAGING))

    def test_pending_pins_fail_before_any_stage_or_child_action(self):
        with patch.object(operator, 'PACKAGE_SHA256', '0'*64),\
             patch.object(operator, 'enter_owned_identity') as identity,\
             patch.object(operator.subprocess, 'Popen') as spawn:
            with self.assertRaisesRegex(operator.Refused, 'pending_package_or_ci_pins'): operator.run_once()
            identity.assert_not_called(); spawn.assert_not_called()

    def test_own_identity_drop_purges_unknown_environment_without_reading_its_values(self):
        actions = []; reads = []; identity = {'uid': 0, 'gid': 0, 'groups': [0]}
        class KeysOnly(dict):
            def __getitem__(self, key):
                reads.append(key)
                if key not in operator.TARGET: raise AssertionError('unexpected value retrieval')
                return super().__getitem__(key)
            def __delitem__(self, key): actions.append(('delete-name', key)); super().__delitem__(key)
        environment = KeysOnly({**operator.TARGET, 'UNEXPECTED_CREDENTIAL_NAME': 'synthetic unread value'})
        def change(name, value): actions.append((name, value)); identity[name] = value
        with patch.object(operator.os, 'environ', environment), patch.object(operator.os, 'getpid', return_value=12),\
             patch.object(operator.os, 'getuid', side_effect=lambda: identity['uid']),\
             patch.object(operator.os, 'geteuid', side_effect=lambda: identity['uid']),\
             patch.object(operator.os, 'getgid', side_effect=lambda: identity['gid']),\
             patch.object(operator.os, 'getegid', side_effect=lambda: identity['gid']),\
             patch.object(operator.os, 'getgroups', side_effect=lambda: identity['groups']),\
             patch.object(operator.os, 'setgroups', side_effect=lambda value: change('groups', value)),\
             patch.object(operator.os, 'setgid', side_effect=lambda value: change('gid', value)),\
             patch.object(operator.os, 'setuid', side_effect=lambda value: change('uid', value)),\
             patch.object(operator.sys, 'flags', SimpleNamespace(isolated=1)),\
             patch.object(operator.sys, 'dont_write_bytecode', True),\
             patch.object(operator.sys, 'version_info', (3, 12, 14)):
            operator.enter_owned_identity()
        self.assertEqual(set(reads), set(operator.TARGET))
        self.assertEqual(environment, {})
        self.assertEqual(actions[-3:], [('groups', []), ('gid', 10001), ('uid', 10001)])
        self.assertEqual(len(actions[:-3]), 5)

    def test_deployed_old_app_identity_stays_distinct_from_new_candidate_identity(self):
        self.assertEqual(operator.APP_SOURCE, OLD_SOURCE)
        self.assertNotEqual(operator.APP_SOURCE, operator.SOURCE)
        path = Path('/app/vonneumann/server/runtime_identity.py')
        class Stream(io.BytesIO):
            def fileno(self): return 99
        for source in (OLD_SOURCE, operator.SOURCE):
            body = ('def source_identity(path):\n return '+repr({
                'format': 'dashboard-runtime-public-source-v1', 'files': 142,
                'bytes': 2113754, 'sha256': source})+'\n').encode()
            info = SimpleNamespace(st_mode=stat.S_IFREG|0o644, st_nlink=1,
                st_size=len(body), st_ino=1, st_mtime_ns=2, st_ctime_ns=3)
            with patch.object(Path, 'resolve', return_value=path), patch.object(operator.os, 'open', return_value=99),\
                 patch.object(operator.os, 'fdopen', return_value=Stream(body)),\
                 patch.object(operator.os, 'fstat', return_value=info),\
                 patch.object(operator, 'IDENTITY_MODULE', hashlib.sha256(body).hexdigest()):
                if source == OLD_SOURCE: operator.deployed_source()
                else:
                    with self.assertRaisesRegex(operator.Refused, 'closed_app_source_pin'): operator.deployed_source()

    def test_prior_fifteen_receipts_are_bound_without_historic_pid_signals_or_input_reads(self):
        names = set(operator.RECEIPT_MAX); verdict = 'hosted-parent-verdict-original.json'
        roots = {operator.OLD: names, operator.OLD/'attempt-02': names|{verdict}}
        originals = {}
        for root, entries in roots.items():
            for name in entries:
                raw = b'synthetic old opaque receipt'
                if name == 'hosted-cleanup-original.json':
                    raw = operator.canonical({'child_created': True, 'child_pid': 111 if root == operator.OLD else 208,
                        'reaped': True, 'group_absent': True, 'forced_kill': True, 'returncode': -signal.SIGKILL})
                originals[root/name] = ({'identity': (1, 2), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}, raw)
        inventories = {root: {name: originals[root/name][0] for name in entries} for root, entries in roots.items()}
        pins = {'first': operator.receipt_inventory_sha256(inventories[operator.OLD]),
                'attempt02': operator.receipt_inventory_sha256(inventories[operator.OLD/'attempt-02'])}
        read_paths = []
        def read(path, _): read_paths.append(path); return originals[path]
        with patch.object(operator, 'receipt_file', side_effect=read), patch.object(operator, 'PRIOR_INVENTORIES', pins),\
             patch.object(operator.os, 'killpg', side_effect=AssertionError('historic signal forbidden')):
            result = operator.prior_cleanup_verified()
        self.assertEqual(sum(map(len, result.values())), 15)
        self.assertEqual(set(read_paths), set(originals))
        self.assertFalse(any(path.is_relative_to(operator.INPUT) for path in read_paths))

    def test_progress_schema_accepts_health_frames_and_rejects_truncation_duplicates_or_overflow(self):
        driver = ast.parse((HERE/'trial_cooperative.py').read_text())
        stages = {node.args[1].value for node in ast.walk(driver)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'event'
            and len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and type(node.args[1].value) is str}
        self.assertTrue({'health_request_begin', 'health_request_complete'} <= stages <= operator.STAGES)
        for stage in ('health_request_begin', 'health_request_complete'):
            raw = operator.canonical({'event': 'progress', 'stage': stage, 'elapsed_seconds': 1.})+b'\n'
            self.assertEqual(operator.parse_events(raw, settled=True)[0]['stage'], stage)
            with self.assertRaises(operator.Refused): operator.parse_events(raw[:-1], settled=True)
        for raw in (b'x'*(operator.CAP+1), b'{"event":"progress","event":"result"}\n',
                    operator.canonical({'event': 'progress', 'stage': 'unknown', 'elapsed_seconds': 0.})+b'\n'):
            with self.assertRaises((operator.Refused, ValueError)): operator.parse_events(raw, settled=True)
        final = operator.canonical(complete())+b'\n'
        with self.assertRaises(operator.Refused): operator.parse_events(final+final, settled=True)

    def test_monitor_prints_only_progress_metadata_and_not_extra_event_content(self):
        out = SimpleNamespace(fileno=lambda: 10); err = SimpleNamespace(fileno=lambda: 11)
        child = SimpleNamespace(stdout=out, stderr=err, poll=lambda: 0)
        class Selector:
            def __init__(self): self.entries = {}
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def register(self, stream, _events, label): self.entries[stream.fileno()] = SimpleNamespace(fileobj=stream, data=label)
            def unregister(self, stream): del self.entries[stream.fileno()]
            def get_map(self): return self.entries
            def select(self, *_): return [(entry, None) for entry in tuple(self.entries.values())]
        raw = operator.canonical({'event': 'progress', 'stage': 'service_recovery', 'elapsed_seconds': 59.,
            'validated_counts': {'verified_entries': 352}, 'extra_body': 'SYNTHETIC_MUST_NOT_PRINT'})+b'\n'
        with patch.object(operator.selectors, 'DefaultSelector', Selector),\
             patch.object(operator.os, 'set_blocking'), patch.object(operator.os, 'read', return_value=b''),\
             patch.object(operator.time, 'monotonic', side_effect=[60., 61.]),\
             patch.object(operator, 'sample_cgroup', return_value=sample()),\
             patch.object(operator, '_interrupted', False), patch('builtins.print') as printed:
            operator.monitor(child, 1050., bytearray(raw), bytearray(), [], launched=0.)
        selected = json.loads(printed.call_args.args[0])
        self.assertEqual(set(selected), {'event', 'elapsed_seconds', 'phase', 'verified_entries', 'events'})
        self.assertEqual(selected['verified_entries'], 352)
        self.assertNotIn('SYNTHETIC_MUST_NOT_PRINT', printed.call_args.args[0])


if __name__ == '__main__': unittest.main()
