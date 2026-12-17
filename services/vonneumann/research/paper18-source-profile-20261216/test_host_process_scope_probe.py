"""Synthetic parsers/fd-link mocks only; no probe(), /proc or HTTP requests."""
import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PATH = Path(__file__).with_name('host_process_scope_probe.py')
SPEC = importlib.util.spec_from_file_location('_dashboard_process_scope_guards', PATH)
scope = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scope)


def status(extra=b''):
    return b'Name:\tprivate-marker\nPid:\t1\nTgid:\t1\nUid:\t10001\t10001\t10001\t10001\nGid:\t10001\t10001\t10001\t10001\n'+extra


def health():
    return {'alive': True, 'version': 'paper-service-v6', 'runtime': {
        'format': 'dashboard-runtime-public-source-v1', 'files': 142, 'bytes': 2113754,
        'sha256': scope.SOURCE, 'uid': 10001, 'python': '3.12.14', 'instance_id': scope.INSTANCE}}


def tcp(local='00000000:1F90', state='0A', inode='987'):
    return f'0: {local} 00000000:0000 {state} 00000000:00000000 00:00000000 00000000 10001 0 {inode}\n'


class Entries:
    def __init__(self, count): self.count = count
    def __enter__(self): return iter(SimpleNamespace(name=str(index)) for index in range(self.count))
    def __exit__(self, *_): pass


class ProcessScopeGuards(unittest.TestCase):
    def test_selected_pid1_fields_drop_name_and_unknown_status(self):
        selected = scope.pid1_status(status(b'Unknown:\tprivate-marker\n'))
        self.assertEqual(selected, {'uid': [10001]*4, 'gid': [10001]*4})
        self.assertNotIn('private-marker', json.dumps(selected))

    def test_pid_uid_shape_duplicates_and_out_of_range_refuse(self):
        for raw in (status(b'Uid:\t0 0 0 0\n'), status().replace(b'Pid:\t1', b'Pid:\t2'),
                    status().replace(b'10001', b'4294967296'), status().replace(b'Uid:\t10001\t', b'Uid:\t')):
            with self.subTest(raw=raw), self.assertRaises(ValueError): scope.pid1_status(raw)

    def test_v2_membership_is_compared_in_memory_with_no_raw_output(self):
        self.assertEqual(scope.cgroup_v2(b'0::/synthetic-group\n'), '/synthetic-group')
        for raw in (b'1:cpu:/x\n', b'0::/x\n0::/y\n', b'0::../x\n', b'0::/../x\n', b'0::/x\x00\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): scope.cgroup_v2(raw)

    def test_tcp_selects_only_ipv4_port8080_listen_inodes(self):
        raw = ('header\n'+tcp()+tcp(state='01', inode='111')+tcp(local='0100007F:1234', inode='222')).encode()
        self.assertEqual(scope.listening_inodes(raw), {987})
        multiple = ('header\n'+tcp()+tcp(local='0100007F:1F90', inode='123')).encode()
        self.assertEqual(scope.listening_inodes(multiple), {987, 123})
        self.assertFalse(len(scope.listening_inodes(multiple)) == 1)

    def test_tcp_selected_row_cannot_hide_missing_state_or_zero_inode(self):
        for raw in (b'header\n0: 00000000:1F90\n', ('header\n'+tcp(inode='0')).encode(),
                    ('header\n'+tcp(local='MALFORMED:1F90')).encode()):
            with self.subTest(raw=raw), self.assertRaises(ValueError): scope.listening_inodes(raw)

    def test_nonloopback_8080_binding_cannot_be_correlated_to_loopback_health(self):
        raw = ('header\n'+tcp(local='0100000A:1F90')).encode()
        with self.assertRaises(ValueError): scope.listening_inodes(raw)

    def test_fd_links_only_fixed_pid1_and_numeric_socket_targets(self):
        observed = []
        def link(path):
            observed.append(path)
            return 'socket:[987]' if path.endswith('/0') else '/ssl/private-marker'
        with patch.object(scope.os, 'scandir', return_value=Entries(2)) as scan, patch.object(scope.os, 'readlink', link):
            self.assertEqual(scope.pid1_socket_inodes(), ({987}, 2, 0))
        scan.assert_called_once_with('/proc/1/fd')
        self.assertEqual(observed, ['/proc/1/fd/0', '/proc/1/fd/1'])

    def test_fd_enumeration_limit_and_closed_links_are_explicit(self):
        with patch.object(scope.os, 'scandir', return_value=Entries(129)), patch.object(scope.os, 'readlink', return_value='socket:[987]'):
            with self.assertRaises(ValueError): scope.pid1_socket_inodes()
        with patch.object(scope.os, 'scandir', return_value=Entries(1)), patch.object(scope.os, 'readlink', side_effect=FileNotFoundError):
            self.assertEqual(scope.pid1_socket_inodes(), (set(), 1, 1))

    def test_exact_public_health_identity_and_typed_uid(self):
        self.assertTrue(scope.health_matches(json.dumps(health()).encode()))
        for key, value in (('instance_id', 'different-public-instance'), ('sha256', '0'*64),
                           ('uid', True), ('files', 142.0), ('bytes', 1), ('python', '3.12.13')):
            document = deepcopy(health()); document['runtime'][key] = value
            with self.subTest(key=key): self.assertFalse(scope.health_matches(json.dumps(document).encode()))

    def test_health_duplicate_keys_extra_fields_and_size_are_refused(self):
        document = health(); document['private'] = 'private-marker'
        for raw in (json.dumps(document).encode(), b'{"alive":true,"alive":true}', b'x'*4097):
            with self.subTest(raw_size=len(raw)), self.assertRaises(ValueError): scope.health_matches(raw)

    def test_health_transport_is_one_fixed_loopback_get_with_hard_5second_timer(self):
        tree = ast.parse(PATH.read_text())
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'loopback_health')
        text = ast.unparse(function)
        self.assertIn("HTTPConnection('127.0.0.1', 8080, timeout=5)", text)
        self.assertIn("connection.request('GET', '/health', headers={'Connection': 'close'})", text)
        self.assertIn('response.read(4097)', text)
        self.assertIn('signal.setitimer(signal.ITIMER_REAL, 5)', text)
        self.assertIn('connection.close()', text)
        self.assertNotIn('Authorization', text)
        self.assertNotIn('urllib', text)

    def test_probe_has_no_proc_env_cmdline_pid_scan_or_app_import(self):
        tree = ast.parse(PATH.read_text()); text = ast.unparse(tree)
        imports = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
        self.assertTrue(all(not ast.unparse(node).startswith(('import vonneumann', 'from vonneumann')) for node in imports))
        for forbidden in ('/proc/1/environ', '/proc/self/environ', '/proc/1/cmdline', "scandir('/proc')", 'subprocess', 'configured_app'):
            self.assertNotIn(forbidden, text)
        self.assertIn("'correlated_at_sample': False", text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
