"""Synthetic, network-denied contract tests; never open the retained pilot export.

The small wires below exercise storage integrity, not economic replay.  Expected
hashes and inventories are computed independently of the selector/adapter.
"""
from __future__ import annotations

import asyncio
import base64
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID


HERE = Path(__file__).resolve().parent
CATEGORIES = ("sources", "artifacts", "entries")
CORE = {
    "sources": ("sequence", "packet_id", "sha256", "size", "accepted_at_us", "receipt_sha256"),
    "artifacts": ("sequence", "kind", "sha256", "size"),
    "entries": ("sequence", "command_id", "sha256", "size", "accepted_at_us"),
}


def load_public(name):
    spec = importlib.util.spec_from_file_location("quota_test_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def metadata(category, sequence, wire, *, identity=None):
    value = {"sequence": sequence, "size": len(wire), "sha256": digest(wire),
             "wire_sha256": digest(wire)}
    if category == "artifacts":
        value.update(kind="mark", sha256=digest(b"semantic:" + wire))
    else:
        value["packet_id" if category == "sources" else "command_id"] = str(
            UUID(int=identity if identity is not None else sequence + (100 if category == "sources" else 200)))
        value["accepted_at_us"] = 1_700_000_000_000_000 + sequence
        if category == "sources":
            value["receipt_sha256"] = digest(b"receipt:" + wire)
    value["metadata_sha256"] = digest(":".join(str(value[key]) for key in CORE[category]).encode("ascii"))
    return value


def synthetic_rows():
    return [(category, sequence, metadata(category, sequence, wire), wire)
            for category, sequences in (("sources", (2, 7)), ("artifacts", (3, 11)),
                                        ("entries", (1, 2)))
            for sequence in sequences
            for wire in [encode({"synthetic": category, "sequence": sequence})]]


def inventory(rows):
    result = {}
    for category in CATEGORIES:
        selected = sorted((row for row in rows if row[0] == category), key=lambda row: row[1])
        root = ",".join(f"{seq}:{meta['wire_sha256']}:{meta['metadata_sha256']}"
                        for _, seq, meta, _ in selected).encode("ascii")
        result[category] = {"rows": len(selected), "raw_bytes": sum(len(row[3]) for row in selected),
                            "through_sequence": selected[-1][1], "original_root": digest(root)}
    return result


def raw_database(rows, *, complete=True):
    connection = sqlite3.connect(":memory:")
    # Deliberately no PK: hostile duplicates must be rejected by the curator.
    connection.execute("CREATE TABLE original_rows(category,sequence,metadata,wire)")
    connection.execute("CREATE TABLE export_state(name,value)")
    connection.execute("INSERT INTO export_state VALUES('complete',?)", ("true" if complete else "false",))
    for category, sequence, meta, wire in rows:
        connection.execute("INSERT INTO original_rows VALUES(?,?,?,?)",
                           (category, sequence, encode(meta).decode("ascii"), wire))
    return connection


class SyntheticBoundary(unittest.TestCase):
    def setUp(self):
        self.network = [patch.object(socket, "create_connection", side_effect=AssertionError("network_forbidden")),
                        patch.object(socket.socket, "connect", side_effect=AssertionError("network_forbidden")),
                        patch.object(socket.socket, "connect_ex", side_effect=AssertionError("network_forbidden"))]
        for guard in self.network:
            guard.start()
            self.addCleanup(guard.stop)
        self.selector = load_public("selector")

    def curate(self, rows=None, expected=None, *, complete=True):
        rows = synthetic_rows() if rows is None else rows
        source = raw_database(rows, complete=complete)
        destination = sqlite3.connect(":memory:")
        self.addCleanup(source.close)
        self.addCleanup(destination.close)
        result = self.selector.curate_rows(source, destination,
                                          inventory(rows) if expected is None else expected)
        return source, destination, result

    def refusal(self, rows=None, expected=None, *, complete=True):
        rows = synthetic_rows() if rows is None else rows
        source = raw_database(rows, complete=complete)
        destination = sqlite3.connect(":memory:")
        self.addCleanup(source.close)
        self.addCleanup(destination.close)
        with self.assertRaises(self.selector.Refused) as caught:
            self.selector.curate_rows(source, destination,
                                      inventory(rows) if expected is None else expected)
        # Partial staging is not publication; no failed input becomes complete.
        if destination.execute("SELECT 1 FROM sqlite_master WHERE name='export_state'").fetchone():
            self.assertIsNone(destination.execute("SELECT 1 FROM export_state WHERE name='complete'").fetchone())
        self.assertNotIn("synthetic", str(caught.exception))
        return str(caught.exception)


class SelectorTests(SyntheticBoundary):
    def test_exact_roots_preserve_global_gaps_and_strip_unapproved_source_metadata(self):
        rows = synthetic_rows()
        rows[0][2]["provider_url"] = "private-value-must-not-cross"
        rows[0][2]["environment"] = {"secret": "private-value-must-not-cross"}
        before = [(category, seq, dict(meta), wire) for category, seq, meta, wire in rows]
        source, destination, result = self.curate(rows)
        self.assertEqual(result, inventory(before))
        self.assertEqual(source.execute("SELECT COUNT(*) FROM original_rows").fetchone(), (6,))
        self.assertEqual(rows, before)
        for category, seq, text, wire in destination.execute("SELECT * FROM original_rows ORDER BY category,sequence"):
            selected = json.loads(text)
            self.assertEqual(set(selected), set(CORE[category]) | {"wire_sha256", "metadata_sha256"})
            original = next(meta for cat, number, meta, _ in before
                            if cat == category and number == seq)
            self.assertEqual(selected, {key: original[key] for key in
                                      (*CORE[category], "wire_sha256", "metadata_sha256")})
            self.assertNotIn("private-value", text)
            self.assertEqual(digest(wire), selected["wire_sha256"])
        self.assertEqual(destination.execute("SELECT value FROM export_state WHERE name='complete'").fetchone(), ("true",))
        self.assertEqual({row[0] for row in destination.execute("SELECT name FROM sqlite_master WHERE type='table'")},
                         {"original_rows", "export_state"})

    def test_duplicate_sequence_is_refused_even_with_recomputed_root(self):
        rows = synthetic_rows()
        category, sequence, _, wire = rows[0]
        rows.append((category, sequence, metadata(category, sequence, wire, identity=999), wire))
        self.assertEqual(self.refusal(rows), "original_sequence_gap_or_regression")

    def test_missing_row_cannot_match_retained_inventory(self):
        rows = synthetic_rows()
        self.assertEqual(self.refusal(rows[1:], inventory(rows)), "inventory_root_or_count_mismatch")

    def test_economic_gap_is_refused_while_source_and_recipe_gaps_are_valid(self):
        rows = synthetic_rows()
        cat, _, _, wire = rows[-1]
        rows[-1] = (cat, 3, metadata(cat, 3, wire), wire)
        self.assertEqual(self.refusal(rows), "original_sequence_gap_or_regression")

    def test_more_rows_than_pinned_inventory_refuses_before_publication(self):
        rows = synthetic_rows()
        old = inventory(rows)
        wire = b"another-source"
        rows.append(("sources", 12, metadata("sources", 12, wire), wire))
        self.assertEqual(self.refusal(rows, old), "inventory_row_limit")

    def test_wrong_wire_or_metadata_digest_refuses(self):
        for field in ("wire_sha256", "metadata_sha256", "sha256"):
            with self.subTest(field=field):
                rows = synthetic_rows()
                rows[0][2][field] = "0" * 64
                self.refusal(rows)

    def test_wrong_inventory_root_sum_cursor_and_count_refuse(self):
        for field, value in (("original_root", "0" * 64), ("raw_bytes", 1),
                             ("through_sequence", 99), ("rows", 1)):
            with self.subTest(field=field):
                expected = inventory(synthetic_rows())
                expected["sources"][field] = value
                self.refusal(expected=expected)

    def test_invalid_types_booleans_and_claimed_wire_caps_refuse(self):
        for field, value in (("sequence", True), ("size", True), ("accepted_at_us", False),
                             ("size", 1024**2 + 1), ("packet_id", "not-a-uuid")):
            with self.subTest(field=field, value=value):
                rows = synthetic_rows()
                rows[0][2][field] = value
                self.refusal(rows, inventory(synthetic_rows()))

    def test_unknown_category_or_incomplete_export_refuses(self):
        rows = synthetic_rows()
        self.assertEqual(self.refusal(complete=False), "export_incomplete")
        rows.append(("secrets", 1, {}, b"sensitive-marker"))
        self.assertEqual(self.refusal(rows, inventory(synthetic_rows())), "database_category_refused")

    def test_duplicate_json_keys_nonfinite_and_oversized_json_refuse(self):
        for raw in (b'{"sequence":1,"sequence":2}', b'{"value":NaN}', b"x" * 65537):
            with self.subTest(bytes=len(raw)):
                with self.assertRaises(self.selector.Refused):
                    self.selector.parse_json(raw)

    def test_duplicate_original_identity_refuses_without_expression_indexes(self):
        for category, identity_field in (("sources", "packet_id"), ("entries", "command_id")):
            with self.subTest(category=category):
                rows = synthetic_rows()
                selected = [row for row in rows if row[0] == category]
                selected[1][2][identity_field] = selected[0][2][identity_field]
                selected[1][2]["metadata_sha256"] = digest(":".join(
                    str(selected[1][2][key]) for key in CORE[category]).encode("ascii"))
                self.refusal(rows)
        rows = synthetic_rows()
        selected = [row for row in rows if row[0] == "artifacts"]
        selected[1][2]["sha256"] = selected[0][2]["sha256"]
        selected[1][2]["metadata_sha256"] = digest(":".join(
            str(selected[1][2][key]) for key in CORE["artifacts"]).encode("ascii"))
        self.refusal(rows)

    def test_curated_schema_has_no_json_expression_indexes(self):
        _, destination, _ = self.curate()
        indexes = destination.execute("SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL").fetchall()
        self.assertEqual(indexes, [])

    def test_outer_acl_refusal_precedes_all_private_original_access(self):
        with tempfile.TemporaryDirectory(prefix="paper18-synthetic-selector-") as temporary:
            root = Path(temporary).resolve()
            (root / "supabase/audits").mkdir(parents=True)
            (root / "ssl").mkdir(mode=0o700)
            public = root / "supabase/audits/2026-12-09-paper-pilot-replay.json"
            public.write_bytes(b"{}")
            with patch.object(self.selector, "ROOT", root), \
                    patch.object(self.selector, "PUBLIC_REPLAY_SHA256", digest(b"{}")), \
                    patch.object(self.selector.os, "getuid", return_value=501), \
                    patch.object(self.selector, "_check_outer", side_effect=self.selector.Refused("handoff_acl_refused")), \
                    patch.object(self.selector, "_file_metadata", side_effect=AssertionError("private_access")) as metadata_read, \
                    patch.object(self.selector, "_read_private", side_effect=AssertionError("private_access")) as private_read, \
                    patch.object(self.selector, "_open_source", side_effect=AssertionError("private_access")) as source_read:
                with self.assertRaises(self.selector.Refused) as caught:
                    self.selector.curate()
                self.assertEqual(caught.exception.reason, "handoff_acl_refused")
                metadata_read.assert_not_called(); private_read.assert_not_called(); source_read.assert_not_called()


class FiveFileFixture:
    """Only synthetic originals; no path/profile is accepted from the real run."""
    def __init__(self, parent, adapter):
        # macOS may spell its default temporary root /tmp while its actual
        # location is /private/tmp.  Canonicalize our own fixture ancestor;
        # deliberately injected input symlinks still exercise the real guard.
        self.directory = Path(parent).resolve() / "input"
        self.directory.mkdir(mode=0o700)
        owner, run = adapter.PUBLIC_PROFILE["owner_id"], adapter.PUBLIC_PROFILE["run_id"]
        self.rows = synthetic_rows()[:4]
        previous = None
        for sequence in (1, 2):
            wire = encode({"format": "dashboard-prospective-paper-journal-v1", "owner_id": owner,
                           "run_id": run, "command_id": str(UUID(int=sequence + 200)),
                           "sequence": str(sequence), "previous_sha256": previous,
                           "witness": {"kind": "synthetic-storage-only"},
                           "candidate_sha256": digest(b"{}"), "candidate_wire": "{}"})
            self.rows.append(("entries", sequence, metadata("entries", sequence, wire), wire))
            previous = digest(wire)
        terminal_wire = self.rows[-1][3]
        request = str(UUID(int=999))
        bundle = encode({"format": "dashboard-paper-terminal-bundle-v1", "owner_id": owner,
                         "run_id": run, "closing_request_id": request, "frozen_sequence": 1,
                         "frozen_sha256": digest(self.rows[-2][3]),
                         "entries": [base64.b64encode(terminal_wire).decode("ascii")]})
        self.profile = deepcopy(adapter.PUBLIC_PROFILE)
        self.profile.update(sequence=2, sha256=previous, accounted_bytes=100_000,
                            inventory=inventory(self.rows))
        self.descriptor = {
            "format": "dashboard-paper18-recovery-descriptor-v1", "owner_id": owner, "run_id": run,
            "rpc_body_sha256": self.profile["rpc_body_sha256"],
            "native_head": {"sequence": 2, "sha256": previous, "accounted_bytes": 100_000,
                            "expires_at_us": 1_700_000_000_000_000,
                            "db_now_us": 1_700_000_000_000_100},
            "closing": {"request_id": request, "reason": "recovery", "phase": "applied",
                        "frozen_sequence": 1, "frozen_sha256": digest(self.rows[-2][3]),
                        "bundle_sha256": digest(bundle)},
            "latest_control": {"sequence": 10, "request_id": request, "action": "stop"},
            "archive_read_clock_us": 1_700_000_000_000_100,
            "inventory": inventory(self.rows),
            "provenance": {"public_replay_sha256": self.profile["public_replay_sha256"],
                           "snapshot_sha256": digest(b"synthetic-snapshot"),
                           "getter_clock_sha256": digest(b"synthetic-getter-clock"),
                           "terminal_source_sha256": digest(bundle),
                           "rescue_source_sha256": digest(terminal_wire)},
        }
        self.write("terminal.bin", bundle)
        self.write("rescue.bin", terminal_wire)
        self.write("descriptor.json", encode(self.descriptor))
        self.database()
        self.seal()

    def unlock(self):
        self.directory.chmod(0o700)

    def write(self, name, raw):
        self.unlock()
        target = self.directory / name
        if target.exists():
            target.chmod(0o600)
        target.write_bytes(raw)
        target.chmod(0o444)

    def database(self):
        self.unlock()
        target = self.directory / "originals.sqlite3"
        if target.exists():
            target.chmod(0o600)
            target.unlink()
        connection = sqlite3.connect(target)
        try:
            connection.execute("CREATE TABLE original_rows(category TEXT NOT NULL,sequence INTEGER NOT NULL,"
                               "metadata TEXT NOT NULL,wire BLOB NOT NULL,PRIMARY KEY(category,sequence))")
            connection.execute("CREATE TABLE export_state(name TEXT PRIMARY KEY,value TEXT NOT NULL)")
            connection.execute("INSERT INTO export_state VALUES('complete','true')")
            connection.executemany("INSERT INTO original_rows VALUES(?,?,?,?)",
                                   [(cat, seq, encode(meta).decode(), wire) for cat, seq, meta, wire in self.rows])
            connection.commit()
        finally:
            connection.close()
        target.chmod(0o444)

    def seal(self, *, manifest=None):
        if manifest is None:
            manifest = {"format": "dashboard-paper18-recovery-input-manifest-v1", "files": {}}
            for name in ("originals.sqlite3", "descriptor.json", "terminal.bin", "rescue.bin"):
                raw = (self.directory / name).read_bytes()
                manifest["files"][name] = {"bytes": len(raw), "sha256": digest(raw)}
        self.write("INPUT-MANIFEST.json", encode(manifest))
        self.manifest_sha256 = digest((self.directory / "INPUT-MANIFEST.json").read_bytes())
        self.directory.chmod(0o555)

    def cleanup(self):
        self.unlock()
        for item in self.directory.iterdir():
            if not item.is_symlink():
                item.chmod(0o600)


class AdapterTests(SyntheticBoundary):
    def setUp(self):
        super().setUp()
        self.adapter = load_public("adapter")
        self.temporary = tempfile.TemporaryDirectory(prefix="paper18-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.fixture = FiveFileFixture(self.temporary.name, self.adapter)
        self.addCleanup(self.fixture.cleanup)
        self.profile_patch = patch.object(self.adapter, "PUBLIC_PROFILE", self.fixture.profile)
        self.profile_patch.start()
        self.addCleanup(self.profile_patch.stop)

    def open(self, **kwargs):
        archive = self.adapter.open_inputs(self.fixture.directory, self.fixture.manifest_sha256, **kwargs)
        self.addCleanup(lambda: asyncio.run(archive.close()))
        return archive

    def refused_open(self, reason=None, **kwargs):
        with self.assertRaises(self.adapter.Refused) as caught:
            self.open(**kwargs)
        if reason:
            self.assertEqual(caught.exception.reason, reason)
        return caught.exception.reason

    def rewrite_descriptor(self):
        self.fixture.write("descriptor.json", encode(self.fixture.descriptor))
        self.fixture.seal()

    def test_expired_applied_head_controls_and_original_clocks_are_preserved(self):
        archive = self.open()
        head = asyncio.run(archive.head())
        self.assertEqual(head["phase"], "applied")
        self.assertLess(head["expires_at_us"], head["db_now_us"])
        self.assertEqual(head["db_now_us"], self.fixture.descriptor["archive_read_clock_us"])
        self.assertEqual(asyncio.run(archive.latest_control()),
                         {**archive._scope(), **self.fixture.descriptor["latest_control"]})
        head["phase"] = "invented"
        self.assertEqual(asyncio.run(archive.head())["phase"], "applied")
        closing = asyncio.run(archive.get_closing())
        self.assertEqual(closing["frozen_sequence"], 1)
        self.assertEqual(closing["bundle_wire"], (self.fixture.directory / "terminal.bin").read_bytes())
        with self.assertRaises(self.adapter.Refused) as caught:
            asyncio.run(archive.get_rescue())
        self.assertEqual(caught.exception.reason, "rescue_not_current")

    def test_global_cursor_pages_original_ids_and_repeated_reads_are_charged(self):
        archive = self.open()
        first = asyncio.run(archive.source_inventory(limit=1))
        second = asyncio.run(archive.source_inventory(after_sequence=first[-1]["sequence"], limit=1))
        self.assertEqual([first[0]["sequence"], second[0]["sequence"]], [2, 7])
        before = archive.audit_snapshot()
        packet = asyncio.run(archive.get_source(first[0]["packet_id"]))
        after = archive.audit_snapshot()
        again = asyncio.run(archive.get_source(first[0]["packet_id"]))
        twice = archive.audit_snapshot()
        self.assertEqual(packet, again)
        self.assertEqual(after["wire_bytes"] - before["wire_bytes"], len(first[0]["wire"]))
        self.assertEqual(twice["wire_bytes"] - after["wire_bytes"], len(first[0]["wire"]))
        self.assertEqual(twice["pages"] - after["pages"], 1)
        self.assertEqual(packet["accepted_at_us"], first[0]["accepted_at_us"])
        self.assertNotIn("sealed_at_us", packet)
        self.assertEqual(packet["available_at_upper_us"], self.fixture.descriptor["archive_read_clock_us"])
        recipes = asyncio.run(archive.artifact_inventory(after_sequence=3))
        self.assertEqual([row["sequence"] for row in recipes], [11])
        self.assertEqual(asyncio.run(archive.get_artifact("mark", recipes[0]["sha256"])), recipes[0]["wire"])
        self.assertIsNone(asyncio.run(archive.get_source(str(UUID(int=12345)))))

    def test_economic_original_scan_get_and_terminal_readback_are_exact(self):
        archive = self.open()
        entries = asyncio.run(archive.scan())
        self.assertEqual([entry.wire for entry in entries], [row[3] for row in self.fixture.rows if row[0] == "entries"])
        original = asyncio.run(archive.get(entries[-1].to_dict()["command_id"]))
        self.assertEqual(original.wire, entries[-1].wire)
        self.assertEqual(archive.audit_snapshot()["terminal_gets"], 1)
        self.assertEqual(asyncio.run(archive.scan(after_sequence=2)), [])

    def test_no_sql_files_provider_or_native_mutations_are_possible(self):
        before = {item.name: digest(item.read_bytes()) for item in self.fixture.directory.iterdir()}
        archive = self.open()
        with self.assertRaises(sqlite3.DatabaseError):
            archive._db.execute("DELETE FROM original_rows")
        methods = ("append", "control", "begin_close", "prepare_terminal", "apply_terminal",
                   "admit_source", "seal_sources", "put_artifact")
        for name in methods:
            with self.subTest(method=name), self.assertRaises(self.adapter.Refused) as caught:
                asyncio.run(getattr(archive, name)("sentinel-private-value"))
            self.assertEqual(caught.exception.reason, "mutation_forbidden")
        with self.assertRaises(self.adapter.Refused) as caught:
            archive.provider_forbidden()
        self.assertEqual(caught.exception.reason, "provider_forbidden")
        self.assertEqual(archive.audit_snapshot()["mutation_attempts"], len(methods))
        self.assertEqual(archive.audit_snapshot()["provider_attempts"], 1)
        self.assertEqual(before, {item.name: digest(item.read_bytes()) for item in self.fixture.directory.iterdir()})

    def test_independent_byte_page_and_time_budgets_refuse_without_padding(self):
        archive = self.open()
        for attribute, value, reason in (("MAX_INPUT", archive.wire_bytes + archive.metadata_bytes, "read_budget"),
                                         ("MAX_PAGES", archive.pages, "read_budget")):
            with self.subTest(bound=attribute), patch.object(self.adapter, attribute, value):
                with self.assertRaises(self.adapter.Refused) as caught:
                    asyncio.run(archive.head())
                self.assertEqual(caught.exception.reason, reason)
            # An over-budget attempt is retained and may not silently restart.
            self.assertGreater(archive.pages, 0)
        with patch.object(self.adapter.time, "monotonic", return_value=archive.started + 901):
            with self.assertRaises(self.adapter.Refused) as caught:
                archive.check()
            self.assertEqual(caught.exception.reason, "read_deadline")

    def test_exact_budget_equality_passes_and_one_more_byte_fails(self):
        archive = self.open()
        current = archive.wire_bytes + archive.metadata_bytes
        with patch.object(self.adapter, "MAX_INPUT", current):
            archive.check()
            with self.assertRaises(self.adapter.Refused) as caught:
                archive._charge("synthetic-read", wire=1)
            self.assertEqual(caught.exception.reason, "read_budget")
            self.assertEqual(archive.wire_bytes + archive.metadata_bytes, current + 1)

    def test_external_manifest_and_payload_seals_cannot_be_recomputed_implicitly(self):
        self.fixture.write("rescue.bin", b"tampered")
        self.fixture.directory.chmod(0o555)
        self.refused_open("payload_seal")

    def test_duplicate_keys_private_fields_and_manifest_paths_refuse(self):
        raw = b'{"format":"x","format":"y","files":{}}'
        self.fixture.write("INPUT-MANIFEST.json", raw)
        self.fixture.manifest_sha256 = digest(raw)
        self.fixture.directory.chmod(0o555)
        self.refused_open("json_duplicate")
        for forbidden in ("../outside", "/absolute", "environment"):
            with self.subTest(field=forbidden):
                manifest = {"format": "dashboard-paper18-recovery-input-manifest-v1",
                            "files": {forbidden: {"bytes": 1, "sha256": "0" * 64}}}
                self.fixture.seal(manifest=manifest)
                self.refused_open("manifest_files")

    def test_descriptor_extra_private_fields_or_renewed_authority_refuse(self):
        self.fixture.descriptor["environment"] = {"key": "must-not-be-returned"}
        self.rewrite_descriptor()
        self.refused_open("descriptor_schema")
        del self.fixture.descriptor["environment"]
        self.fixture.descriptor["native_head"]["expires_at_us"] = 2_000_000_000_000_000
        self.rewrite_descriptor()
        self.refused_open("head_profile")

    def test_substituted_start_control_or_stop_request_id_refuses(self):
        for action, request in (("start", self.fixture.descriptor["closing"]["request_id"]),
                                ("stop", str(UUID(int=1234)))):
            with self.subTest(action=action, request=request):
                self.fixture.descriptor["latest_control"].update(action=action, request_id=request)
                self.rewrite_descriptor()
                self.refused_open("control_action")

    def test_extra_missing_writable_symlink_and_hardlink_inputs_refuse(self):
        self.fixture.write("extra.txt", b"no")
        self.fixture.directory.chmod(0o555)
        self.refused_open("input_inventory")
        self.fixture.unlock(); (self.fixture.directory / "extra.txt").unlink()
        target = self.fixture.directory / "rescue.bin"
        target.chmod(0o644); self.fixture.directory.chmod(0o555)
        self.refused_open("file_metadata")
        target.chmod(0o444)
        outside = Path(self.temporary.name) / "outside.bin"
        outside.write_bytes(target.read_bytes()); outside.chmod(0o444)
        self.fixture.unlock(); target.unlink(); target.symlink_to(outside)
        self.fixture.directory.chmod(0o555)
        self.refused_open("file_path")
        self.fixture.unlock(); target.unlink(); os.link(outside, target)
        self.fixture.directory.chmod(0o555)
        self.refused_open("file_metadata")
        self.fixture.unlock(); target.unlink(); self.fixture.directory.chmod(0o555)
        self.refused_open("input_inventory")

    def test_disabling_inventory_verification_is_not_a_test_or_cli_escape(self):
        for value in (False, None, 1):
            with self.subTest(value=value):
                self.refused_open("inventory_verification_required", verify_inventory=value)

    def test_default_profile_cannot_accept_a_caller_chosen_small_archive(self):
        actual_profile = load_public("adapter").PUBLIC_PROFILE
        with patch.object(self.adapter, "PUBLIC_PROFILE", actual_profile):
            self.refused_open("head_profile")

    def test_duplicate_identity_or_private_curated_metadata_refuses(self):
        self.fixture.rows[0][2]["environment"] = {"private": "not-permitted"}
        self.fixture.database(); self.fixture.seal()
        self.refused_open("metadata_schema")
        del self.fixture.rows[0][2]["environment"]
        self.fixture.rows[1][2]["packet_id"] = self.fixture.rows[0][2]["packet_id"]
        self.fixture.rows[1][2]["metadata_sha256"] = digest(":".join(
            str(self.fixture.rows[1][2][key]) for key in CORE["sources"]).encode())
        self.fixture.profile["inventory"] = inventory(self.fixture.rows)
        self.fixture.descriptor["inventory"] = inventory(self.fixture.rows)
        self.fixture.database(); self.rewrite_descriptor()
        self.refused_open("duplicate_original_identity")

    def test_wire_read_hash_is_checked_independently_of_metadata_inventory(self):
        category, sequence, meta, wire = self.fixture.rows[0]
        changed = bytes([wire[0] ^ 1]) + wire[1:]
        self.fixture.rows[0] = (category, sequence, meta, changed)
        self.fixture.database(); self.fixture.seal()
        archive = self.open()
        with self.assertRaises(self.adapter.Refused) as caught:
            asyncio.run(archive.source_inventory())
        self.assertEqual(caught.exception.reason, "read_wire_digest")

    def test_extra_sql_table_is_not_an_allowed_readonly_schema(self):
        self.fixture.unlock()
        target = self.fixture.directory / "originals.sqlite3"
        target.chmod(0o600)
        with sqlite3.connect(target) as connection:
            connection.execute("CREATE TABLE environment(secret TEXT)")
        target.chmod(0o444); self.fixture.seal()
        self.refused_open("sqlite_tables")

    def test_entry_cursor_gaps_are_rejected_even_with_recomputed_inventory(self):
        # Remove entry1 while retaining its authentic terminal successor.  A
        # matching row root cannot turn an incomplete economic prefix complete.
        self.fixture.rows = [row for row in self.fixture.rows
                             if not (row[0] == "entries" and row[1] == 1)]
        self.fixture.profile["inventory"] = inventory(self.fixture.rows)
        self.fixture.descriptor["inventory"] = inventory(self.fixture.rows)
        self.fixture.database(); self.rewrite_descriptor()
        self.refused_open("economic_sequence_gap")


class OperatorTests(SyntheticBoundary):
    def setUp(self):
        super().setUp()
        self.operator = load_public("resource_operator")
        self.token = "synthetic-token"
        self.cid = "a" * 64

    def test_uncertain_create_empty_or_ambiguous_inventory_never_dispatches(self):
        for output in (b"", (self.cid + "\n" + "b" * 64).encode()):
            with self.subTest(candidates=len(output.split())):
                calls = []
                def call(args, **unused):
                    calls.append(args)
                    self.assertEqual(args[0], "ps")
                    return subprocess.CompletedProcess(args, 0, output, b"")
                if output:
                    with self.assertRaisesRegex(RuntimeError, "uncertain_create_inventory_refused"):
                        self.operator.resolve_uncertain_create(call, self.token)
                else:
                    self.assertIsNone(self.operator.resolve_uncertain_create(call, self.token))
                self.assertEqual(len(calls), 1)

    def test_unique_uncertain_create_requires_both_exact_image_and_label(self):
        for image, token in ((self.operator.IMAGE, self.token), ("other-image", self.token),
                             (self.operator.IMAGE, "other-token")):
            with self.subTest(image=image, label=token):
                calls = []
                def call(args, **unused):
                    calls.append(args)
                    if args[0] == "ps":
                        return subprocess.CompletedProcess(args, 0, self.cid.encode(), b"")
                    self.assertEqual(args[:2], ["inspect", self.cid])
                    return subprocess.CompletedProcess(args, 0, encode({"token": token, "image": image}), b"")
                if (image, token) == (self.operator.IMAGE, self.token):
                    self.assertEqual(self.operator.resolve_uncertain_create(call, self.token), self.cid)
                else:
                    with self.assertRaisesRegex(RuntimeError, "container_owner_mismatch"):
                        self.operator.resolve_uncertain_create(call, self.token)
                self.assertEqual([args[0] for args in calls], ["ps", "inspect"])

    def test_cleanup_only_stops_and_removes_the_verified_exact_container(self):
        calls = []; state_reads = 0
        def call(args, **unused):
            nonlocal state_reads
            calls.append(args)
            if args[0] == "inspect" and len(args) == 2:
                return subprocess.CompletedProcess(args, 1, b"", b"No such container")
            if args[0] == "inspect" and "json .State" in args[-1]:
                state_reads += 1
                state = {"Running": state_reads == 1, "ExitCode": 0, "OOMKilled": False}
                return subprocess.CompletedProcess(args, 0, encode(state), b"")
            if args[0] == "inspect":
                return subprocess.CompletedProcess(args, 0,
                    encode({"token": self.token, "image": self.operator.IMAGE}), b"")
            self.assertIn(args[0], ("stop", "rm", "ps"))
            if args[0] != "ps":
                self.assertEqual(args[-1], self.cid)
            return subprocess.CompletedProcess(args, 0, b"", b"")
        result = self.operator.cleanup(call, self.cid, self.token)
        self.assertTrue(result["owned_label_verified"] and result["inspect_absence"]
                        and result["label_inventory_empty"])
        self.assertEqual(result["removed_exact_id"], self.cid)
        self.assertEqual(sum(args[0] == "rm" for args in calls), 1)
        self.assertEqual(sum(args[0] == "stop" for args in calls), 1)


if __name__ == "__main__":
    unittest.main()
