"""Every skill file an agent loads fits one read of every harness.

Pi and OpenCode return at most 50 KB per read call and Claude Code about 25k
tokens, so a `SKILL.md` or a Markdown reference larger than that is read in
part unless the agent pages through it, and the rules past the cut are never
seen. Splitting a skill into a core and `references/` slices keeps each file
inside one read; this pins the budget for every shipped skill.
"""
from __future__ import annotations

import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
#: The smaller of Pi's and OpenCode's single-read caps (50 KB / 50 KiB).
READ_BUDGET = 50 * 1024


def _skill_files() -> list[Path]:
    return sorted([*SKILLS.glob("*/SKILL.md"), *SKILLS.glob("*/references/*.md")])


class SkillReadBudgetTests(unittest.TestCase):
    def test_there_are_files_to_measure(self) -> None:
        self.assertGreater(len(_skill_files()), 30)

    def test_every_skill_file_fits_one_read(self) -> None:
        over = [(path.relative_to(SKILLS).as_posix(), path.stat().st_size)
                for path in _skill_files() if path.stat().st_size > READ_BUDGET]
        self.assertEqual(over, [], f"a skill file exceeds the {READ_BUDGET}-byte "
                                   f"single-read budget; split it into references/: {over}")


if __name__ == "__main__":
    unittest.main()
