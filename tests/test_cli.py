import tempfile
import unittest
from pathlib import Path

from promptdiff import cli

OLD = "You must answer with a JSON object only.\n"
NEW = "Answer with a JSON object when it is short.\n"


class DiffExitCodeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, body):
        path = self.dir / name
        path.write_text(body, encoding="utf-8")
        return str(path)

    def test_identical_returns_zero(self):
        path = self._write("a.md", OLD)
        self.assertEqual(cli.main(["diff", path, path]), 0)

    def test_changed_returns_one(self):
        old = self._write("a.md", OLD)
        new = self._write("b.md", "Keep the tone neutral.\n")
        self.assertEqual(cli.main(["diff", old, new]), 2)

    def test_dropped_constraint_returns_two(self):
        old = self._write("a.md", OLD)
        new = self._write("b.md", NEW)
        self.assertEqual(cli.main(["diff", old, new]), 2)
