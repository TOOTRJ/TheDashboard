"""Tiny pure guards only: no fixture imports, profiling child or process launch."""
from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

PATH = Path(__file__).with_name('profile.py')
SPEC = importlib.util.spec_from_file_location('_paper18_synthetic_profile_guards', PATH)
profile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(profile)


def frame(kind='phase_begin', phase='fixture', **extra):
    return {'format': profile.FORMAT, 'kind': kind, 'phase': phase, **extra}


def complete(phase='fixture'):
    return frame('phase_complete', phase, wall_seconds=.2, cpu_seconds=.1, units=[],
                 counts=dict(marks=1, recipes=1, cache_count=0, wire_checks=1))


def result(phases=(), outcome='failed'):
    return dict(format=profile.FORMAT, kind='result', outcome=outcome, completed_phases=list(phases))


class ProfileGuards(unittest.TestCase):
    def test_module_import_does_not_import_or_construct_fixture(self):
        tree = ast.parse(PATH.read_text())
        imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
        self.assertFalse(any('tests.' in ast.unparse(node) or 'vonneumann.' in ast.unparse(node) for node in imports))
        child = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'profile_child')
        self.assertIn('for serial in range(930)', ast.unparse(child))
        self.assertNotIn('tests.test_prospective_artifacts', profile.sys.modules)

    def test_events_are_canonical_bounded_exact_numeric_metadata(self):
        wire = profile.bounded_event(complete())
        self.assertTrue(wire.endswith(b'\n'))
        self.assertEqual(json.loads(wire), complete())
        for mutation in ({'wire': 'private'}, {'counts': {'marks': 1}}, {'phase': 'unknown'},
                         {'wall_seconds': float('nan')}, {'cpu_seconds': True}):
            with self.subTest(mutation=mutation), self.assertRaises(profile.Refused):
                profile.bounded_event({**complete(), **mutation})

    def test_unknown_output_claims_and_arbitrary_exception_text_are_rejected(self):
        for field in ('claims', 'exception', 'environment', 'body', 'accepted'):
            with self.subTest(field=field), self.assertRaises(profile.Refused):
                profile.validate_event({**frame(), field: 'unexpected'})
        for field, value in profile.CLAIMS.items():
            if field not in ('synthetic_only', 'native_arm64'):
                self.assertIs(value, False)

    def test_duplicate_json_keys_and_noncanonical_frames_are_refused(self):
        for raw in (b'{"format":"a","format":"b"}\n', profile.bounded_event(frame()).replace(b':', b': ', 1)):
            with self.subTest(raw=raw), self.assertRaises(profile.Refused):
                profile.Events().add_line(raw)

    def test_byte_and_count_caps_fail_before_appending(self):
        wire = profile.bounded_event(frame())
        for name, cap in (('MAX_EVENT_BYTES', len(wire)-1), ('MAX_CHILD_BYTES', len(wire)-1), ('MAX_EVENTS', 0)):
            events = profile.Events()
            with patch.object(profile, name, cap), self.assertRaises(profile.Refused):
                events.add_line(wire)
            self.assertEqual(events.events, [])

    def test_phase_begin_never_becomes_completion_or_full_result(self):
        events = profile.Events(); events.add_line(profile.bounded_event(frame()))
        with self.assertRaises(profile.Refused):
            events.add_line(profile.bounded_event(result(['fixture'], 'complete')))
        events.add_line(profile.bounded_event(result()))
        self.assertEqual(events.completed, [])
        self.assertEqual(events.events[-1]['outcome'], 'failed')

    def test_phase_order_and_required_skips_are_refused(self):
        for event in (frame('phase_skip'), frame(phase='cold_marks'), complete()):
            with self.subTest(event=event), self.assertRaises(profile.Refused):
                profile.Events().add_line(profile.bounded_event(event))

    def test_completion_requires_all_required_phases_and_explicit_optional_disposition(self):
        events = profile.Events()
        for phase in profile.PHASES[:7]:
            events.add_line(profile.bounded_event(frame(phase=phase)))
            events.add_line(profile.bounded_event(complete(phase)))
        with self.assertRaises(profile.Refused):
            events.add_line(profile.bounded_event(result(profile.PHASES[:7], 'complete')))
        for phase in profile.PHASES[7:]:
            events.add_line(profile.bounded_event(frame('phase_skip', phase)))
        events.add_line(profile.bounded_event(result(profile.PHASES[:7], 'complete')))
        self.assertEqual(events.completed, list(profile.PHASES[:7]))
        with self.assertRaises(profile.Refused):
            events.add_line(profile.bounded_event(frame()))

    def test_meter_emits_no_completion_after_failure(self):
        emitted = []; meter = profile.Meter(emitted.append)
        with self.assertRaises(ValueError):
            with meter.phase('fixture', lambda: complete()['counts']):
                meter.call('literal_recipe', lambda: (_ for _ in ()).throw(ValueError('synthetic')))
        self.assertEqual([event['kind'] for event in emitted], ['phase_begin'])
        self.assertEqual(meter.completed, [])
        self.assertEqual(meter.units['literal_recipe']['failed'], 1)

    def test_meter_keeps_only_eight_numeric_slow_calls(self):
        meter = profile.Meter(lambda _: None)
        for serial in range(20):
            self.assertEqual(meter.call('reader_mark', lambda value: value, serial), serial)
        unit = meter.units['reader_mark']
        self.assertEqual((unit['calls'], unit['completed'], unit['failed']), (20, 20, 0))
        self.assertEqual(len(unit['slowest_eight']), 8)
        sample = complete(); sample['units'] = [unit]
        profile.validate_event(sample)
        damaged = deepcopy(sample); damaged['units'][0]['slowest_eight'][1]['call'] = damaged['units'][0]['slowest_eight'][0]['call']
        with self.assertRaises(profile.Refused): profile.validate_event(damaged)

    def test_fixture_network_guard_and_child_no_private_or_descendant_paths(self):
        child = ast.unparse(next(node for node in ast.parse(PATH.read_text()).body
                                if isinstance(node, ast.FunctionDef) and node.name == 'profile_child'))
        self.assertLess(child.index('with deny_network()'), child.index('from tests.test_prospective_artifacts'))
        for event, args in [('open', ('/synthetic/ssl/evidence.json',)), ('open', ('/synthetic/.env.local',)),
                            ('subprocess.Popen', ()), ('os.fork', ())]:
            with self.subTest(event=event, args=args), self.assertRaises(profile.Refused):
                profile.child_guard(event, args)

    def test_child_environment_does_not_copy_inherited_secrets_or_configuration(self):
        with patch.dict(os.environ, {'UNRELATED_TOKEN': 'fake-token', 'PYTHONPATH': '/fake', 'HOME': '/fake'}, clear=True):
            environment = profile.minimal_environment()
        self.assertFalse({'UNRELATED_TOKEN', 'PYTHONPATH', 'HOME'} & environment.keys())
        self.assertEqual(environment['PYTHON_DOTENV_DISABLED'], '1')

    def test_no_child_cleanup_does_not_signal_any_process(self):
        with patch.object(profile.os, 'killpg') as kill:
            self.assertEqual(profile.finish_child(None, 1),
                             {'started': False, 'reaped': True, 'exit_code': None, 'kill_sent': False})
        kill.assert_not_called()

    def test_normal_exit_is_reaped_without_killing_at_pipe_eof(self):
        child = Mock(pid=123, returncode=None); child.poll.side_effect = [None, 0]
        def waited(**_): child.returncode = 0
        child.wait.side_effect = waited
        with patch.object(profile.os, 'killpg') as kill:
            settled = profile.finish_child(child, profile.time.monotonic()+3)
        self.assertTrue(settled['reaped']); self.assertFalse(settled['kill_sent']); kill.assert_not_called()
        child.stdout.close.assert_called_once(); child.stderr.close.assert_called_once()

    def test_live_owned_child_is_killed_and_reaped_before_any_persistence(self):
        child = Mock(pid=123, returncode=None); child.poll.return_value = None
        calls = []
        def waited(**_):
            calls.append('wait')
            if len(calls) == 1: raise subprocess.TimeoutExpired('synthetic', .2)
            child.returncode = -9
        child.wait.side_effect = waited
        with patch.object(profile.os, 'killpg', side_effect=lambda pid, sig: calls.append((pid, sig))):
            settled = profile.finish_child(child, profile.time.monotonic()+3)
        self.assertEqual(calls[1], (123, profile.signal.SIGKILL)); self.assertTrue(settled['reaped'])
        run = next(node for node in ast.parse(PATH.read_text()).body if isinstance(node, ast.FunctionDef) and node.name == 'run_once')
        finalizer = next(node for node in ast.walk(run) if isinstance(node, ast.Try) and node.finalbody)
        self.assertIn('finish_child(child, deadline)', ast.unparse(finalizer))
        final_save = [node for node in run.body if isinstance(node, ast.Expr)
                      and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == 'save_new'][-1]
        self.assertGreater(final_save.lineno, finalizer.end_lineno)

    def test_attempt_metadata_uses_exclusive_private_regular_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/'safe.json'; profile.save_new(target, {'safe': 1})
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError): profile.save_new(target, {'safe': 2})
            self.assertEqual(json.loads(target.read_bytes()), {'safe': 1})


if __name__ == '__main__':
    unittest.main(verbosity=2)
