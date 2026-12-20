"""Pure source-gate regression; no native setup, storage query or model import."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
HISTORY={
    'research/portable-sql-source-contract.json':'7dff960f6c0c88b5aa7b1cb9f80438d3662fab188eeda9ab485d6b046c08944c',
    'research/owned-checkpoint-cache-source-lineage.json':'af0a494726b242fb110b591366e933ad6cfe2dfee68dc8c70934f353498f3869',
    'research/portable-retention-cache-lineage-acceptance.json':'b6b945a0db472c3a11b7a5becb23f50b24802cf124afe4952fe21554ec9fce1f'}
LINEAGE='research/cooperative-numeric-wire-source-lineage-20261219.json'
LINEAGE_SHA='e8a37d727a0563b7defb63cd8bfcdd900937d46853413400473860801de1aba0'
NUMERIC='vonneumann/research/numeric_wire.py'
HELPER='vonneumann/core/cooperative_work.py'
ACQUISITION='vonneumann/market/provider_acquisition_v3.py'
BEFORE='2c26477e4c4fa1910319605981a64b82e7d0b67c1cbe69a92c492374aed05015'
AFTER='47a8a6f9f16851533a8c84a3ce5f8b0a199ca874d48fa05a0735675f55886d09'
HELPER_SHA='0af65ccc2de958b655c03a4b556bbd84674484e98cb3cfb85f2ed12ccb5736fe'
ACQUISITION_SHA='4a98da94cba5fa27a90c183383761de156306c5bf9c5b30c0157396d241499c0'


def read(name):return json.loads((ROOT/name).read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()


class _BeforeNative(Exception):pass


def source_gate():
    # The public native test module imports only stdlib. Do not bind its
    # TestCase at module scope: that would duplicate native suite discovery.
    path=ROOT/'tests/postgres/test_portable_retention_storage.py'
    spec=importlib.util.spec_from_file_location('_retention_source_gate_only',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


class CooperativeNumericWireLineageTests(unittest.TestCase):
    def test_history_is_unchanged_and_only_numeric_gets_two_new_dependencies(self):
        lineage=read(LINEAGE)
        self.assertEqual(sha((ROOT/LINEAGE).read_bytes()),LINEAGE_SHA)
        self.assertEqual(set(lineage),{'format','date','changed_source_paths','historical_artifacts',
            'source_before','source_after','new_dependencies','frozen_oracle','verification_scope','authority'})
        self.assertEqual(lineage['historical_artifacts'],HISTORY)
        for path,digest in HISTORY.items():self.assertEqual(sha((ROOT/path).read_bytes()),digest)
        historical=read('research/portable-sql-source-contract.json')['portable_model_sources_sha256']
        self.assertEqual(len(historical),10)
        self.assertEqual(lineage['changed_source_paths'],[NUMERIC])
        self.assertEqual(lineage['source_before'],{NUMERIC:historical[NUMERIC]})
        self.assertEqual(lineage['source_before'],{NUMERIC:BEFORE})
        self.assertEqual(lineage['source_after'],{NUMERIC:AFTER})
        self.assertEqual(lineage['new_dependencies'],{HELPER:HELPER_SHA,ACQUISITION:ACQUISITION_SHA})
        self.assertFalse({HELPER,ACQUISITION}&set(historical))
        self.assertTrue(all(value is False for value in lineage['authority'].values()))
        self.assertIn('no new native storage trace',lineage['verification_scope'])

    def test_frozen_released_oracle_stays_old_and_current_helper_is_real(self):
        oracle=read(LINEAGE)['frozen_oracle']
        self.assertEqual(oracle['source_path'],NUMERIC)
        self.assertEqual(oracle['source_sha256'],BEFORE)
        self.assertEqual(oracle['released_commit'],'82b34f4db9ab032d3e2243aaf8b378b05683fc17')
        wire_test=(ROOT/oracle['test_path']).read_bytes()
        self.assertEqual(sha(wire_test),oracle['test_sha256'])
        assignments={target.id:node.value for node in ast.parse(wire_test).body if isinstance(node,ast.Assign)
            for target in node.targets if isinstance(target,ast.Name)}
        self.assertEqual(sha(ast.literal_eval(assignments[oracle['source_literal']]).encode()),BEFORE)
        self.assertEqual(ast.literal_eval(assignments['_LEGACY_NUMERIC_SHA256']),BEFORE)
        self.assertEqual(sha((ROOT/NUMERIC).read_bytes()),AFTER)
        self.assertEqual(sha((ROOT/HELPER).read_bytes()),HELPER_SHA)
        self.assertEqual(sha((ROOT/ACQUISITION).read_bytes()),ACQUISITION_SHA)
        tree=ast.parse((ROOT/NUMERIC).read_bytes())
        self.assertTrue(any(isinstance(node,ast.ImportFrom) and node.level==2
            and node.module=='core.cooperative_work' for node in tree.body))
        self.assertTrue(any(isinstance(node,ast.ImportFrom) and node.level==2 and node.module=='market'
            and any(alias.name=='provider_acquisition_v3' for alias in node.names) for node in tree.body))

    def test_actual_retention_source_gate_reaches_baseline_without_native_setup(self):
        module=source_gate()
        case=module.PortableRetentionStorageTests(methodName='test_retains_exact_originals_and_pins_while_measuring_actual_storage')
        with patch.object(case,'measure_storage',side_effect=_BeforeNative) as measure,\
             patch.object(module.PortableRetentionStorageTests,'setUpClass',side_effect=AssertionError('native setup forbidden')) as setup:
            with self.assertRaises(_BeforeNative):case.test_retains_exact_originals_and_pins_while_measuring_actual_storage()
            measure.assert_called_once_with();setup.assert_not_called()

    def test_each_of_all_twelve_source_pins_refuses_drift_before_baseline(self):
        historical=read('research/portable-sql-source-contract.json')['portable_model_sources_sha256']
        cache=read('research/owned-checkpoint-cache-source-lineage.json')
        current=dict(historical)
        for name in ('vonneumann/research/portable_partitioned_checkpoint.py','vonneumann/research/provider_portable_checkpoint.py'):
            self.assertEqual(historical[name],cache['source_before'][name]);current[name]=cache['source_after'][name]
        current[NUMERIC]=AFTER;current.update({HELPER:HELPER_SHA,ACQUISITION:ACQUISITION_SHA})
        self.assertEqual(set(current),set(historical)|{HELPER,ACQUISITION});self.assertEqual(len(current),12)
        original=Path.read_bytes;module=source_gate()
        for name,digest in current.items():
            self.assertEqual(sha(original(ROOT/name)),digest)
            target=ROOT/name
            def changed(path):return original(path)+(b'\n# source drift' if path==target else b'')
            case=module.PortableRetentionStorageTests(methodName='test_retains_exact_originals_and_pins_while_measuring_actual_storage')
            with self.subTest(path=name),patch.object(Path,'read_bytes',changed),\
                 patch.object(case,'measure_storage',side_effect=_BeforeNative) as measure:
                with self.assertRaises(AssertionError):case.test_retains_exact_originals_and_pins_while_measuring_actual_storage()
                measure.assert_not_called()

    def test_new_lineage_pin_is_not_a_wildcard_and_emitted_provenance_keeps_helper(self):
        original=Path.read_bytes;module=source_gate();target=ROOT/LINEAGE
        case=module.PortableRetentionStorageTests(methodName='test_retains_exact_originals_and_pins_while_measuring_actual_storage')
        def changed(path):return original(path)+(b' ' if path==target else b'')
        with patch.object(Path,'read_bytes',changed),patch.object(case,'measure_storage',side_effect=_BeforeNative) as measure:
            with self.assertRaises(AssertionError):case.test_retains_exact_originals_and_pins_while_measuring_actual_storage()
            measure.assert_not_called()
        source=(ROOT/'tests/postgres/test_portable_retention_storage.py').read_text()
        self.assertIn("'research/cooperative-numeric-wire-source-lineage-20261219.json'",source)
        self.assertIn('list(model_sources)',source)
        self.assertIn('All 12 current source pins remain required.',source)


if __name__=='__main__':unittest.main()
