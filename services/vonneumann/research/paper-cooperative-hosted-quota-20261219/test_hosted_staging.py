"""Small synthetic parser/action guards; no candidate generation or host action."""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
import base64
import importlib.util
import io
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import call, patch


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('_cooperative_staging_guards', HERE/'hosted_staging.py')
staging = importlib.util.module_from_spec(spec)
spec.loader.exec_module(staging)


class StagingGuards(unittest.TestCase):
    def setUp(self):
        # These inert, tiny bytes are not the actual 146-member candidate.
        lock = ''.join(f'synthetic-package-{n}==1.0\n' for n in range(51)).encode()
        runtime = {name: b'# synthetic public member\n' for name in staging.REQUIRED}
        runtime['requirements.txt'] = lock
        runtime['vonneumann/synthetic.py'] = b'# synthetic module\n'
        rows = [{'path': name, 'bytes': len(body), 'sha256': staging.sha(body)}
                for name, body in sorted(runtime.items())]
        source = staging.sha(staging.canonical(rows))
        code = {'adapter.py': b'# synthetic adapter\n', 'trial_cooperative.py': b'# synthetic trial\n'}
        code['runtime-manifest.json'] = staging.canonical({
            'lock_sha256': staging.sha(lock), 'python_executable_sha256': staging.BINARY,
            'records': rows, 'runtime_sha256': source,
            'requirements': {f'synthetic-package-{n}': '1.0' for n in range(51)}})
        members = sorted([(f'runtime/{name}', body) for name, body in runtime.items()]
                         + [(f'code/{name}', body) for name, body in code.items()])
        manifest = {'format': staging.MANIFEST_FORMAT, 'records': [
            {'path': name, 'bytes': len(body), 'sha256': staging.sha(body)} for name, body in members]}
        self.package = {'format': staging.PACKAGE_FORMAT, 'manifest': manifest,
                        'manifest_sha256': staging.sha(staging.canonical(manifest)),
                        'contents_base64': [base64.b64encode(body).decode() for _, body in members]}
        self.members = members
        context = patch.multiple(staging, SOURCE=source, LOCK=staging.sha(lock),
            RUNTIME_FILES=len(runtime), RUNTIME_BYTES=sum(map(len, runtime.values())), MEMBERS=len(members),
            CODE_SHA256={name: staging.sha(code[name]) for name in ('adapter.py', 'trial_cooperative.py')})
        context.start(); self.addCleanup(context.stop)

    def raw(self, value=None, *, refresh=True):
        value = deepcopy(self.package if value is None else value)
        if refresh: value['manifest_sha256'] = staging.sha(staging.canonical(value['manifest']))
        return staging.canonical(value)

    def parse(self, value=None, *, refresh=True):
        raw = self.raw(value, refresh=refresh)
        return staging.parse_package(raw, expected_sha256=staging.sha(raw))

    def test_tiny_complete_package_returns_exact_ordered_bytes_without_filesystem(self):
        with patch.object(staging.os, 'open', side_effect=AssertionError('filesystem forbidden')):
            self.assertEqual(self.parse(), self.members)

    def test_all_hash_layers_and_exact_requirement_versions_are_required(self):
        raw = self.raw()
        for pin in ('0'*64, 'a'*64, 'not-a-digest'):
            with self.subTest(pin=pin), self.assertRaises(staging.Refused):
                staging.parse_package(raw, expected_sha256=pin)
        bad = deepcopy(self.package); bad['manifest_sha256'] = 'a'*64
        with self.assertRaises(staging.Refused): self.parse(bad, refresh=False)
        for key, replacement in [('runtime_sha256', 'a'*64), ('lock_sha256', 'a'*64),
                                 ('python_executable_sha256', 'a'*64), ('requirements', {})]:
            bad = deepcopy(self.package)
            index = next(i for i, row in enumerate(bad['manifest']['records'])
                         if row['path'] == 'code/runtime-manifest.json')
            inner = staging.strict_json(base64.b64decode(bad['contents_base64'][index]), 65536)
            inner[key] = replacement; body = staging.canonical(inner)
            bad['contents_base64'][index] = base64.b64encode(body).decode()
            bad['manifest']['records'][index].update(bytes=len(body), sha256=staging.sha(body))
            with self.subTest(key=key), self.assertRaises(staging.Refused): self.parse(bad)

    def test_duplicate_missing_unordered_private_and_escaping_members_refuse(self):
        rows = self.package['manifest']['records']
        for name in ('../outside', '/absolute', 'code/.env', 'code/private.key',
                     'runtime/ssl/private.py', 'runtime/vonneumann/../escape.py', 'code\\adapter.py'):
            bad = deepcopy(self.package); bad['manifest']['records'][0]['path'] = name
            with self.subTest(path=name), self.assertRaises(staging.Refused): self.parse(bad)
        duplicate = deepcopy(self.package)
        duplicate['manifest']['records'][1] = deepcopy(rows[0])
        duplicate['contents_base64'][1] = duplicate['contents_base64'][0]
        missing = deepcopy(self.package); missing['manifest']['records'].pop(); missing['contents_base64'].pop()
        unordered = deepcopy(self.package)
        unordered['manifest']['records'].reverse(); unordered['contents_base64'].reverse()
        for bad in (duplicate, missing, unordered):
            with self.assertRaises(staging.Refused): self.parse(bad)

    def test_noncanonical_duplicate_json_bytes_types_and_b64_refuse(self):
        raw = self.raw()
        for wire in (b' '+raw, raw.replace(b'"format":', b'"format":"duplicate","format":', 1)):
            with self.assertRaises(staging.Refused):
                staging.parse_package(wire, expected_sha256=staging.sha(wire))
        for size in (True, -1, staging.MAX_MEMBER_BYTES+1):
            bad = deepcopy(self.package); bad['manifest']['records'][0]['bytes'] = size
            with self.assertRaises(staging.Refused): self.parse(bad)
        for encoded in ('Zh==', 'not base64!', 'é', self.package['contents_base64'][0]+'\n'):
            bad = deepcopy(self.package); bad['contents_base64'][0] = encoded
            with self.assertRaises(staging.Refused): self.parse(bad)
        bad = deepcopy(self.package); bad['manifest']['records'][0]['private_config'] = 'forbidden'
        with self.assertRaises(staging.Refused): self.parse(bad)

    @contextmanager
    def sealed_action(self, raw):
        events = []; before = ('unchanged input metadata',)
        def children(path):
            return iter([staging.INCOMING] if path == staging.NEW else [staging.PACKAGE])
        with ExitStack() as stack:
            stack.enter_context(patch.object(staging, 'guard', side_effect=lambda: events.append('guard')))
            old = stack.enter_context(patch.object(staging, 'old_input_metadata', return_value=before))
            stack.enter_context(patch.object(staging, 'directory', return_value=None))
            stack.enter_context(patch.object(Path, 'iterdir', autospec=True, side_effect=children))
            read = stack.enter_context(patch.object(staging, 'read_public', return_value=raw))
            write = stack.enter_context(patch.object(staging, 'write_new_members', side_effect=lambda _: events.append('write')))
            seal = stack.enter_context(patch.object(staging, 'seal_new_tree', side_effect=lambda *_: events.append('seal')))
            stack.enter_context(patch.object(staging, 'PACKAGE_SHA256', staging.sha(raw)))
            yield events, old, read, write, seal

    def test_seal_proves_entire_package_before_any_extraction_or_ownership_hook(self):
        with self.sealed_action(self.raw()) as (events, old, read, write, seal):
            result = staging.seal()
            self.assertEqual(events, ['guard', 'write', 'seal'])
            self.assertEqual(write.call_args, call(self.members))
            self.assertEqual(seal.call_args, call(self.members, old.return_value))
            self.assertEqual(read.call_args.args[0], staging.PACKAGE)
            self.assertEqual(result['private_payload_bytes_read'], 0)
            self.assertFalse(result['child_started']); self.assertFalse(result['app_changed'])
        bad = deepcopy(self.package); bad['contents_base64'][-1] = 'broken!'
        with self.sealed_action(self.raw(bad)) as (_, _, _, write, seal):
            with self.assertRaises(staging.Refused): staging.seal()
            write.assert_not_called(); seal.assert_not_called()

    def test_input_change_before_extraction_refuses_without_write(self):
        with self.sealed_action(self.raw()) as (_, old, _, write, seal):
            old.side_effect = [('before',), ('changed',)]
            with self.assertRaises(staging.Refused): staging.seal()
            write.assert_not_called(); seal.assert_not_called()

    def test_prepare_refuses_collision_and_creates_only_two_owned_paths(self):
        with patch.object(staging, 'guard'), patch.object(staging, 'old_input_metadata', return_value=('same',)),\
             patch.object(Path, 'lstat', return_value=object()), patch.object(Path, 'mkdir') as mkdir:
            with self.assertRaisesRegex(staging.Refused, 'existing_candidate_refused'): staging.prepare()
            mkdir.assert_not_called()
        with patch.object(staging, 'guard'), patch.object(staging, 'old_input_metadata', return_value=('same',)),\
             patch.object(Path, 'lstat', side_effect=FileNotFoundError),\
             patch.object(Path, 'mkdir', autospec=True) as mkdir,\
             patch.object(staging, 'directory') as directory,\
             patch.object(staging.os, 'umask', side_effect=[0o022, 0o077]) as mask:
            self.assertEqual(staging.prepare()['new_directories'], 2)
            self.assertEqual(mkdir.call_args_list, [call(staging.NEW, mode=0o700), call(staging.INCOMING, mode=0o700)])
            self.assertEqual(directory.call_args_list, [call(staging.NEW, 0, 0o700), call(staging.INCOMING, 0, 0o700)])
            self.assertEqual(mask.call_args_list, [call(0o077), call(0o022)])

    def test_public_file_symlink_hardlink_and_stability_guards(self):
        path = Path('/synthetic/public.py'); body = b'public'
        def info(**changes):
            values = dict(st_dev=1, st_ino=2, st_uid=0, st_gid=0, st_mode=stat.S_IFREG|0o600,
                          st_nlink=1, st_size=len(body), st_mtime_ns=3, st_ctime_ns=4)
            values.update(changes); return SimpleNamespace(**values)
        class Stream(io.BytesIO):
            def fileno(self): return 99
        for metadata in (info(st_nlink=2), info(st_mode=stat.S_IFLNK|0o600),
                         info(st_uid=10001), info(st_mode=stat.S_IFREG|0o666)):
            with patch.object(Path, 'resolve', return_value=path), patch.object(staging.os, 'open', return_value=99),\
                 patch.object(staging.os, 'fdopen', return_value=Stream(body)),\
                 patch.object(staging.os, 'fstat', return_value=metadata):
                with self.assertRaises(staging.Refused): staging.read_public(path, 64)
        with patch.object(Path, 'resolve', return_value=Path('/outside')), \
             patch.object(staging.os, 'open') as opened:
            with self.assertRaises(staging.Refused): staging.read_public(path, 64)
            opened.assert_not_called()
        with patch.object(Path, 'resolve', return_value=path), patch.object(staging.os, 'open', return_value=99) as opened,\
             patch.object(staging.os, 'fdopen', return_value=Stream(body)),\
             patch.object(staging.os, 'fstat', side_effect=[info(), info(st_mtime_ns=5)]),\
             patch.object(Path, 'lstat', return_value=info()):
            with self.assertRaises(staging.Refused): staging.read_public(path, 64)
            self.assertTrue(opened.call_args.args[1] & staging.os.O_NOFOLLOW)

    @contextmanager
    def ownership_tree(self, *, extra=False, changed=False):
        """An in-memory inode model: every syscall and path walk is mocked."""
        member = staging.NEW/'code/synthetic.py'
        bodies = {member: b'public member', staging.PACKAGE: b'public package'}
        directories = {staging.NEW, staging.INCOMING, member.parent}
        nodes = {}
        for index, path in enumerate(sorted(set(bodies) | directories)):
            nodes[path] = dict(st_dev=1, st_ino=index+1, st_uid=0, st_gid=0,
                st_mode=(stat.S_IFDIR|0o700) if path in directories else (stat.S_IFREG|0o600),
                st_nlink=1, st_size=0 if path in directories else len(bodies[path]),
                st_mtime_ns=1, st_ctime_ns=2)
        walks = [*bodies, staging.INCOMING, member.parent]
        if extra:
            unknown = staging.NEW/'unexpected'
            nodes[unknown] = dict(nodes[member], st_ino=100)
            walks.append(unknown)
        descriptors = {}; mutations = []; closed = []
        def opened(path, flags):
            descriptor = 100+len(descriptors); descriptors[descriptor] = path; return descriptor
        def info(path): return SimpleNamespace(**nodes[path])
        def change(path, key, value):
            mutations.append((path, key, value)); nodes[path][key] = value
        def owner(path, uid, gid):
            change(path, 'st_uid', uid); change(path, 'st_gid', gid)
        def mode(path, value): change(path, 'st_mode', stat.S_IFMT(nodes[path]['st_mode'])|value)
        with ExitStack() as stack:
            stack.enter_context(patch.object(staging, 'PACKAGE_SHA256', staging.sha(bodies[staging.PACKAGE])))
            stack.enter_context(patch.object(Path, 'resolve', autospec=True, side_effect=lambda path, **_: path))
            stack.enter_context(patch.object(Path, 'lstat', autospec=True, side_effect=info))
            stack.enter_context(patch.object(Path, 'rglob', return_value=iter(walks)))
            stack.enter_context(patch.object(staging.os, 'open', side_effect=opened))
            stack.enter_context(patch.object(staging.os, 'fdopen', side_effect=lambda fd, *_, **__: io.BytesIO(bodies[descriptors[fd]])))
            stack.enter_context(patch.object(staging.os, 'fstat', side_effect=lambda fd: info(descriptors[fd])))
            stack.enter_context(patch.object(staging.os, 'fchown', side_effect=lambda fd, uid, gid: owner(descriptors[fd], uid, gid)))
            stack.enter_context(patch.object(staging.os, 'fchmod', side_effect=lambda fd, value: mode(descriptors[fd], value)))
            stack.enter_context(patch.object(staging.os, 'chown', side_effect=lambda path, uid, gid, **_: owner(path, uid, gid)))
            stack.enter_context(patch.object(staging.os, 'chmod', side_effect=lambda path, value, **_: mode(path, value)))
            stack.enter_context(patch.object(staging.os, 'close', side_effect=closed.append))
            stack.enter_context(patch.object(staging, 'old_input_metadata', return_value=('changed' if changed else 'unchanged',)))
            yield [(member.relative_to(staging.NEW).as_posix(), bodies[member])], nodes, mutations, descriptors, closed

    def test_seal_ownership_touches_only_verified_new_tree_and_closes_all_descriptors(self):
        with self.ownership_tree() as (members, nodes, mutations, descriptors, closed):
            staging.seal_new_tree(members, ('unchanged',))
            self.assertTrue(mutations)
            self.assertTrue(all(path.is_relative_to(staging.NEW) for path, _, _ in mutations))
            self.assertEqual(set(closed), set(descriptors))
            self.assertEqual(mutations[-1], (staging.NEW, 'st_mode', stat.S_IFDIR|0o700))
            for path, data in nodes.items():
                self.assertEqual((data['st_uid'], data['st_gid']), (10001, 10001))
                self.assertEqual(stat.S_IMODE(data['st_mode']),
                    0o700 if path == staging.NEW else 0o555 if stat.S_ISDIR(data['st_mode']) else 0o444)

    def test_unexpected_new_inode_or_changed_old_input_prevents_all_ownership_changes(self):
        for case in ({'extra': True}, {'changed': True}):
            with self.subTest(case=case), self.ownership_tree(**case) as (members, _, mutations, descriptors, closed):
                with self.assertRaises(staging.Refused): staging.seal_new_tree(members, ('unchanged',))
                self.assertEqual(mutations, [])
                self.assertEqual(set(closed), set(descriptors))


if __name__ == '__main__': unittest.main()
