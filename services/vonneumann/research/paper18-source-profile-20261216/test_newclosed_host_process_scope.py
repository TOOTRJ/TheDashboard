"""Exact forward-delta and old mocked guards; no actual host/proc/HTTP or UID drop."""
import ast
import base64
import hashlib
import importlib.util
from pathlib import Path
import shlex
import unittest
import zlib

HERE = Path(__file__).resolve().parent
OLD = HERE/'host_process_scope_diagnostic.py'
NEW = HERE/'newclosed_host_process_scope.py'
CHANGES = (
    (b'"""New diagnostic revision; preserves earlier metadata when a later read fails."""',
     b'"""Forward copy of executed125 scope diagnostic; pins closed deployment and app instance."""'),
    (b'60748965-98e6-45c2-80b0-d87f3718b8ba', b'6de5c84c-e346-4fd8-bbc4-9cb766cc166e'),
    (b'b7633c3a-56d2-4f05-b81d-7c8b7db0cfa2', b'cc27b941-bbfd-4fa4-9e01-2c3c37eb49a6'))


class NewClosedScopeGuards(unittest.TestCase):
    def test_only_docstring_deployment_and_expected_instance_change(self):
        original = OLD.read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(),
                         '125ac1ccb77b60432553c4a2bd9d48994fa4f42f461740e236243a4bd21b2568')
        expected = original
        for before, after in CHANGES:
            self.assertEqual(expected.count(before), 1)
            expected = expected.replace(before, after)
        self.assertEqual(NEW.read_bytes(), expected)

    def test_all_twelve_old_mocked_guards_apply_to_new_source(self):
        spec = importlib.util.spec_from_file_location('_new_closed_scope_suite', HERE/'test_host_process_scope_diagnostic.py')
        guards = importlib.util.module_from_spec(spec); spec.loader.exec_module(guards)
        spec = importlib.util.spec_from_file_location('_new_closed_scope_subject', NEW)
        subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)
        guards.PATH, guards.diagnostic = NEW, subject
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(guards.ScopeDiagnosticGuards)
        result = unittest.TestResult(); suite.run(result)
        self.assertEqual(result.testsRun, 12)
        self.assertEqual((result.failures, result.errors), ([], []))

    def test_public_command_expands_only_to_checksum_bound_new_source(self):
        raw = (HERE/'newclosed_host_process_scope_command.txt').read_bytes()
        self.assertLess(len(raw), 20*1024)
        parts = shlex.split(raw.decode('ascii')); self.assertEqual(parts[:4], ['python', '-I', '-B', '-c'])
        tree = ast.parse(parts[4])
        call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and ast.unparse(node.func) == 'base64.b64decode')
        decoder = zlib.decompressobj()
        source = decoder.decompress(base64.b64decode(ast.literal_eval(call.args[0]), validate=True), 16385)
        self.assertTrue(decoder.eof); self.assertFalse(decoder.unused_data or decoder.unconsumed_tail)
        self.assertEqual(source, NEW.read_bytes())
        self.assertIn('d.decompress(c, 16385)', ast.unparse(tree))


if __name__ == '__main__':
    unittest.main(verbosity=2)
