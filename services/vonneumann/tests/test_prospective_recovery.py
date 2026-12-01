"""Deterministic accounting limits; no wait, checkpoint import or native I/O."""
import unittest
from vonneumann.core.prospective_recovery import RecoveryPolicy, RecoveryBudget, RecoveryLimit


class RecoveryBudgetTests(unittest.TestCase):
    def test_exact_limits_accept_and_each_next_measurement_refuses(self):
        for field, charge, reason in (('max_bytes', {'bytes': 1025}, 'recovery_byte_limit'),
                ('max_pages', {'pages': 2}, 'recovery_page_limit'),
                ('max_entries', {'entries': 3}, 'recovery_entry_limit')):
            kwargs = {'max_bytes': 1024, 'max_pages': 1, 'max_entries': 2}
            budget = RecoveryBudget(RecoveryPolicy(**kwargs), monotonic=lambda: 0)
            with self.subTest(field=field), self.assertRaises(RecoveryLimit) as raised:
                budget.check(**charge)
            self.assertEqual(raised.exception.reason, reason)
        budget = RecoveryBudget(RecoveryPolicy(max_bytes=1024, max_pages=1, max_entries=2), monotonic=lambda: 0)
        budget.check(bytes=1024, pages=1, entries=2)
        self.assertFalse(budget.to_dict()['checkpoint_import'])

    def test_boolean_limits_and_measurement_aliases_refuse(self):
        with self.assertRaises(ValueError): RecoveryPolicy(max_seconds=True)
        budget = RecoveryBudget(RecoveryPolicy(), monotonic=lambda: 0)
        with self.assertRaises(ValueError): budget.check(bytes=True)


if __name__ == '__main__':
    unittest.main()
