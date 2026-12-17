"""Synthetic/fake-boundary diagnostic tests: no actual proc, HTTP or host probe."""
from contextlib import ExitStack
import hashlib
import importlib.util
import json
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

PATH = Path(__file__).with_name('host_process_scope_diagnostic.py')
SPEC = importlib.util.spec_from_file_location('_dashboard_scope_diagnostic_guards', PATH)
diagnostic = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(diagnostic)
STATUS = b'Name:\tprivate-marker\nPid:\t1\nTgid:\t1\nUid:\t10001\t10001\t10001\t10001\nGid:\t10001\t10001\t10001\t10001\n'
TCP = b'header\n0: 00000000:1F90 00000000:0000 0A 0:0 0:0 0 10001 0 987\n'


def synthetic_probe(read_failure=None, fd_failure=None, table=TCP, drop_failure=None):
    files = {'/proc/1/status': STATUS, '/proc/1/comm': b'python\n',
             '/proc/1/cgroup': b'0::/private-marker\n', '/proc/self/cgroup': b'0::/private-marker\n',
             '/proc/net/tcp': table}
    def read(path, maximum):
        if path == read_failure:
            raise PermissionError('private-marker')
        if path == '/proc/net/tcp' and table is None: raise diagnostic.BoundExceeded()
        return files[path]
    health = Mock(return_value=True)
    with ExitStack() as stack:
        stack.enter_context(patch.object(diagnostic.sys, 'platform', 'linux'))
        stack.enter_context(patch.object(diagnostic.sys, 'flags', SimpleNamespace(isolated=1)))
        stack.enter_context(patch.object(diagnostic.sys, 'dont_write_bytecode', True))
        stack.enter_context(patch.object(diagnostic.sys, 'version_info', (3, 12, 14)))
        stack.enter_context(patch.object(diagnostic.Path, 'cwd', return_value=Path('/app')))
        stack.enter_context(patch.dict(diagnostic.os.environ, diagnostic.TARGET, clear=True))
        stack.enter_context(patch.object(diagnostic.os, 'getuid', return_value=0))
        stack.enter_context(patch.object(diagnostic, 'read_bounded', side_effect=read))
        stack.enter_context(patch.object(diagnostic, 'drop_probe_identity', return_value={'uid': 10001, 'gid': 10001}, side_effect=drop_failure))
        fd = stack.enter_context(patch.object(diagnostic, 'pid1_socket_inodes', return_value=({987}, 10, 0), side_effect=fd_failure))
        stack.enter_context(patch.object(diagnostic, 'loopback_health', health))
        output = diagnostic.probe()
    return output, fd, health


class ScopeDiagnosticGuards(unittest.TestCase):
    def test_executed_original_remains_byte_exact(self):
        original = PATH.with_name('host_process_scope_probe.py')
        self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),
                         'aee1393f45dda18294f0bb1811355ce892704f17a954e01db45775bf30f4677e')

    def assert_partial(self, output):
        self.assertFalse(output['ok']); self.assertFalse(output['correlated_at_sample'])
        self.assertEqual(output['pid1'], {'uid': [10001]*4, 'gid': [10001]*4, 'comm_python': True})
        self.assertTrue(output['same_visible_v2_cgroup'])
        self.assertFalse(output['health_attempted'])
        self.assertNotIn('private-marker', json.dumps(output))
        self.assertTrue(all(value is False for value in output['claims'].values()))

    def test_tcp_read_permission_failure_keeps_previous_validated_metadata(self):
        output, fd, health = synthetic_probe(read_failure='/proc/net/tcp')
        self.assert_partial(output)
        self.assertEqual((output['failure'], output['failure_category']), ('tcp_table_read', 'permission_denied'))
        fd.assert_not_called(); health.assert_not_called()

    def test_tcp_read_bound_failure_does_not_raise_cap_or_call_fd_or_health(self):
        output, fd, health = synthetic_probe(table=None)
        self.assert_partial(output)
        self.assertEqual((output['failure'], output['failure_category']), ('tcp_table_read', 'bound_exceeded'))
        fd.assert_not_called(); health.assert_not_called()

    def test_tcp_parser_failure_is_distinct_from_read_failure(self):
        output, fd, health = synthetic_probe(table=b'header\n0: 00000000:1F90\n')
        self.assert_partial(output)
        self.assertEqual((output['failure'], output['failure_category']), ('tcp_table_parse', 'invalid'))
        self.assertGreater(output['tcp_table_bytes'], 0)
        fd.assert_not_called(); health.assert_not_called()

    def test_fd_directory_denial_keeps_listener_and_validated_metadata(self):
        failure = diagnostic.Unavailable('pid1_fd_directory', PermissionError('private-marker'))
        output, _, health = synthetic_probe(fd_failure=failure)
        self.assert_partial(output)
        self.assertEqual((output['failure'], output['failure_category']), ('pid1_fd_directory', 'permission_denied'))
        self.assertEqual(output['ipv4_8080_listener_count'], 1); health.assert_not_called()

    def test_fd_link_denial_is_distinct_and_keeps_metadata(self):
        failure = diagnostic.Unavailable('pid1_fd_readlink', PermissionError('private-marker'))
        output, _, health = synthetic_probe(fd_failure=failure)
        self.assert_partial(output)
        self.assertEqual((output['failure'], output['failure_category']), ('pid1_fd_readlink', 'permission_denied'))
        self.assertEqual(output['failure_exception_type'], 'PermissionError')
        health.assert_not_called()

    def test_identity_drop_failure_keeps_metadata_and_never_retries_as_root(self):
        output, fd, health = synthetic_probe(drop_failure=PermissionError('private-marker'))
        self.assert_partial(output)
        self.assertEqual(output['failure'], 'own_process_identity_drop')
        self.assertEqual(output['failure_exception_type'], 'PermissionError')
        self.assertNotIn('probe_identity_after_drop', output)
        fd.assert_not_called(); health.assert_not_called()

    def test_identity_drop_changes_only_mocked_own_process_ids_once(self):
        calls = []
        with ExitStack() as stack:
            for name, value in (('geteuid', 0), ('getgid', 10001),
                                ('getresuid', (10001,)*3), ('getresgid', (10001,)*3), ('getgroups', [])):
                stack.enter_context(patch.object(diagnostic.os, name, return_value=value, create=True))
            stack.enter_context(patch.object(diagnostic.os, 'getuid', side_effect=[0, 10001]))
            for name in ('setgroups', 'setresgid', 'setresuid'):
                stack.enter_context(patch.object(diagnostic.os, name,
                    side_effect=lambda *args, method=name: calls.append((method, args)), create=True))
            self.assertEqual(diagnostic.drop_probe_identity(), {'uid': 10001, 'gid': 10001})
        self.assertEqual(calls, [('setgroups', ([],)), ('setresgid', (10001,)*3), ('setresuid', (10001,)*3)])

    def test_actual_fd_helper_classifies_only_mocked_directory_and_link_errors(self):
        with patch.object(diagnostic.os, 'scandir', side_effect=PermissionError('private-marker')):
            with self.assertRaises(diagnostic.Unavailable) as caught: diagnostic.pid1_socket_inodes()
        self.assertEqual((caught.exception.stage, caught.exception.category), ('pid1_fd_directory', 'permission_denied'))
        entries = Mock(); entries.__enter__ = Mock(return_value=iter([SimpleNamespace(name='0')]))
        entries.__exit__ = Mock(return_value=False)
        with patch.object(diagnostic.os, 'scandir', return_value=entries), patch.object(diagnostic.os, 'readlink', side_effect=PermissionError('private-marker')):
            with self.assertRaises(diagnostic.Unavailable) as caught: diagnostic.pid1_socket_inodes()
        self.assertEqual((caught.exception.stage, caught.exception.category), ('pid1_fd_readlink', 'permission_denied'))

    def test_numeric_scope_success_uses_only_fully_mocked_boundaries(self):
        output, fd, health = synthetic_probe()
        self.assertTrue(output['ok']); self.assertTrue(output['correlated_at_sample'])
        self.assertTrue(output['health_attempted']); fd.assert_called_once(); health.assert_called_once()
        self.assertLessEqual(len(json.dumps(output).encode()), 4096)
        self.assertNotIn('private-marker', json.dumps(output))
        self.assertTrue(all(value is False for value in output['claims'].values()))

    def test_error_categories_never_expose_exception_strings(self):
        for error, expected in ((PermissionError('private-marker'), 'permission_denied'),
                                (FileNotFoundError('private-marker'), 'missing'),
                                (TimeoutError('private-marker'), 'timeout'),
                                (ValueError('private-marker'), 'invalid')):
            with self.subTest(expected=expected): self.assertEqual(diagnostic.category(error), expected)

    def test_oversize_reader_has_a_distinct_fixed_category_with_fake_stream(self):
        stream = Mock(); stream.__enter__ = Mock(return_value=stream); stream.__exit__ = Mock(return_value=False)
        stream.fileno.return_value = 123; stream.read.return_value = b'x'*9
        with patch.object(diagnostic.os, 'open', return_value=123), patch.object(diagnostic.os, 'fdopen', return_value=stream), patch.object(diagnostic.os, 'fstat', return_value=SimpleNamespace(st_mode=stat.S_IFREG)):
            with self.assertRaises(diagnostic.BoundExceeded): diagnostic.read_bounded('synthetic', 8)


if __name__ == '__main__':
    unittest.main(verbosity=2)
