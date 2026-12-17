"""Pure public-receipt fault tests; no receipt files, Docker or HTTP calls."""
from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('public_fresh_operator_gate', HERE/'fresh_probe_operator.py')
operator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(operator)


def valid_receipt():
    return {
        'format': 'dashboard-paper18-retained-recipe-fresh-http-v1',
        'accepted': True,
        'all_health_samples_under_active_restore_observed': True,
        'input_manifest_sha256': 'e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293',
        'diagnostic_source_sha256': {'recipe_fresh_http_diagnostic.py':
            'e100e403c627224a7f67f32f5d24a518a78a7a753adbfd55be3a78864df003b9'},
        'frozen_code_sha256': {
            'adapter.py': '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
            'trial.py': 'c52c11fb005591610a5d8d1f651ebfcf4bc8f43d6462f8da22914476a7bc86cb',
            'runtime-manifest.json': '8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8'},
        'runtime_source_sha256': '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb',
        'health_connection_policy': {'max_connections': 100, 'max_keepalive_connections': 0,
                                     'keepalive_expiry': 5.0},
        'client': {'health_samples': 6, 'attempted_requests': 6, 'planned_health_samples': 6,
                   'requests': [{'request_ordinal': ordinal, 'response_status': 200,
                                 'network_stream_distinct_from_all_prior_successes': True,
                                 'load_active_at_response': True, 'recipes_retained_during_request': 1}
                                for ordinal in range(1, 7)]},
        'cleanup': {'inspect_absence': True, 'label_inventory_empty': True,
                    'oom_killed': False, 'exit_code': 0},
    }


class ReceiptGate(unittest.TestCase):
    def setUp(self):
        for target, name in ((socket, 'create_connection'), (socket.socket, 'connect'),
                             (socket.socket, 'connect_ex'), (socket.socket, 'bind')):
            guard = patch.object(target, name, side_effect=AssertionError('network_forbidden'))
            guard.start(); self.addCleanup(guard.stop)

    def refused(self, value):
        before = deepcopy(value)
        with self.assertRaises(RuntimeError) as caught:
            operator.validate_sampler_receipt(value)
        self.assertTrue(str(caught.exception).startswith('fresh_sampler_'))
        self.assertEqual(value, before)

    def test_exact_positive_receipt_is_accepted_without_mutation(self):
        value = valid_receipt(); before = deepcopy(value)
        self.assertIsNone(operator.validate_sampler_receipt(value))
        self.assertEqual(value, before)

    def test_exact_json_parser_hook_refuses_duplicate_receipt_fields(self):
        # Execute only the nested pure hook, never main's receipt/file access.
        tree = ast.parse((HERE/'fresh_probe_operator.py').read_bytes())
        hook = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
                    and node.name == 'unique')
        namespace = {'require': operator.require}
        fragment = ast.fix_missing_locations(ast.Module(body=[hook], type_ignores=[]))
        exec(compile(fragment, 'public-receipt-key-hook', 'exec'), namespace)
        self.assertEqual(json.loads('{"accepted":true}', object_pairs_hook=namespace['unique']),
                         {'accepted': True})
        with self.assertRaises(RuntimeError) as caught:
            json.loads('{"accepted":false,"accepted":true}', object_pairs_hook=namespace['unique'])
        self.assertTrue(str(caught.exception).startswith('fresh_sampler_'))

    def test_missing_required_fields_and_nonobject_receipts_refuse(self):
        for value in (None, [], True, 'public-placeholder'):
            with self.subTest(value=value): self.refused(value)
        for field in valid_receipt():
            value = valid_receipt(); del value[field]
            with self.subTest(missing=field): self.refused(value)

    def test_wrong_format_acceptance_or_underload_claim_refuses(self):
        for field, item in (('format', 'old-diagnostic'), ('accepted', False), ('accepted', 1),
                            ('all_health_samples_under_active_restore_observed', False),
                            ('all_health_samples_under_active_restore_observed', 1)):
            value = valid_receipt(); value[field] = item
            with self.subTest(field=field, item=item): self.refused(value)

    def test_wrong_input_diagnostic_code_runtime_or_frozen_code_refuses(self):
        cases = []
        for field in ('input_manifest_sha256', 'runtime_source_sha256'):
            value = valid_receipt(); value[field] = '0'*64; cases.append(value)
        value = valid_receipt(); value['diagnostic_source_sha256']['recipe_fresh_http_diagnostic.py'] = '0'*64
        cases.append(value)
        for field in valid_receipt()['frozen_code_sha256']:
            value = valid_receipt(); value['frozen_code_sha256'][field] = '0'*64; cases.append(value)
            value = valid_receipt(); del value['frozen_code_sha256'][field]; cases.append(value)
        value = valid_receipt(); value['frozen_code_sha256']['extra.py'] = '0'*64; cases.append(value)
        for index, value in enumerate(cases):
            with self.subTest(case=index): self.refused(value)

    def test_missing_or_nonobject_diagnostic_code_map_refuses_fixed(self):
        for item in (None, [], 'public-placeholder', {}):
            value = valid_receipt(); value['diagnostic_source_sha256'] = item
            with self.subTest(item=item): self.refused(value)

    def test_changed_or_incomplete_connection_policy_refuses(self):
        for field, item in (('max_connections', 99), ('max_keepalive_connections', 1),
                            ('keepalive_expiry', 4.0)):
            value = valid_receipt(); value['health_connection_policy'][field] = item
            with self.subTest(field=field): self.refused(value)
        value = valid_receipt(); del value['health_connection_policy']['max_keepalive_connections']
        self.refused(value)

    def test_policy_counter_status_and_exit_type_confusion_refuses(self):
        for field in ('attempted_requests', 'planned_health_samples', 'health_samples'):
            value = valid_receipt(); value['client'][field] = 6.0
            with self.subTest(field=field): self.refused(value)
        value = valid_receipt(); value['health_connection_policy']['max_keepalive_connections'] = False
        self.refused(value)
        value = valid_receipt(); value['client']['requests'][0]['response_status'] = 200.0
        self.refused(value)
        value = valid_receipt(); value['cleanup']['exit_code'] = False
        self.refused(value)

    def test_incomplete_counts_or_unordered_response_ordinals_refuse(self):
        for field in ('attempted_requests', 'planned_health_samples', 'health_samples'):
            value = valid_receipt(); value['client'][field] = 5
            with self.subTest(field=field): self.refused(value)
        for requests in ([], valid_receipt()['client']['requests'][:-1],
                          list(reversed(valid_receipt()['client']['requests']))):
            value = valid_receipt(); value['client']['requests'] = requests
            with self.subTest(count=len(requests)): self.refused(value)
        value = valid_receipt(); value['client']['requests'][0]['request_ordinal'] = True
        self.refused(value)

    def test_failed_nonactive_or_reused_stream_response_refuses(self):
        for field, item in (('response_status', 500),
                            ('network_stream_distinct_from_all_prior_successes', False),
                            ('network_stream_distinct_from_all_prior_successes', None),
                            ('load_active_at_response', False), ('recipes_retained_during_request', 0),
                            ('recipes_retained_during_request', -1), ('recipes_retained_during_request', True)):
            value = valid_receipt(); value['client']['requests'][4][field] = item
            with self.subTest(field=field, item=item): self.refused(value)

    def test_uncertain_cleanup_oom_or_nonzero_exit_refuses(self):
        for field, item in (('inspect_absence', False), ('label_inventory_empty', False),
                            ('oom_killed', True), ('exit_code', 1)):
            value = valid_receipt(); value['cleanup'][field] = item
            with self.subTest(field=field): self.refused(value)
        for field in valid_receipt()['cleanup']:
            value = valid_receipt(); del value['cleanup'][field]
            with self.subTest(missing=field): self.refused(value)


if __name__ == '__main__':
    unittest.main()
