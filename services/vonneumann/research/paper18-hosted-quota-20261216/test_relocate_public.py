"""Mocked relocation ordering only; never inspect /app or perform a rename."""
from contextlib import ExitStack
import hashlib
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('_public_relocation_guard', HERE/'relocate_public.py')
relocator = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(relocator)


class RelocationGuards(unittest.TestCase):
    def test_exact_three_public_source_sizes_and_hashes(self):
        for name, (size, digest) in relocator.FILES.items():
            raw = (HERE/name).read_bytes()
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (size, digest))

    def fake_run(self, fail_name=None):
        calls = []; moved = set(); snapshots = {name: (1, name) for name in relocator.FILES}
        def listing(path):
            names = {'code', 'input'} if path == relocator.STAGING else moved if path == relocator.DESTINATION else ()
            return iter(path/name for name in names)
        def check(path, size, digest):
            calls.append(('check', path.name))
            if path.name == fail_name: raise ValueError('synthetic')
            return snapshots[path.name]
        def rename(source, destination):
            calls.append(('rename', source.name)); self.assertEqual(destination, relocator.DESTINATION/source.name)
            self.assertEqual(source.parent, relocator.APP); moved.add(source.name)
        with ExitStack() as stack:
            for name, replacement in {'guard': Mock(), 'directory': Mock(return_value=(1, 2)),
                'absent': Mock(), 'checked_copy': check, 'file_identity': lambda value: value}.items():
                stack.enter_context(patch.object(relocator, name, replacement))
            stack.enter_context(patch.object(Path, 'iterdir', listing))
            stack.enter_context(patch.object(Path, 'lstat', lambda path: snapshots[path.name]))
            stack.enter_context(patch.object(relocator.os, 'rename', rename))
            if fail_name:
                with self.assertRaises(ValueError): relocator.relocate()
                result = None
            else: result = relocator.relocate()
        return calls, result

    def test_late_public_validation_failure_performs_no_rename(self):
        calls, _ = self.fake_run('runtime-manifest.json')
        self.assertEqual(calls, [('check', name) for name in relocator.FILES])

    def test_all_three_validated_before_only_three_fixed_renames_then_rehashed(self):
        calls, result = self.fake_run()
        names = list(relocator.FILES)
        self.assertEqual(calls, [('check', name) for name in names]
            + [('rename', name) for name in names] + [('check', name) for name in names])
        self.assertTrue(result['ok']); self.assertEqual(result['private_bodies_read'], 0)
        self.assertFalse(result['canonical_app_files_changed'])


if __name__ == '__main__': unittest.main(verbosity=2)
