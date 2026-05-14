import tempfile
import unittest
from pathlib import Path

from promptdiff import diff, store

OLD = "You must answer with a JSON object only.\nKeep the tone neutral.\n"
NEW = "Prefer a JSON object when the answer is short.\nKeep the tone neutral.\n"


class CompareTest(unittest.TestCase):
    def test_removed_and_added(self):
        report = diff.compare(OLD, NEW)
        self.assertEqual(len(report.removed), 1)
        self.assertEqual(len(report.added), 1)

    def test_constraint_flagged(self):
        report = diff.compare(OLD, NEW)
        self.assertEqual(len(report.dropped_constraints), 1)

    def test_bullet_and_case_ignored(self):
        report = diff.compare("- MUST reply in JSON.\n", "* must reply in json\n")
        self.assertFalse(report.changed)

    def test_identical_text(self):
        report = diff.compare(OLD, OLD)
        self.assertFalse(report.changed)
        self.assertEqual(report.to_dict()["dropped_constraints"], [])


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = store.connect(Path(self.tmp.name) / "runs.db")
        store.init_db(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_save_is_idempotent(self):
        first = store.save_revision(self.conn, "agent", OLD)
        second = store.save_revision(self.conn, "agent", OLD)
        self.assertEqual(first, second)

    def test_latest_revision(self):
        store.save_revision(self.conn, "agent", OLD)
        row = store.latest_revision(self.conn, "agent")
        self.assertEqual(row["body"], OLD)

    def test_comparison_history(self):
        base = store.save_revision(self.conn, "agent", OLD)
        head = store.save_revision(self.conn, "agent", NEW)
        store.record_comparison(self.conn, base, head, diff.compare(OLD, NEW))
        rows = store.history(self.conn)
        self.assertEqual(rows[0]["dropped"], 1)
