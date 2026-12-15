"""The DOX (AGENTS.md files) stays true to the repository: every child in
an index exists, every module has a row, every child has its sections;
and `about` finds Tawjih's own documentation for the assistant."""

import re
import unittest
from pathlib import Path

from test_plus import Plus

import tawjihlib

HERE = Path(__file__).resolve().parent.parent          # tawjih-ai-0.04.0
TOP = HERE.parent                                       # Tawjih AI
IN_AI = (TOP / "VERSIONS.json").is_file() and (TOP / "AGENTS.md").is_file()
SECTIONS = ["Purpose", "Ownership", "Local Contracts", "Work Guidance",
            "Verification", "Child DOX Index"]


def index_links(f):
    """The children an AGENTS.md lists in its Child DOX Index."""
    text = f.read_text(encoding="utf-8")
    part = text.split("## Child DOX Index", 1)[-1]
    part = part.split("Intentionally unindexed", 1)[0]
    return [f.parent / m for m in re.findall(r"\]\(([^)]+AGENTS\.md)\)",
                                             part)]


@unittest.skipUnless(IN_AI, "not inside Tawjih AI's folder")
class TestDox(unittest.TestCase):
    def all_dox(self):
        seen, todo = [], [TOP / "AGENTS.md"]
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.append(f)
            for c in index_links(f):
                self.assertTrue(c.is_file(), "%s lists %s, which is not "
                                "there" % (f, c))
                if "a0lite" not in c.parts:      # theirs, read only
                    todo.append(c)
        return seen

    def test_index_children_exist_and_have_sections(self):
        files = self.all_dox()
        self.assertGreaterEqual(len(files), 5)
        for f in files[1:]:
            text = f.read_text(encoding="utf-8")
            for s in SECTIONS:
                self.assertIn("## " + s, text, "%s has no %s" % (f, s))

    def test_every_module_has_a_row(self):
        text = (HERE / "tawjihlib" / "AGENTS.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| `(\w+)` \|", text, re.M)
        self.assertEqual(rows, list(tawjihlib.MODULES))

    def test_frozen_and_claude(self):
        self.assertFalse((TOP / "tawjih-0.20.0" / "AGENTS.md").exists())
        self.assertIn("@AGENTS.md", (TOP / "CLAUDE.md").read_text(
            encoding="utf-8"))


class TestAbout(Plus):
    def test_about_finds_its_own_docs(self):
        out = self.cli("about", "standing rules propose accept")[1]
        self.assertIn("==", out)
        self.assertIn("propose", out)
        self.assertIn("README.md", self.cli("about")[1])

    def test_assistant_may_read_it(self):
        code, out = self.tool("about", "staged", profile="reader")
        self.assertEqual(code, 0, out)
        self.assertNotIn("external content", out)
