import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from wordfreq.cli import expand, main
from wordfreq.core import count_text, top_counts


class TokenizeTest(unittest.TestCase):
    def test_punctuation_splits_and_case_folds(self):
        tally = count_text("The cat, the hat. The end!")
        self.assertEqual(tally.counts["the"], 3)
        self.assertEqual(tally.tokens, 6)

    def test_internal_apostrophe_is_kept(self):
        tally = count_text("don't don't do")
        self.assertEqual(tally.counts["don't"], 2)

    def test_min_length_drops_short_tokens(self):
        tally = count_text("a bb ccc", min_length=2)
        self.assertEqual(sorted(tally.counts), ["bb", "ccc"])


class OrderingTest(unittest.TestCase):
    def test_ties_follow_first_appearance(self):
        rows = top_counts(count_text("beta alpha gamma"), 3)
        self.assertEqual([row.word for row in rows], ["beta", "alpha", "gamma"])

    def test_counts_outrank_appearance(self):
        rows = top_counts(count_text("a b b c c c"), 2)
        self.assertEqual([(r.word, r.count) for r in rows], [("c", 3), ("b", 2)])

    def test_zero_limit_returns_every_row(self):
        self.assertEqual(len(top_counts(count_text("one two three"), 0)), 3)

    def test_merge_keeps_earlier_file_position(self):
        tally = count_text("delta charlie")
        tally.merge(count_text("charlie bravo"))
        self.assertEqual([row.word for row in tally.rows()], ["charlie", "delta", "bravo"])


class MergeTest(unittest.TestCase):
    def test_merge_keeps_earlier_position(self):
        tally = count_text("red blue")
        tally.merge(count_text("blue green"))
        self.assertEqual([row.word for row in tally.rows()], ["blue", "red", "green"])
        self.assertEqual(tally.tokens, 4)
        self.assertEqual(tally.unique, 3)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_table_output(self):
        path = self.write("a.txt", "go go stop")
        code, out, _ = self.run_cli(str(path), "--top", "1", "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["     2  go"])

    def test_json_output(self):
        path = self.write("a.txt", "one two two")
        code, out, _ = self.run_cli(str(path), "--json", "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["rows"][0], {"word": "two", "count": 2})

    def test_glob_expands_in_sorted_order(self):
        self.write("b.txt", "beta")
        self.write("a.txt", "alpha")
        names = [path.name for path in expand([str(self.root / "*.txt")])]
        self.assertEqual(names, ["a.txt", "b.txt"])

    def test_glob_order_decides_ties(self):
        self.write("a.txt", "alpha")
        self.write("b.txt", "beta")
        code, out, _ = self.run_cli(str(self.root / "*.txt"), "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual([line.split()[-1] for line in out.splitlines()], ["alpha", "beta"])

    def test_min_length_applies_to_cli(self):
        path = self.write("a.txt", "a bb ccc")
        code, out, _ = self.run_cli(str(path), "--min-length", "2", "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual([line.split()[-1] for line in out.splitlines()], ["bb", "ccc"])

    def test_missing_file_exits_two(self):
        code, _, err = self.run_cli(str(self.root / "nope.txt"))
        self.assertEqual(code, 2)
        self.assertIn("nope.txt", err)

    def test_summary_counts_files(self):
        path = self.write("a.txt", "one two")
        code, _, err = self.run_cli(str(path))
        self.assertEqual(code, 0)
        self.assertIn("2 unique words, 2 tokens from 1 file(s)", err)

    def test_negative_top_is_rejected(self):
        path = self.write("a.txt", "x")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main([str(path), "--top", "-1"])
