"""Metadata-write faults must not strand a task-owned container. No Docker/I/O."""
import importlib.util
from pathlib import Path
import time
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('operator_cleanup_under_test', HERE / 'observed_operator.py')
operator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(operator)


class CleanupWriteFaults(unittest.TestCase):
    def fixture(self, *, resolved='owned-id', fail_save=False):
        calls = []
        def resolve(call, token):
            calls.append(('resolve', token))
            return resolved
        def cleanup(call, cid, token):
            calls.append(('cleanup', cid, token))
            return {'inspect_absence': True}
        def save(path, value):
            calls.append(('save', path.name))
            if fail_save:
                raise OSError('synthetic private disk failure')
        return SimpleNamespace(resolve_uncertain_create=resolve, cleanup=cleanup, save=save), calls

    def test_known_owned_container_is_cleaned_even_when_first_receipt_write_fails(self):
        helper, calls = self.fixture(fail_save=True)
        call = SimpleNamespace(deadline=123)
        with self.assertRaises(OSError):
            operator.finish_owned_attempt(helper, call, Path('/unused'), 'owned-id', 'unit-token', [],
                                          'synthetic_failure', time.monotonic())
        self.assertEqual(calls, [('cleanup', 'owned-id', 'unit-token'), ('save', 'cgroup-samples-original.json')])
        self.assertIsNone(call.deadline)

    def test_uncertain_create_is_resolved_and_cleaned_before_any_receipt_write(self):
        helper, calls = self.fixture(fail_save=True)
        with self.assertRaises(OSError):
            operator.finish_owned_attempt(helper, SimpleNamespace(deadline=123), Path('/unused'),
                                          None, 'unit-token', [], None, time.monotonic())
        self.assertEqual(calls[:2], [('resolve', 'unit-token'), ('cleanup', 'owned-id', 'unit-token')])
        self.assertEqual(calls[2], ('save', 'cgroup-samples-original.json'))

    def test_no_created_container_does_not_dispatch_a_stop_or_removal(self):
        helper, calls = self.fixture(resolved=None)
        operator.finish_owned_attempt(helper, SimpleNamespace(deadline=123), Path('/unused'),
                                      None, 'unit-token', [], None, time.monotonic())
        self.assertEqual(calls, [('resolve', 'unit-token'), ('save', 'cgroup-samples-original.json'),
                                 ('save', 'cleanup-original.json')])


if __name__ == '__main__':
    unittest.main()
