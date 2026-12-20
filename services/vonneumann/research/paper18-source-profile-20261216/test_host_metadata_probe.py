"""Pure synthetic parsing/privacy tests; never call probe() or inspect /app."""
import ast
from collections.abc import Mapping
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).with_name('host_metadata_probe.py')
SPEC = importlib.util.spec_from_file_location('_dashboard_host_metadata_guards', PATH)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class SelectedEnvironment(Mapping):
    def __init__(self, **values): self._values = values
    def __iter__(self): return iter(self._values)
    def __len__(self): return len(self._values)
    def __getitem__(self, name):
        if name in probe.CREDENTIAL_NAMES: raise AssertionError('credential value read')
        return self._values[name]
    def __contains__(self, name):
        if name in probe.CREDENTIAL_NAMES: raise AssertionError('credential membership fetched value')
        return name in self._values


class HostMetadataGuards(unittest.TestCase):
    def test_import_has_no_host_observation_or_nonstandard_dependency(self):
        tree = ast.parse(PATH.read_text())
        imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
        self.assertEqual({ast.unparse(node) for node in imports},
            {'import hashlib', 'import json', 'import os', 'from pathlib import Path',
             'import re', 'import stat', 'import sys'})
        self.assertNotIn('vonneumann.server.runtime_identity', probe.sys.modules)

    def test_integer_lexemes_and_uint64_bounds(self):
        self.assertEqual(probe.integer('0'), 0)
        self.assertEqual(probe.integer(str(2**64-1)), 2**64-1)
        for token in ('01', '-1', '1.0', ' 1', '1 ', 'max', str(2**64), True):
            with self.subTest(token=token), self.assertRaises(ValueError): probe.integer(token)

    def test_cpu_unlimited_and_actual_finite_values_are_preserved(self):
        self.assertEqual(probe.cpu_max(b'max 100000\n'),
            {'quota': {'state': 'unlimited', 'value': None}, 'period_us': 100000})
        self.assertEqual(probe.cpu_max(b'200000 100000\n')['quota']['value'], 200000)
        for raw in (b'0 100000', b'50000 0', b'50000', b'50000 100000 extra', b'-1 100000'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): probe.cpu_max(raw)

    def test_memory_max_is_not_coerced_to_local_limit(self):
        self.assertEqual(probe.scalar(b'max\n', unlimited=True), {'state': 'unlimited', 'value': None})
        self.assertEqual(probe.scalar(b'123456789\n')['value'], 123456789)
        self.assertEqual(probe.scalar(b'0\n')['value'], 0)
        with self.assertRaises(ValueError): probe.scalar(b'max\n')

    def test_counters_allowlist_drops_unknown_fields_and_rejects_duplicates(self):
        self.assertEqual(probe.counters(b'usage_usec 20\nnew_counter 999\n', probe.CPU_STATS), {'usage_usec': 20})
        for raw in (b'oom 1\noom 2', b'unknown 1\nunknown 2', b'oom arbitrary', b'oom 1 extra'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): probe.counters(raw, probe.MEMORY_EVENTS)

    def test_environment_never_reads_or_publishes_credential_values(self):
        environment = SelectedEnvironment(VN_SERVICE_MODE='paper-v6', PYTHON_DOTENV_DISABLED='1',
            VN_DOTENV_DISABLED='0', VN_PAPER_DB_PASSWORD='fake-secret-marker')
        selected = probe.environment_metadata(environment)
        self.assertTrue(selected['credential_name_present']['VN_PAPER_DB_PASSWORD'])
        self.assertFalse(selected['credential_name_present']['JUPITER_API_KEY'])
        self.assertNotIn('fake-secret-marker', json.dumps(selected))
        self.assertIs(selected['credential_values_read'], False)
        self.assertTrue(all(type(value) is bool for value in selected['credential_name_present'].values()))
        self.assertEqual(selected['dotenv_disabled'], {'PYTHON_DOTENV_DISABLED': True, 'VN_DOTENV_DISABLED': False})

    def test_mode_is_only_a_fixed_enum_or_unknown_and_presence_does_not_mean_nonempty(self):
        environment = SelectedEnvironment(VN_SERVICE_MODE='fake-secret-mode', JUPITER_API_KEY='')
        selected = probe.environment_metadata(environment)
        self.assertEqual(selected['service_mode'], 'unknown')
        self.assertNotIn('fake-secret-mode', json.dumps(selected))
        self.assertTrue(selected['credential_name_present']['JUPITER_API_KEY'])
        self.assertTrue(selected['presence_does_not_prove_nonempty'])
        self.assertEqual(probe.environment_metadata({})['service_mode'], 'unset')

    def test_missing_invalid_and_unreadable_cgroups_are_distinct_safe_states(self):
        def synthetic(path, maximum):
            self.assertEqual(maximum, 8192)
            self.assertEqual(path.parent, Path('/sys/fs/cgroup'))
            if path.name == 'cpu.max': return b'max 100000\n'
            if path.name == 'cpu.stat': return b'usage_usec 20\n'
            if path.name == 'memory.max': raise FileNotFoundError('fake-path')
            if path.name == 'memory.swap.max': return b'max\n'
            if path.name == 'memory.current': raise PermissionError('fake-secret-error')
            if path.name == 'memory.peak': return b'malformed-value'
            return b'oom 0\n'
        with patch.object(probe, 'read_bounded', synthetic): selected = probe.cgroup_metadata()
        self.assertEqual(selected['memory.max']['reason'], 'missing')
        self.assertEqual(selected['memory.current']['reason'], 'unreadable')
        self.assertEqual(selected['memory.peak']['reason'], 'invalid')
        self.assertFalse(selected['app_quota_proven'])
        self.assertNotIn('fake-secret-error', json.dumps(selected))

    def test_bounded_reader_refuses_oversize_and_symlink_without_file_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'synthetic'; path.write_bytes(b'1234')
            self.assertEqual(probe.read_bounded(path, 4), b'1234')
            with self.assertRaises(ValueError): probe.read_bounded(path, 3)
            alias = Path(directory)/'alias'; alias.symlink_to(path)
            with self.assertRaises(OSError): probe.read_bounded(alias, 4)

    def test_source_and_target_checks_precede_selected_environment_metadata(self):
        function = next(node for node in ast.parse(PATH.read_text()).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'probe')
        text = ast.unparse(function)
        self.assertLess(text.index("stage = 'target_identity'"), text.index('source_identity(APP)'))
        self.assertLess(text.index('== MODULE'), text.index('from vonneumann.server.runtime_identity'))
        self.assertLess(text.index('== BINARY'), text.index('environment_metadata(os.environ)'))
        self.assertNotIn('paper_app', text)
        self.assertNotIn('configured_app', text)
        self.assertNotIn('runtime_identity()', text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
