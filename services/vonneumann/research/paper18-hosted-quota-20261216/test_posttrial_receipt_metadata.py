"""Synthetic metadata/stream guards only: no staging, host or HTTP reads."""
import ast
from contextlib import ExitStack
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('_posttrial_metadata_guards', HERE/'posttrial_receipt_metadata.py')
helper = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(helper)


def info(**changes):
    values = dict(st_dev=1, st_ino=2, st_uid=10001, st_gid=10001, st_mode=stat.S_IFREG | 0o600,
                  st_nlink=1, st_size=3, st_mtime_ns=1, st_ctime_ns=1)
    values.update(changes); return SimpleNamespace(**values)


class FakePath:
    def __init__(self, metadata): self.metadata = metadata
    def __truediv__(self, _): return self
    def lstat(self):
        if self.metadata is None: raise FileNotFoundError()
        return self.metadata


class Stream(io.BytesIO):
    def fileno(self): return 777


class ReceiptMetadataGuards(unittest.TestCase):
    def test_only_exact_seven_outputs_and_known_caps(self):
        self.assertEqual(set(helper.FILES), {'hosted-attempt-original.json', 'hosted-cleanup-original.json',
            'hosted-process-original.json', 'hosted-events-original.json', 'hosted-samples-original.json',
            'hosted-stdout-private.bin', 'hosted-stderr-private.bin'})
        self.assertEqual({cap for name, cap in helper.FILES.items() if name.endswith('.bin')}, {262144})
        self.assertEqual({cap for name, cap in helper.FILES.items() if name.endswith('.json')}, {1048576})

    def test_stable_private_bytes_publish_only_metadata_and_sha(self):
        metadata = info(st_size=14); raw = b'private-marker'
        with ExitStack() as stack:
            stack.enter_context(patch.object(helper, 'STAGING', FakePath(metadata)))
            stack.enter_context(patch.object(helper.os, 'open', return_value=777))
            stack.enter_context(patch.object(helper.os, 'fdopen', return_value=Stream(raw)))
            stack.enter_context(patch.object(helper.os, 'fstat', return_value=metadata))
            selected = helper.file_metadata('hosted-events-original.json', 100)
        self.assertEqual(selected['status'], 'stable')
        self.assertEqual(selected['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertNotIn('private-marker', json.dumps(selected))

    def test_invalid_metadata_never_opens_content(self):
        for change in ({'st_uid': 0}, {'st_gid': 0}, {'st_mode': stat.S_IFREG | 0o644},
                       {'st_nlink': 2}, {'st_mode': stat.S_IFLNK | 0o600}, {'st_size': 101}):
            with self.subTest(change=change), patch.object(helper, 'STAGING', FakePath(info(**change))), patch.object(helper.os, 'open') as opening:
                selected = helper.file_metadata('hosted-events-original.json', 100)
                self.assertEqual(selected['status'], 'invalid_metadata'); opening.assert_not_called()

    def test_missing_is_explicit_without_any_open(self):
        with patch.object(helper, 'STAGING', FakePath(None)), patch.object(helper.os, 'open') as opening:
            self.assertEqual(helper.file_metadata('hosted-events-original.json', 100), {'status': 'missing'})
        opening.assert_not_called()

    def test_changed_identity_has_no_download_hash(self):
        metadata, changed = info(), info(st_ctime_ns=2)
        with patch.object(helper, 'STAGING', FakePath(metadata)), patch.object(helper.os, 'open', return_value=777),\
             patch.object(helper.os, 'fdopen', return_value=Stream(b'abc')), patch.object(helper.os, 'fstat', side_effect=[metadata, changed]):
            selected = helper.file_metadata('hosted-events-original.json', 100)
        self.assertEqual(selected['status'], 'changed'); self.assertNotIn('sha256', selected)

    def test_empty_stderr_is_valid_and_oversize_stream_refuses(self):
        for raw, size, maximum, expected in ((b'', 0, 3, 'stable'), (b'abcd', 3, 3, 'changed_or_invalid')):
            metadata = info(st_size=size)
            with self.subTest(raw=raw), patch.object(helper, 'STAGING', FakePath(metadata)),\
                 patch.object(helper.os, 'open', return_value=777), patch.object(helper.os, 'fdopen', return_value=Stream(raw)),\
                 patch.object(helper.os, 'fstat', return_value=metadata):
                self.assertEqual(helper.file_metadata('hosted-stderr-private.bin', maximum)['status'], expected)

    def test_public_health_identity_has_no_closed_mode_inference(self):
        document = {'alive': True, 'version': 'paper-service-v6', 'runtime': {
            'format': 'dashboard-runtime-public-source-v1', 'bytes': 2113754, 'files': 142,
            'sha256': helper.SOURCE, 'uid': 10001, 'python': '3.12.14', 'instance_id': helper.INSTANCE}}
        self.assertTrue(helper.health_identity(json.dumps(document).encode()))
        document['runtime']['instance_id'] = 'different'
        self.assertFalse(helper.health_identity(json.dumps(document).encode()))
        with self.assertRaises(ValueError): helper.health_identity(b'{"runtime":{},"runtime":{}}')

    def test_source_has_one_bounded_direct_health_request_and_no_receipt_parser(self):
        tree = ast.parse((HERE/'posttrial_receipt_metadata.py').read_bytes())
        functions = {node.name: ast.unparse(node) for node in tree.body if isinstance(node, ast.FunctionDef)}
        self.assertIn("HTTPConnection('127.0.0.1', 8080, timeout=5)", functions['health_metadata'])
        self.assertIn('signal.setitimer(signal.ITIMER_REAL, 5)', functions['health_metadata'])
        self.assertIn('response.read(4097)', functions['health_metadata'])
        self.assertNotIn('json.loads', functions['file_metadata'])
        self.assertIn("'acceptance_established': False", functions['probe'])
        self.assertNotIn('setuid', ast.unparse(tree)); self.assertNotIn('subprocess', ast.unparse(tree))

    def test_narrow_selected_receipts_never_publish_unknown_strings_or_infer_verdict(self):
        values = {'hosted-cleanup-original.json': {'child_created': True, 'reaped': True, 'group_absent': True,
                      'forced_kill': False, 'child_pid': 222, 'returncode': 0, 'unknown': 'private-marker'},
                  'hosted-process-original.json': {'reason': 'operator_interrupted', 'stdout_bytes': 10,
                      'stderr_bytes': 0, 'whole_seconds': 300, 'unknown': 'private-marker'},
                  'hosted-events-original.json': [{'event': 'progress', 'stage': 'service_recovery',
                      'elapsed_seconds': 220, 'validated_counts': {'verified_entries': 0}, 'unknown': 'private-marker'}]}
        with patch.object(helper, 'selected_json', side_effect=lambda name, _: values[name]):
            selected = helper.receipt_summary({})
        self.assertEqual(selected['process']['reason'], 'operator_interrupted')
        self.assertEqual(selected['events']['count'], 1); self.assertEqual(selected['events']['result_count'], 0)
        self.assertNotIn('private-marker', json.dumps(selected)); self.assertNotIn('accepted', selected)
        values['hosted-process-original.json']['reason'] = 'private-marker'
        values['hosted-events-original.json'][0]['elapsed_seconds'] = float('inf')
        with patch.object(helper, 'selected_json', side_effect=lambda name, _: values[name]): selected = helper.receipt_summary({})
        self.assertEqual(selected['process']['reason'], 'other'); self.assertFalse(selected['events']['available'])


if __name__ == '__main__': unittest.main(verbosity=2)
