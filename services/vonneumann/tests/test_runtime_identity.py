"""Deployment source readback excludes private and generated runtime files."""
import json
from pathlib import Path
import tempfile
import unittest

from vonneumann.server.runtime_identity import REQUIRED, source_identity


class RuntimeSourceIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='dashboard-source-identity-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        for name in (*REQUIRED, 'vonneumann/main.py'):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('public source\n')

    def test_fingerprint_changes_with_executed_source_but_excludes_credentials_and_generated_files(self):
        original = source_identity(self.root)
        for name in ('.env', 'ssl/key.txt', 'vonneumann/__pycache__/module.pyc'):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('synthetic private value')
        self.assertEqual(source_identity(self.root), original)
        self.assertNotIn('synthetic private value', json.dumps(original))
        (self.root / 'vonneumann/main.py').write_text('changed public source\n')
        self.assertNotEqual(source_identity(self.root)['sha256'], original['sha256'])

    def test_missing_or_symlinked_public_source_cannot_supply_an_accepted_identity(self):
        path = self.root / 'vonneumann/main.py'
        path.unlink()
        path.symlink_to(self.root / 'requirements.txt')
        with self.assertRaises(RuntimeError):
            source_identity(self.root)
        path.unlink()
        path.write_bytes(b'')
        self.assertEqual(source_identity(self.root)['files'], len(REQUIRED) + 1)
        (self.root / REQUIRED[0]).unlink()
        with self.assertRaises(FileNotFoundError):
            source_identity(self.root)
