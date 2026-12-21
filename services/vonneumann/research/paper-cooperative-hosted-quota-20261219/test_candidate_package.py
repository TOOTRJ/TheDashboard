"""Tiny mocked public-package guards; never read/export real runtime source."""
from __future__ import annotations

import ast
import base64
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('_candidate_package_guards',HERE/'build_candidate_package.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)


class Fixture:
    """142 tiny inert old members and the single new path, under an owned temp."""
    def __enter__(self):
        self.temp=tempfile.TemporaryDirectory(prefix='dashboard-candidate-package-guard-',dir='/private/tmp')
        self.root=Path(self.temp.name);self.worker=self.root/'worker';self.harness=self.root/'harness'
        self.worker.mkdir();self.harness.mkdir();self.legacy=self.root/'old.json'
        old_paths=sorted([*b.REQUIRED,*[f'vonneumann/module{index:03}.py' for index in range(136)]])
        records=[]
        for path in old_paths:
            file=self.worker/path;file.parent.mkdir(parents=True,exist_ok=True)
            raw=b'# inert public mock; importing this is forbidden\n' if path.endswith('.py') else b'locked mock\n'
            file.write_bytes(raw);records.append(b.record(path,raw))
        current=self.worker/b.NEW_PATH;current.parent.mkdir(parents=True,exist_ok=True);current.write_bytes(b'# new inert mock\n')
        old={'lock_sha256':next(value['sha256'] for value in records if value['path']=='requirements.txt'),
             'python_executable_sha256':'c'*64,'records':records,
             'requirements':{f'package{i}':'1.0' for i in range(51)},'runtime_sha256':b.sha(b.canonical(records))}
        self.legacy.write_bytes(b.canonical(old))
        paths=tuple(sorted([*old_paths,b.NEW_PATH]));new_records=[b.record(path,(self.worker/path).read_bytes()) for path in paths]
        harness={name:b'# inert code; never execute\n' for name in ('adapter.py','trial_cooperative.py')}
        for name,raw in harness.items():(self.harness/name).write_bytes(raw)
        overrides={'WORKER':self.worker,'HERE':self.harness,'LEGACY':self.legacy,
            'LEGACY_SHA256':b.sha(self.legacy.read_bytes()),'OLD_RUNTIME_SHA256':old['runtime_sha256'],
            'RUNTIME_BYTES':sum(value['bytes'] for value in new_records),'RUNTIME_SHA256':b.sha(b.canonical(new_records)),
            'HARNESS_SHA256':{name:b.sha(raw) for name,raw in harness.items()}}
        self.stack=ExitStack()
        for name,value in overrides.items():self.stack.enter_context(patch.object(b,name,value))
        self.paths=paths;self.old=old
        return self
    def __exit__(self,*args):self.stack.close();self.temp.cleanup()


class CandidatePackageGuards(unittest.TestCase):
    def test_mock_build_has_exact146_and_preserves_old_dependency_metadata(self):
        with Fixture() as fixture:
            outputs=b.build();package=b.strict_json(outputs['package.json'],b.MAX_PACKAGE_BYTES,canonical_required=True)
            manifest=package['manifest'];self.assertEqual(len(manifest['records']),146)
            self.assertEqual(package['manifest_sha256'],b.sha(outputs['package-manifest.json']))
            self.assertEqual(b.canonical(manifest),outputs['package-manifest.json'])
            current=json.loads(outputs['runtime-manifest.json'])
            self.assertEqual(len(current['records']),143)
            self.assertEqual(set(current),set(fixture.old))
            for key in ('lock_sha256','python_executable_sha256','requirements'):self.assertEqual(current[key],fixture.old[key])
            self.assertEqual(current['runtime_sha256'],b.RUNTIME_SHA256)
            for record,text in zip(manifest['records'],package['contents_base64']):
                raw=base64.b64decode(text,validate=True)
                self.assertEqual(record,b.record(record['path'],raw))
            self.assertEqual(outputs,b.build())

    def test_mock_source_is_never_imported_or_executed(self):
        tree=ast.parse((HERE/'build_candidate_package.py').read_bytes())
        self.assertFalse(any(isinstance(node,(ast.Import,ast.ImportFrom)) and
                             ((isinstance(node,ast.ImportFrom) and (node.module or '').startswith(('vonneumann','tests')))
                              or (isinstance(node,ast.Import) and any(item.name.startswith(('vonneumann','tests')) for item in node.names)))
                             for node in ast.walk(tree)))
        calls={node.func.id for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Name)}
        self.assertFalse(calls&{'exec','eval','compile','__import__'})
        self.assertNotIn('subprocess',(HERE/'build_candidate_package.py').read_text())
        with Fixture() as fixture:
            (fixture.worker/'vonneumann/module000.py').write_bytes(b'raise AssertionError("must never execute")\n')
            with self.assertRaises(b.Refused):b.build()  # fingerprint refuses; no module side effect

    def test_manifest_and_harness_pins_fail_closed(self):
        with Fixture() as fixture:
            with patch.object(b,'HARNESS_SHA256',{'adapter.py':'0'*64,'trial_cooperative.py':'0'*64}):
                with self.assertRaises(b.Refused):b.build()
            (fixture.harness/'adapter.py').write_bytes(b'changed')
            with self.assertRaises(b.Refused):b.build()
        with Fixture() as fixture:
            fixture.legacy.write_bytes(fixture.legacy.read_bytes()+b' ')
            with self.assertRaises(b.Refused):b.build()

    def test_extra_or_missing_runtime_source_is_not_silently_packaged(self):
        with Fixture() as fixture:
            (fixture.worker/'vonneumann/unreviewed.py').write_bytes(b'')
            with self.assertRaises(b.Refused):b.build()
        with Fixture() as fixture:
            (fixture.worker/'vonneumann/module000.py').unlink()
            with self.assertRaises(b.Refused):b.build()

    def test_symlink_file_and_directory_and_hardlink_are_refused(self):
        with Fixture() as fixture:
            target=fixture.worker/'vonneumann/module000.py';target.unlink();target.symlink_to(fixture.legacy)
            with self.assertRaises((b.Refused,OSError)):b.build()
        with Fixture() as fixture:
            target=fixture.worker/'vonneumann/core';(target/'cooperative_work.py').unlink();target.rmdir();target.symlink_to(fixture.harness,target_is_directory=True)
            with self.assertRaises((b.Refused,OSError)):b.build()
        with Fixture() as fixture:
            source=fixture.worker/'requirements.txt';os.link(source,fixture.root/'hardlink')
            with self.assertRaises(b.Refused):b.build()

    def test_read_member_rejects_fifo_and_size_and_path_escape(self):
        with Fixture() as fixture:
            os.mkfifo(fixture.root/'fifo')
            with self.assertRaises(b.Refused):b.read_member(fixture.root,'fifo')
            with self.assertRaises(b.Refused):b.read_member(fixture.worker,'requirements.txt',1)
            for path in ('../old.json','/etc/passwd','a/../b','a//b','a\\b','.env','ssl/.env.local'):
                with self.subTest(path=path):
                    with self.assertRaises(b.Refused):b.read_member(fixture.worker,path)

    def test_changes_after_first_read_are_detected_by_second_hash_pass(self):
        with Fixture() as fixture:
            original=b.read_member;changed=[False]
            def read(root,path,maximum=b.MAX_MEMBER_BYTES):
                raw=original(root,path,maximum)
                if root==fixture.harness and path=='trial_cooperative.py' and not changed[0]:
                    target=fixture.worker/'vonneumann/module000.py';target.write_bytes(b'changed after first read')
                    changed[0]=True
                return raw
            with patch.object(b,'read_member',side_effect=read):
                with self.assertRaises(b.Refused):b.build()
            self.assertTrue(changed[0])

    def test_cache_private_contents_are_not_read_or_packaged(self):
        with Fixture() as fixture:
            cache=fixture.worker/'vonneumann/__pycache__';cache.mkdir();(cache/'private.py').write_bytes(b'never read')
            secret=fixture.worker/'ssl';secret.mkdir();(secret/'key.txt').write_bytes(b'mock secret')
            actual=b.build();package=json.loads(actual['package.json'])
            self.assertFalse(any('ssl' in record['path'].split('/') or '__pycache__' in record['path'].split('/')
                                 for record in package['manifest']['records']))
            self.assertNotIn(b'mock secret',actual['package.json'])

    def test_cumulative_runtime_and_member_and_envelope_bounds(self):
        with Fixture() as fixture:
            with patch.object(b,'RUNTIME_BYTES',1):
                with self.assertRaises(b.Refused):b.build()
        record=b.record('runtime/public.py',b'1234')
        with patch.object(b,'MAX_TOTAL_BYTES',3):
            with self.assertRaises(b.Refused):b.make_envelope([record],[b'1234'])
        with patch.object(b,'MAX_MEMBER_BYTES',3):
            with self.assertRaises(b.Refused):b.make_envelope([record],[b'1234'])
        with patch.object(b,'MAX_PACKAGE_BYTES',8):
            with self.assertRaises(b.Refused):b.make_envelope([record],[b'1234'])
        with self.assertRaises(b.Refused):b.make_envelope([record,record],[b'1234',b'1234'])

    def test_strict_json_and_exclusive_write_are_fail_closed(self):
        with self.assertRaises(b.Refused):b.strict_json(b'{"a":1,"a":2}',100)
        with self.assertRaises(b.Refused):b.strict_json(b'{"a":NaN}',100)
        with self.assertRaises(b.Refused):b.strict_json(b'{ "a": 1 }',100,canonical_required=True)
        with tempfile.TemporaryDirectory(prefix='dashboard-package-write-guard-',dir='/private/tmp') as directory:
            path=Path(directory)/'public.json';b.save_new(path,b'{}')
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):b.save_new(path,b'changed')
            self.assertEqual(path.read_bytes(),b'{}')


if __name__=='__main__':unittest.main()
