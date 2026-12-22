"""Exercise the forward driver, supervisor and verifier only on synthetic data."""
from contextlib import ExitStack
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import asyncio
import io
import subprocess
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parents[2]/'services/vonneumann/research/paper-recovery-profile-20261220'
FROZEN = HERE.parent/'paper-cooperative-hosted-quota-20261219'


def load(path):
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


p = load(HERE/'recovery_progress.py')


def counts(n):
    return dict(verified_entries=n, recipe_originals=2**31-1, retained_rolling_marks=2**31-1)


def health(ordinal, done, n, duration=0.2):
    context = dict(**counts(n), loop_lag={'max_lag_seconds': 4.5}, private='x'*32768)
    record = {'ordinal': ordinal, 'outcome': 'validated_success' if done else 'awaiting',
              'context_before': context, 'context_after': context, 'request_seconds': duration}
    return {'counts': {'health_attempt_ordinal': ordinal, 'validated_health_successes': ordinal-int(not done)},
            'observation': {'health_attempt': record}}


class ProgressTests(unittest.TestCase):
    def test_profile_receipts_keep_complete_and_partial_runs_separate(self):
        check = load(HERE/'verify_profiles.py')
        self.assertEqual(set(check.verify()), {'plain', 'instrumented', 'extended_seconds'})
        receipt = check.read('extended')
        receipt['timings']['second_model']['calls'] -= 1
        with self.assertRaises(ValueError):
            check.inspect(receipt, check.NEW, True, 423)

    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        folder = Path(stack.enter_context(tempfile.TemporaryDirectory()))/'research'/'trial'
        assembler = load(HERE/'prepare_diagnostics.py')
        assembler.assemble(folder)
        stack.enter_context(patch.dict(sys.modules, {'adapter': load(folder/'adapter.py'), 'recovery_progress': load(folder/'recovery_progress.py')}))
        cls.folder = folder
        cls.operator = load(folder/'hosted_operator.py')
        cls.verifier = load(folder/'verify_receipts.py')
        cls.bundle = load(FROZEN/'test_verify_receipts.py')

    def test_full_schedule_with_large_health_context_and_reserved_result(self):
        driver = load(self.folder/'trial_cooperative.py')
        stream = io.BytesIO()
        with patch.object(sys, 'stdout', SimpleNamespace(buffer=stream)), patch.object(driver.time, 'monotonic') as clock:
            clock.return_value = 0
            driver.event('progress', 'canonical_construction', 0)
            for i in range(1, 182):
                clock.return_value = min(900, i*5)
                for done in (False, True):
                    driver.event('progress', p.HEALTH_END if done else p.HEALTH_BEGIN, 0,
                                 **health(i, done, min(423, i*3)))
                if i % 4 == 0:
                    driver.event('progress', 'service_recovery', 0, counts(min(423, i*3)))
            driver.event('progress', 'final_verification', 0, counts(423))
            with self.assertRaises(ValueError):
                driver.event('progress', 'service_recovery', 0, counts(423))
            end = {'event': 'result', 'stage': 'complete', 'elapsed_seconds': 900, 'validated_counts': {},
                   'padding': ''}
            driver.event('result', 'complete', 0, padding='x'*(65535-len(p.canonical(end))))
            with self.assertRaises(driver.Refused):
                driver.event('result', 'complete', 0)
        raw = stream.getvalue()
        events = self.operator.parse_events(raw, settled=True)
        self.assertLessEqual(p.MAX_PROGRESS*p.FRAME_BYTES + p.RESULT_BYTES, p.MAX_STREAM)
        self.assertLessEqual(p.MAX_PROGRESS + 1, p.MAX_EVENTS)
        self.assertEqual(len(events), 410)
        self.assertEqual(len(raw.splitlines()[-1]), 65535)
        self.assertNotIn(b'private', raw)
        self.assertEqual(p.snapshot(events)['latest_progress']['health_successes'], 181)
        self.assertLessEqual(len(raw), p.MAX_STREAM)

    def test_deadline_records_a_prefix_even_during_a_split_frame(self):
        child = p.Progress()
        rows = [child.frame('service_recovery', 326.6, counts(69)),
                child.frame(p.HEALTH_BEGIN, 887, **health(1, False, 398))]
        raw = b''.join(p.canonical(row)+b'\n' for row in rows) + b'{"event":'
        prefix = p.process_snapshot(self.operator.parse_events(raw, settled=False), raw)
        self.assertEqual(prefix['active_health_ordinal'], 1)
        self.assertEqual(prefix['highest_observed_entries'], 398)
        self.assertTrue(prefix['observed_prefix_only'] and prefix['incomplete_tail'])
        self.assertFalse(prefix['result_seen'])
        with self.assertRaises(self.operator.Refused):
            self.operator.parse_events(raw, settled=True)
        with self.assertRaises(ValueError):
            p.verify_snapshot(rows, prefix)
        with self.assertRaisesRegex(self.verifier.Refused, 'cleanup_forced_kill'):
            self.verifier.verify(lambda name: p.canonical(dict(child_created=True, child_pid=34,
                forced_kill=True, reaped=True, group_absent=True, returncode=-9)))

    def test_parent_high_water_does_not_relabel_last_frame(self):
        child = p.Progress()
        events = [child.frame('service_recovery', 500, counts(180)),
                  child.frame(p.HEALTH_BEGIN, 505, **health(1, False, 0))]
        prefix = p.snapshot(events)
        self.assertEqual(prefix['highest_observed_entries'], 180)
        self.assertEqual(prefix['latest_progress']['validated_counts']['verified_entries'], 0)
        self.assertIsNone(p.snapshot([])['highest_observed_entries'])
        self.assertTrue(p.process_snapshot([{'event': 'broken'}], b'bad')['invalid_progress'])
        self.assertTrue(p.process_snapshot([], b'bad\n')['invalid_progress'])

    def test_actual_monitor_deadline_reaps_only_owned_synthetic_child(self):
        # Run the real pipe reader and settler against a new local session.
        # No host preflight, input, service, files or credential access.
        op = self.operator
        row = p.Progress().frame(p.HEALTH_BEGIN, .01, **health(1, False, 412))
        prefix = p.canonical(row) + b'\n{"event":'
        output, errors, saved = bytearray(), bytearray(), {}
        code = f'import os, time\nos.write(1, {prefix!r})\ntime.sleep(10)'
        with subprocess.Popen([sys.executable, '-I', '-B', '-c', code], cwd=self.folder,
                              env={}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, start_new_session=True) as child:
            try:
                launched = time.monotonic()
                with patch.object(op, 'CHILD_SECONDS', 1), self.assertRaisesRegex(op.Refused, 'child_deadline'):
                    op.monitor(child, launched+5, output, errors, [], launched=launched)
                rows = op.parse_events(bytes(output), settled=False)
                records = {'hosted-process-original.json': {
                    'reason': 'child_deadline', 'progress': p.process_snapshot(rows, output)}}
                cleanup = op.finish(child, records, writer=lambda path, data: saved.update({path.name: data}))
            finally:
                if child.poll() is None:
                    op.settle_child(child)
        self.assertEqual(output, prefix)
        self.assertFalse(errors)
        self.assertTrue(cleanup['forced_kill'] and cleanup['reaped'] and cleanup['group_absent'])
        self.assertEqual(list(saved), ['hosted-cleanup-original.json', 'hosted-process-original.json'])
        observed = saved['hosted-process-original.json']['progress']
        self.assertEqual(observed['highest_observed_entries'], 412)
        self.assertEqual(observed['active_health_ordinal'], 1)
        self.assertTrue(observed['incomplete_tail'] and observed['observed_prefix_only'])
        self.assertFalse(observed['result_seen'])

    def test_old_trial_pins_refuse_and_parent_finally_binds_the_complete_prefix(self):
        op = self.operator
        driver = load(self.folder/'trial_cooperative.py')
        with patch.object(driver, 'verify_runtime', side_effect=AssertionError):
            with self.assertRaises(driver.Refused):
                driver.main()
        with patch.object(self.verifier, 'ready_pins', side_effect=AssertionError):
            with self.assertRaises(self.verifier.Refused):
                self.verifier.main()
        with ExitStack() as mocks:
            for name in ('ready_pins', 'enter_owned_identity', 'preflight', 'sample_cgroup',
                         'prior_cleanup_verified', 'create_attempt_directory', 'save', 'child_environment'):
                mocks.enter_context(patch.object(op, name, return_value={}))
            child = SimpleNamespace(stdout=io.BytesIO(), stderr=io.BytesIO())
            spawn = mocks.enter_context(patch.object(op.subprocess, 'Popen', return_value=child))
            with self.assertRaisesRegex(op.Refused, 'previous_trial_pins'):
                op.run_once()
            spawn.assert_not_called()
            for name in ('SOURCE', 'PACKAGE_SHA256'):
                mocks.enter_context(patch.object(op, name, 'a'*64))
            frame = p.Progress().frame('service_recovery', 890, counts(402))
            def interrupted(child, whole, output, errors, samples, *, launched):
                output.extend(p.canonical(frame)+b'\n{"event":')
                raise op.Refused('child_deadline')
            mocks.enter_context(patch.object(op, 'monitor', side_effect=interrupted))
            verdict = mocks.enter_context(patch.object(op, 'final_parent_verdict', return_value=1))
            self.assertEqual(op.run_once(), 1)
            spawn.assert_called_once()
            records = verdict.call_args.args[1]
            self.assertEqual(records['hosted-events-original.json'], [frame])
            process = records['hosted-process-original.json']
            self.assertEqual(process['reason'], 'child_deadline')
            self.assertEqual(process['progress'], p.snapshot([frame], incomplete_tail=True))
            self.assertTrue(child.stdout.closed and child.stderr.closed)

    def test_complete_receipts_bind_prefix_and_final_health(self):
        data = self.bundle.bundle()
        child = p.Progress()
        events = [child.frame('canonical_construction', 0, {})]
        for i in (1, 2):
            for done in (False, True):
                events.append(child.frame(p.HEALTH_END if done else p.HEALTH_BEGIN,
                    150*i + 101*int(done), **health(i, done, 423, duration=101.0)))
        child.pages, child.longest, child.total = 423, 5, 345
        events.append(child.frame('final_verification', 490, counts(423)))
        events.append(data['hosted-events-original.json'][-1])
        data['hosted-events-original.json'] = events
        process = data['hosted-process-original.json']
        events[-2]['proof_pages'] -= 1
        process['progress'] = p.snapshot(events)
        with self.assertRaisesRegex(self.verifier.Refused, 'progress_binding'):
            self.verifier.verify(self.bundle.encode(data).__getitem__)
        events[-2]['proof_pages'] += 1
        process['progress'] = p.snapshot(events)
        self.assertTrue(self.verifier.verify(self.bundle.encode(data).__getitem__)['resource_recovery_qualified'])
        process['progress']['highest_observed_entries'] = 420
        with self.assertRaisesRegex(self.verifier.Refused, 'progress_binding'):
            self.verifier.verify(self.bundle.encode(data).__getitem__)
        process['progress'] = p.snapshot(events)
        events[-1]['http']['max_health_seconds'] = 102.0
        with self.assertRaisesRegex(self.verifier.Refused, 'progress_binding'):
            self.verifier.verify(self.bundle.encode(data).__getitem__)

    def test_bad_frames_cannot_drop_counts_or_publish_untrusted_fields(self):
        with self.assertRaises(ValueError):
            p.Progress().frame('service_recovery', 0, counts(True))
        with self.assertRaises(ValueError):
            p.Progress().frame(p.HEALTH_END, 20, **health(1, True, 55))
        row = p.Progress().frame('service_recovery', 1, counts(5))
        for change in ({'elapsed_seconds': float('nan')}, {'secret': 1}, {'health_attempts': 1}):
            with self.assertRaises(ValueError):
                p.snapshot([{**row, **change}])

    def test_restore_clock_preserves_results_exceptions_and_cancellation(self):
        now = [0.0]
        child = p.Progress(clock=lambda: now[0])
        value = object()
        async def restore(rows, *, check):
            self.assertIs(rows, value)
            now[0] += .125
            row = child.frame('service_recovery', now[0], counts(child.pages))
            self.assertEqual(row['proof_active_us'], 125000)
            check()
            return value
        wrapped = child.timed_restore(restore)
        self.assertIs(asyncio.run(wrapped(value, check=lambda: None)), value)
        for error in (asyncio.CancelledError, RuntimeError):
            with self.assertRaises(error):
                asyncio.run(wrapped(value, check=lambda: (_ for _ in ()).throw(error())))
        row = child.frame('service_recovery', now[0], counts(1))
        self.assertEqual((row['proof_active_us'], row['proof_pages'], row['proof_max_us'],
                          row['proof_total_us']), (None, 1, 125000, 125000))

    def test_largest_frame_is_safe_at_the_deadline(self):
        child = p.Progress(clock=lambda: 900)
        child.active, child.longest, child.total, child.pages = 0, 900, 900, 423
        child.attempts = child.successes = 180
        child.max_lag = child.max_health = 900000000
        frame = child.frame(p.HEALTH_BEGIN, 899.9999999999999, **health(181, False, 423))
        self.assertLessEqual(len(p.canonical(frame))+1, p.FRAME_BYTES)


if __name__ == '__main__':
    unittest.main()
