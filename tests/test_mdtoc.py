"""Tests for mdtoc. Run with: python -m unittest discover -s tests"""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mdtoc  # noqa: E402


class SlugifyTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(mdtoc.slugify("Getting Started"), "getting-started")

    def test_punctuation_removed(self):
        self.assertEqual(mdtoc.slugify("What's new? (v2.0)"), "whats-new-v20")

    def test_inline_markup_stripped(self):
        self.assertEqual(mdtoc.slugify("Use `mdtoc` with **care**"), "use-mdtoc-with-care")

    def test_unicode_kept(self):
        self.assertEqual(mdtoc.slugify("Café Menü"), "café-menü")


class ParseTests(unittest.TestCase):
    def test_levels_and_order(self):
        md = "# Title\n## A\n### A1\n## B\n"
        hs = mdtoc.parse_headings(md, 1, 6)
        self.assertEqual([(h.level, h.text) for h in hs], [(1, "Title"), (2, "A"), (3, "A1"), (2, "B")])

    def test_code_fences_ignored(self):
        md = "## Real\n```bash\n# not a heading\n```\n~~~\n## also not\n~~~\n## After\n"
        self.assertEqual([h.text for h in mdtoc.parse_headings(md)], ["Real", "After"])

    def test_duplicate_anchors_numbered(self):
        md = "## Usage\n## Usage\n## Usage\n"
        self.assertEqual([h.anchor for h in mdtoc.parse_headings(md)], ["usage", "usage-1", "usage-2"])

    def test_setext_headings(self):
        md = "Title\n=====\n\nSection\n-------\n"
        hs = mdtoc.parse_headings(md, 1, 6)
        self.assertEqual([(h.level, h.text) for h in hs], [(1, "Title"), (2, "Section")])

    def test_closing_hashes_trimmed(self):
        self.assertEqual(mdtoc.parse_headings("## Closed ##\n")[0].text, "Closed")

    def test_level_filter(self):
        md = "# T\n## A\n### B\n#### C\n"
        self.assertEqual([h.text for h in mdtoc.parse_headings(md, 2, 3)], ["A", "B"])

    def test_existing_toc_block_skipped(self):
        md = "<!-- toc -->\n## Fake\n<!-- tocstop -->\n## Real\n"
        self.assertEqual([h.text for h in mdtoc.parse_headings(md)], ["Real"])


class RenderTests(unittest.TestCase):
    def test_nesting_relative_to_shallowest(self):
        hs = mdtoc.parse_headings("## A\n### B\n## C\n")
        self.assertEqual(mdtoc.render_toc(hs), "- [A](#a)\n  - [B](#b)\n- [C](#c)")

    def test_empty(self):
        self.assertEqual(mdtoc.render_toc([]), "")


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "doc.md"
        self.path.write_text("# Doc\n\n<!-- toc -->\n<!-- tocstop -->\n\n## One\n### Sub\n## Two\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mdtoc.main([str(self.path), *args])
        return code, out.getvalue(), err.getvalue()

    def test_print(self):
        code, out, _ = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("- [One](#one)\n  - [Sub](#sub)\n- [Two](#two)", out)

    def test_check_then_write_then_check(self):
        self.assertEqual(self.run_cli("--check")[0], 1)
        self.assertEqual(self.run_cli("--write")[0], 0)
        self.assertIn("- [Two](#two)", self.path.read_text(encoding="utf-8"))
        self.assertEqual(self.run_cli("--check")[0], 0)

    def test_write_is_idempotent(self):
        self.run_cli("--write")
        first = self.path.read_text(encoding="utf-8")
        self.run_cli("--write")
        self.assertEqual(first, self.path.read_text(encoding="utf-8"))

    def test_missing_markers(self):
        self.path.write_text("## Only\n", encoding="utf-8")
        code, _, err = self.run_cli("--write")
        self.assertEqual(code, 2)
        self.assertIn("markers not found", err)

    def test_bad_levels(self):
        self.assertEqual(self.run_cli("--min", "4", "--max", "2")[0], 2)


if __name__ == "__main__":
    unittest.main()
