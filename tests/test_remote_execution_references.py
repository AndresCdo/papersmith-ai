"""`remote-execution` is a core plus slices, and every slice fits one read.

The skill used to be one 186 KB `SKILL.md`. Pi and OpenCode read at most
50 KB in one read, so most of the doctrine an agent was told to load was
doctrine it never saw. The skill is now a core (`SKILL.md`: the objective
flow, the command roster, the refusal codes, the rehearsal and smoke gates
and the session-chain rule) plus one file per moved range under
`references/`, each named by a `Section reference:` line where the range
stood, so `skill_text` reads the core and its slices as the one text they
were before the split.

These tests hold that shape: every reference the core names exists, every
reference file is reachable from the core, and every Markdown file of the
skill fits in one read.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_text import (  # noqa: E402  (path set above)
    SECTION_REFERENCE_RE, section_references)

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "remote-execution"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"

#: The one-read budget every skill file is held to (`test_skill_read_budget`).
SINGLE_READ_BUDGET = 51_200

#: A path into this skill's `references/`, as the core writes it.
REFERENCE_PATH_RE = re.compile(r"`(references/[a-z0-9-]+\.md)`")


def core() -> str:
    return SKILL_MD.read_text(encoding="utf-8")


class ReferencesExistTests(unittest.TestCase):

    def test_every_reference_the_core_names_exists(self) -> None:
        named = REFERENCE_PATH_RE.findall(core())
        self.assertTrue(named, "the core names no reference")
        for name in sorted(set(named)):
            with self.subTest(reference=name):
                self.assertTrue((SKILL_DIR / name).is_file(),
                                f"SKILL.md names {name}, which does not exist")

    def test_every_reference_file_is_named_by_a_section_reference_line(self) -> None:
        named = {path.name for path in section_references(SKILL_MD)}
        files = sorted(path.name for path in REFERENCES.glob("*.md"))
        self.assertTrue(files, "references/ holds no Markdown file")
        self.assertEqual([name for name in files if name not in named], [],
                         "these reference files are reachable from no line of the core")

    def test_each_reference_is_named_by_exactly_one_line(self) -> None:
        """A second pointer to the same file would expand it twice."""
        names = [path.name for path in section_references(SKILL_MD)]
        self.assertTrue(names, "the core carries no `Section reference:` line")
        self.assertEqual(sorted(names), sorted(set(names)))

    def test_no_reference_points_onward(self) -> None:
        """`skill_text` expands the core's pointers only, so a pointer inside
        a reference would leave its range unread."""
        for path in sorted(REFERENCES.glob("*.md")):
            with self.subTest(reference=path.name):
                self.assertIsNone(SECTION_REFERENCE_RE.search(
                    path.read_text(encoding="utf-8")))


class SingleReadTests(unittest.TestCase):

    def test_every_markdown_file_of_the_skill_fits_in_one_read(self) -> None:
        files = sorted(SKILL_DIR.rglob("*.md"))
        self.assertIn(SKILL_MD, files)
        for path in files:
            with self.subTest(file=str(path.relative_to(SKILL_DIR))):
                self.assertLessEqual(path.stat().st_size, SINGLE_READ_BUDGET)


if __name__ == "__main__":
    unittest.main()
