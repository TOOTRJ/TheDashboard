"""Exercise the frozen delivery without requiring the current worker to stay frozen."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[2]/'services/vonneumann/research/paper-hosted-recovery-20261221'
spec = spec_from_file_location('bounded_delivery', HERE/'prepare.py')
delivery = module_from_spec(spec)
spec.loader.exec_module(delivery)


class BoundedDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name).resolve()
        cls.tools = cls.root/'tools'
        cls.data = delivery.assemble(cls.tools)
        cls.stage = cls.helper('hosted_staging.py')
        cls.parent = cls.helper('hosted_operator.py')
        cls.reader = cls.helper('hosted_receipts.py')
        cls.verifier = cls.helper('verify_receipts.py')

    @classmethod
    def helper(cls, name):
        return delivery.load(cls.tools/name, cls.data['after'][name])

    def test_frozen_package_round_trip_and_all_synthetic_guards(self):
        raw = delivery.checked(HERE/delivery.PACKAGE, self.data['package_sha256'], self.data['package_bytes'])
        members = self.stage.parse_package(raw, expected_sha256=self.stage.PACKAGE_SHA256)
        # Decode the reviewed archive into a throwaway fixture. Never run the worker.
        runtime = self.root/'runtime'
        for relative, body in members:
            if relative.startswith('runtime/'):
                path = self.root/relative
                self.assertTrue(path.resolve().is_relative_to(runtime))
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(body)
        self.assertTrue(delivery.verify(self.tools, runtime=runtime) == raw)
        delivery.tests(self.tools)
        with self.assertRaises(self.stage.Refused):
            self.stage.parse_package(raw, expected_sha256=self.verifier.progress_v2.PREVIOUS_PACKAGE)

    def test_both_gates_require_closed_mode_and_reject_credential_names(self):
        for helper in (self.stage, self.parent):
            helper.closed_guard(helper.CLOSED)
            for missing in helper.CLOSED:
                with self.subTest(missing=missing), self.assertRaisesRegex(helper.Refused, 'closed_mode'):
                    helper.closed_guard({k:v for k,v in helper.CLOSED.items() if k != missing})
            for key in self.reader.FORBIDDEN:
                with self.subTest(key=key), self.assertRaisesRegex(helper.Refused, 'unexpected_authority'):
                    helper.closed_guard({**helper.CLOSED, key: object()})
            with self.assertRaisesRegex(helper.Refused, 'closed_mode'):
                helper.closed_guard({**helper.CLOSED, 'VN_SERVICE_MODE':'collecting'})

    def test_attempt_directory_is_exclusive_even_when_empty(self):
        path = self.root/'occupied'
        path.mkdir()
        with patch.object(self.parent, 'ATTEMPT', path), self.assertRaises(FileExistsError):
            self.parent.create_attempt_directory()
        self.assertEqual(list(path.iterdir()), [])

    def test_refuse_changed_source_and_extra_material(self):
        with tempfile.TemporaryDirectory() as local:
            tools = Path(local).resolve()/'tools'
            delivery.assemble(tools)
            with (tools/'recovery_progress.py').open('ab') as stream:
                stream.write(b'\n')
            with self.assertRaisesRegex(ValueError, 'public_digest'):
                delivery.verify(tools)
            (tools/'unreviewed.py').touch()
            with self.assertRaisesRegex(ValueError, 'helper_inventory'):
                delivery.verify(tools)
            with self.assertRaises(FileExistsError):
                delivery.assemble(tools)

    def test_reporter_loaded_from_pinned_bytes_without_a_search_path(self):
        parent = self.helper('hosted_operator.py')
        self.assertIsNone(parent.progress_v2)
        reporter = (self.tools/'recovery_progress.py').read_bytes()
        with patch.object(parent.os, 'getuid', return_value=10001), \
             patch.object(parent.os, 'geteuid', return_value=10001), \
             patch.object(parent.os, 'environ', {}), \
             patch.object(parent, 'public_bytes', return_value=reporter) as read:
            parent.load_reporter()
        read.assert_called_once_with(parent.CODE/'recovery_progress.py', 131072)
        self.assertEqual(parent.progress_v2.FORMAT, self.verifier.progress_v2.FORMAT)
        self.assertNotEqual(parent.SOURCE, parent.progress_v2.PREVIOUS_RUNTIME)
        self.assertNotEqual(parent.PACKAGE_SHA256, parent.progress_v2.PREVIOUS_PACKAGE)

    def test_incomplete_monitor_output_is_only_prefix_evidence(self):
        progress = self.verifier.progress_v2
        frame = progress.Progress().frame('canonical_construction', 1., {})
        raw = self.parent.canonical(frame) + b'\n{"event":'
        events = self.parent.parse_events(raw, settled=False)
        partial = progress.process_snapshot(events, raw)
        self.assertTrue(partial['observed_prefix_only'])
        self.assertTrue(partial['incomplete_tail'])
        self.assertFalse(partial['result_seen'])
        with self.assertRaises(ValueError):
            progress.verify_snapshot(events, partial)
        with self.assertRaises(self.parent.Refused):
            self.parent.parse_events(raw, settled=True)


if __name__ == '__main__':
    unittest.main()
