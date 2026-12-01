"""Owned real PostgreSQL physical-size evidence; never a production connection."""
import asyncio
import os
from pathlib import Path
import unittest

from tests.postgres import harness
from tools.measure_prospective_capacity import (
    genuine_held_prefix, insert_fixture_entries, physical_snapshot,
)

MIGRATIONS = Path(__file__).resolve().parents[4]/'supabase/migrations'


class ProspectiveCapacitySQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get(harness.OPT_IN) != '1':
            raise unittest.SkipTest('Explicit isolated PostgreSQL opt-in required')
        # Model evidence is generated from literal provider capsules and the
        # public kernel; fixture inserts below deliberately do not claim RPC
        # admission or a physical worst-case bound for arbitrary future data.
        cls.prefix = asyncio.run(genuine_held_prefix())
        cls.db = harness.IsolatedPostgres(); cls.addClassCleanup(cls.db.close); cls.db.start()
        for name in ('20261117010000_vonneumann_paper_v6.sql',
                '20261118010000_vonneumann_paper_v6_search_path.sql'):
            cls.db.sql((MIGRATIONS/name).read_text())
        cls.before = physical_snapshot(cls.db)
        insert_fixture_entries(cls.db, cls.prefix['entries'])
        cls.after = physical_snapshot(cls.db)

    def test_genuine_kernel_wires_have_independent_heap_index_and_toast_measurements(self):
        self.assertEqual(len(self.prefix['runtime'].state.to_dict()['positions']), 8)
        expected = sum(len(entry.wire) for entry in self.prefix['entries'])
        actual = int(self.db.scalar('SELECT sum(octet_length(wire)) FROM vn_paper_v6.entries;'))
        self.assertEqual(actual, expected)
        before = next(row for row in self.before if row['table'] == 'entries')
        after = next(row for row in self.after if row['table'] == 'entries')
        self.assertGreater(after['heap_bytes'], before['heap_bytes'])
        self.assertGreater(after['index_bytes'], 0)
        self.assertGreater(after['toast_bytes'], before['toast_bytes'])
        self.assertEqual(after['total_bytes'], after['table_bytes']+after['index_bytes'])
        # TOAST is already included; adding it again would double-count storage.
        self.assertGreater(after['table_bytes']+after['index_bytes']+after['toast_bytes'], after['total_bytes'])
        self.assertNotEqual(after['total_bytes']-before['total_bytes'], expected)

    def test_controls_consume_physical_storage_without_any_retained_wire(self):
        owner, run = self.prefix['owner_id'], self.prefix['run_id']
        before = next(row for row in physical_snapshot(self.db) if row['table'] == 'controls')
        self.db.sql("INSERT INTO vn_paper_v6.controls(owner_id,run_id,request_id,action) "
            "SELECT '%s','%s',md5('capacity-control-'||i::text)::uuid,'stop' "
            "FROM generate_series(1,2048) i;" % (owner, run))
        after = next(row for row in physical_snapshot(self.db) if row['table'] == 'controls')
        self.assertEqual(self.db.scalar('SELECT count(*) FROM vn_paper_v6.controls;'), '2048')
        self.assertGreater(after['total_bytes'], before['total_bytes'])
        self.assertGreater(after['heap_bytes'], 0)
        self.assertGreater(after['index_bytes'], before['index_bytes'])
        self.assertEqual(after['total_bytes'], after['table_bytes']+after['index_bytes'])


if __name__ == '__main__': unittest.main()
