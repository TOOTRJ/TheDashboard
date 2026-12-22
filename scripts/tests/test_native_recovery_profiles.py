"""Reject stale or incomplete local recovery comparisons without rerunning Docker."""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT/'services/vonneumann/research/paper-native-recovery-20261220'
spec = spec_from_file_location('native_profiles', HERE/'verify_native.py')
profiles = module_from_spec(spec)
spec.loader.exec_module(profiles)


class NativeProfileTests(unittest.TestCase):
    def test_all_sealed_public_comparisons_are_consistent(self):
        self.assertEqual(set(profiles.verify()), {244, 423})

    def test_incomplete_or_mislabeled_evidence_refuses(self):
        for group, field, bad in (
            ('runtime', 'sha256', profiles.BASE),
            ('budget', 'replayed_entries', 422),
            ('budget', 'max_seconds', 901),
            ('budget', 'checkpoint_import', True),
            ('local_quota', 'memory_max', 500000000),
            ('local_quota', 'cpu_max', 'max 100000'),
            ('local_quota', 'swap_max', 1),
            ('local_quota', 'oom_kill', 1),
            ('local_quota', 'cleanup_verified', False),
            ('reference', 'state_root', '0'*64),
            (None, 'hosted_qualification', True),
            (None, 'whole_history_and_identities_matched', False),
            (None, 'held_at_stop', 2),
            (None, 'aborted_ineligible', 0),
        ):
            with self.subTest(group=group, field=field):
                data = json.loads(profiles.read(HERE/'extended.json'))
                (data if group is None else data[group])[field] = bad
                with self.assertRaises(ValueError):
                    profiles.check(data, profiles.CANDIDATE, 423)

    def test_independent_replay_and_comparison_counts_are_required(self):
        baseline = json.loads(profiles.read(HERE/'baseline.json'))
        for name in ('first_model', 'second_model', 'ledger_wire', 'state_decode',
                     'candidate_validation', 'numeric_decode', 'numeric_encode'):
            with self.subTest(name=name):
                data = json.loads(profiles.read(HERE/'candidate.json'))
                data['timings'][name]['calls'] -= 1
                with self.assertRaises(ValueError):
                    profiles.compare(baseline, data, 244)


if __name__ == '__main__':
    unittest.main()
