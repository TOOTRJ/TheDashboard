"""Independent inventory reconciliation and exact reserve/overshoot boundaries."""
import base64
import json
import unittest

from vonneumann.core import prospective_capacity as c


class ProspectiveCapacityTests(unittest.TestCase):
    def empty(self, **changes):
        values = {key: c.WireTotals(0, 0) for key in c.KINDS}
        return c.Inventory(**(values | {'controls': 0} | changes))

    def test_reserve_covers_whole_prepared_copy_one_native_entry_and_retained_cache(self):
        wires = (base64.b64encode(b'x'*c.MAX_ENTRY_BYTES).decode(),)
        bundle = json.dumps({'entries': list(wires), 'version': 18, 'owner_id': 'a'*36,
            'run_id': 'b'*36, 'stop_id': 'c'*36, 'sequence': str(2**63-1),
            'head_sha256': 'd'*64}, sort_keys=True, separators=(',', ':')).encode()
        self.assertEqual(sum(map(len, wires)), 699_052)
        self.assertLessEqual(len(bundle), c.MAX_PREPARED_BYTES)
        self.assertEqual(c.DERIVED_TERMINAL_BYTES, 2_451_648)
        self.assertEqual(c.TERMINAL_RESERVE_BYTES-c.DERIVED_TERMINAL_BYTES, 694_080)
        self.assertLessEqual(c.terminal_charge((c.MAX_ENTRY_BYTES,), c.MAX_PREPARED_BYTES,
            cached_rescue_bytes=c.MAX_ENTRY_BYTES), c.TERMINAL_RESERVE_BYTES)

    def test_final_insert_entire_charge_cannot_overshoot_normal_partition(self):
        charge = c.insert_charge('artifacts', c.MAX_ARTIFACT_BYTES)
        self.assertTrue(c.ordinary_fits(c.NORMAL_LIMIT_BYTES-charge, 'artifacts', c.MAX_ARTIFACT_BYTES, phase='open'))
        self.assertFalse(c.ordinary_fits(c.NORMAL_LIMIT_BYTES-charge+1, 'artifacts', c.MAX_ARTIFACT_BYTES, phase='open'))
        for phase in ('closing', 'prepared', 'applied'):
            for kind in (*c.KINDS, 'controls'):
                self.assertFalse(c.ordinary_fits(512, kind, 0 if kind == 'controls' else 1, phase=phase))

    def test_independent_inventory_includes_controls_run_and_prepared_copy(self):
        inv = self.empty(entries=c.WireTotals(2, 30), sources=c.WireTotals(1, 15),
            artifacts=c.WireTotals(1, 20), controls=2, closing=True, prepared_bytes=100, rescue_bytes=200)
        # Four wire rows +two controls +one run +prepared row +rescue cache.
        expected = 65 + 9*c.ROW_BYTES + c.CLOSING_BYTES + 100 + 200
        self.assertEqual(inv.reconcile(stored_raw_bytes=65, stored_accounted_bytes=expected)['accounted_bytes'], expected)
        for raw, counted in ((64, expected), (65, expected-512), (65, expected-100)):
            with self.assertRaises(c.CapacityRefused): inv.reconcile(stored_raw_bytes=raw, stored_accounted_bytes=counted)

    def test_invalid_or_ambiguous_inventory_does_not_become_a_budget(self):
        for totals in (c.WireTotals(0, 1), c.WireTotals(1, 0), c.WireTotals(True, 1),
                c.WireTotals(1, c.MAX_ENTRY_BYTES+1)):
            with self.subTest(totals=totals), self.assertRaises(c.CapacityRefused):
                self.empty(entries=totals).reconcile(stored_raw_bytes=1, stored_accounted_bytes=1)
        with self.assertRaises(c.CapacityRefused): self.empty(prepared_bytes=1).reconcile(stored_raw_bytes=0, stored_accounted_bytes=1025)
        with self.assertRaises(c.CapacityRefused): self.empty().reconcile(stored_raw_bytes=False, stored_accounted_bytes=512)

    def test_terminal_extras_and_excess_payload_are_refused(self):
        for entries, prepared in (((1,)*2, 1), ((0,), 1), ((c.MAX_ENTRY_BYTES+1,), 1),
                ((1,), c.MAX_PREPARED_BYTES+1), ((True,), 1), ((1,), True)):
            with self.subTest(entries=entries, prepared=prepared), self.assertRaises(c.CapacityRefused):
                c.terminal_charge(entries, prepared, cached_rescue_bytes=1)

    def test_head_zero_has_empty_bundle_and_seeded_close_reuses_cache_length(self):
        empty = c.terminal_charge((), 200, cached_rescue_bytes=0)
        self.assertEqual(empty, 200+c.PREPARED_ROW_BYTES+c.CLOSING_BYTES+c.ROW_BYTES)
        with self.assertRaises(c.CapacityRefused): c.terminal_charge((), 200, cached_rescue_bytes=1)
        with self.assertRaises(c.CapacityRefused): c.terminal_charge((100,), 200, cached_rescue_bytes=99)

    def test_full_collector_pipeline_and_economic_pair_bound_are_explicit(self):
        self.assertEqual(c.MAX_COLLECTION_BYTES, 26*c.MIB+5*c.ROW_BYTES)
        self.assertEqual(c.MAX_ITERATION_BYTES, 27*c.MIB+7*c.ROW_BYTES+c.MAX_RESCUE_CHARGE)
        self.assertLess(c.MAX_ITERATION_BYTES, c.NORMAL_LIMIT_BYTES)

    def test_projection_preserves_fractional_cadence_and_does_not_authorize(self):
        projection = c.representative_projection(sample_seconds=30,
            source_bytes_per_sample=15000, economic_bytes_per_sample=330000)
        self.assertEqual(projection['seeded_bytes_per_hour'], {'numerator': 41_400_000, 'denominator': 1})
        self.assertEqual(projection['bytes_to_first_evaluation'], {'numerator': 68_850_000, 'denominator': 1})
        self.assertEqual(projection['qualifying_minutes'], 975)
        self.assertFalse(projection['admission_authorized'])
        self.assertFalse(projection['physical_storage_verified'])
        self.assertFalse(projection['hosted_cadence_verified'])
        with self.assertRaises(c.CapacityRefused): c.representative_projection(sample_seconds=True, source_bytes_per_sample=1, economic_bytes_per_sample=1)

    def test_collection_preflight_requires_full_pipeline_and_finite_authority(self):
        head = {'protocol': 18, 'phase': 'open', 'accounted_bytes': c.NORMAL_LIMIT_BYTES-c.MAX_ITERATION_BYTES,
            'normal_limit': c.NORMAL_LIMIT_BYTES, 'reserve_bytes': c.TERMINAL_RESERVE_BYTES,
            'expires_at_us': 200_000_001, 'db_now_us': 1}
        self.assertTrue(c.collection_capacity(head, required_authority_us=200_000_000)['can_collect'])
        short = {**head, 'accounted_bytes': head['accounted_bytes']+1}
        self.assertEqual(c.collection_capacity(short, required_authority_us=1)['reason'], 'normal_capacity')
        expired = {**head, 'expires_at_us': 1}
        self.assertEqual(c.collection_capacity(expired, required_authority_us=1)['reason'], 'credential_deadline')
        for phase in ('closing', 'prepared', 'applied'):
            self.assertEqual(c.collection_capacity({**head, 'phase': phase}, required_authority_us=1)['reason'], 'native_closing')
        for key, value in (('protocol', True), ('accounted_bytes', -1),
                ('normal_limit', c.RUN_LIMIT_BYTES), ('reserve_bytes', 1), ('db_now_us', False)):
            with self.subTest(key=key), self.assertRaises(c.CapacityRefused):
                c.collection_capacity({**head, key: value}, required_authority_us=1)

    def test_atomic_rescue_replacement_reclaims_only_the_superseded_cache(self):
        self.assertEqual(c.rescue_append_delta(10, old_rescue_bytes=0, new_rescue_bytes=20), 10+20+2*c.ROW_BYTES)
        self.assertEqual(c.rescue_append_delta(10, old_rescue_bytes=20, new_rescue_bytes=30), 10+10+c.ROW_BYTES)
        shrinking = c.rescue_append_delta(1, old_rescue_bytes=c.MAX_ENTRY_BYTES, new_rescue_bytes=1)
        self.assertLess(shrinking, 0)
        self.assertTrue(c.rescue_append_fits(c.NORMAL_LIMIT_BYTES, 1,
            old_rescue_bytes=c.MAX_ENTRY_BYTES, new_rescue_bytes=1, phase='open'))
        growth = c.rescue_append_delta(10, old_rescue_bytes=20, new_rescue_bytes=30)
        self.assertTrue(c.rescue_append_fits(c.NORMAL_LIMIT_BYTES-growth, 10,
            old_rescue_bytes=20, new_rescue_bytes=30, phase='open'))
        self.assertFalse(c.rescue_append_fits(c.NORMAL_LIMIT_BYTES-growth+1, 10,
            old_rescue_bytes=20, new_rescue_bytes=30, phase='open'))
        for phase in ('closing', 'prepared', 'applied'):
            self.assertFalse(c.rescue_append_fits(1000, 1,
                old_rescue_bytes=100, new_rescue_bytes=1, phase=phase))

    def test_cache_growth_telescopes_across_two_normal_model_phases(self):
        old, middle, final = 100, c.MAX_ENTRY_BYTES, 200
        charge = (c.rescue_append_delta(50, old_rescue_bytes=old, new_rescue_bytes=middle)
            + c.rescue_append_delta(75, old_rescue_bytes=middle, new_rescue_bytes=final))
        self.assertEqual(charge, 50+75+2*c.ROW_BYTES+final-old)
        self.assertEqual(c.MAX_ITERATION_BYTES, 28_839_936)

    def test_original_append_hash_pair_includes_rescue_even_after_later_replacement(self):
        first = c.append_identity(b'original entry', b'first genuine rescue')
        self.assertEqual(first, c.append_identity(b'original entry', b'first genuine rescue'))
        changed = c.append_identity(b'original entry', b'different rescue')
        self.assertEqual(first['entry_sha256'], changed['entry_sha256'])
        self.assertNotEqual(first['rescue_sha256'], changed['rescue_sha256'])
        self.assertNotEqual(first, c.append_identity(b'different entry', b'first genuine rescue'))
        # A later head's derived cache cannot redefine the earlier request pair.
        later = c.append_identity(b'later entry', b'later rescue')
        self.assertNotEqual(first, later)
        with self.assertRaises(c.CapacityRefused): c.append_identity(b'entry', b'')


if __name__ == '__main__': unittest.main()
