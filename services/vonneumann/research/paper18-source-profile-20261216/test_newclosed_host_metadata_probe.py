"""Pure byte-delta checks only; never invoke either host probe."""
import hashlib
import importlib.util
from pathlib import Path
import ast
import base64
import shlex
import unittest
import zlib

HERE = Path(__file__).resolve().parent
OLD = HERE/'host_metadata_probe.py'
NEW = HERE/'newclosed_host_metadata_probe.py'
OLD_DOC = b'"""Read-only Console metadata; no app import, private files, network or writes."""'
NEW_DOC = b'"""Forward copy of executed97b metadata probe; only closed deployment pin differs."""'
OLD_DEPLOYMENT = b'60748965-98e6-45c2-80b0-d87f3718b8ba'
NEW_DEPLOYMENT = b'6de5c84c-e346-4fd8-bbc4-9cb766cc166e'


class NewClosedMetadataGuards(unittest.TestCase):
    def test_forward_copy_changes_only_docstring_and_exact_deployment_literal(self):
        original, updated = OLD.read_bytes(), NEW.read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(),
                         '97b65446d32314f0be25cfd64884252bdeb300235c1c7f8acb02c3b7f6e98669')
        self.assertEqual(original.count(OLD_DOC), 1)
        self.assertEqual(original.count(OLD_DEPLOYMENT), 1)
        self.assertEqual(updated, original.replace(OLD_DOC, NEW_DOC).replace(OLD_DEPLOYMENT, NEW_DEPLOYMENT))

    def test_public_compressed_command_expands_only_the_reviewed_source(self):
        raw = (HERE/'newclosed_host_metadata_command.txt').read_bytes()
        self.assertLess(len(raw), 20*1024)
        parts = shlex.split(raw.decode('ascii')); self.assertEqual(parts[:4], ['python', '-I', '-B', '-c'])
        tree = ast.parse(parts[4])
        call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and ast.unparse(node.func) == 'base64.b64decode')
        compressed = base64.b64decode(ast.literal_eval(call.args[0]), validate=True)
        decoder = zlib.decompressobj(); source = decoder.decompress(compressed, 8193)
        self.assertTrue(decoder.eof); self.assertFalse(decoder.unused_data or decoder.unconsumed_tail)
        self.assertEqual(source, NEW.read_bytes())
        self.assertIn('d.decompress(c, 8193)', ast.unparse(tree))

    def test_all_existing_pure_metadata_guards_apply_to_the_new_source(self):
        spec = importlib.util.spec_from_file_location('_new_closed_probe_guard_suite', HERE/'test_host_metadata_probe.py')
        guards = importlib.util.module_from_spec(spec); spec.loader.exec_module(guards)
        spec = importlib.util.spec_from_file_location('_new_closed_probe_subject', NEW)
        subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)
        guards.PATH, guards.probe = NEW, subject
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(guards.HostMetadataGuards)
        result = unittest.TestResult(); suite.run(result)
        self.assertEqual(result.testsRun, 10)
        self.assertEqual((result.failures, result.errors), ([], []))


if __name__ == '__main__':
    unittest.main(verbosity=2)
