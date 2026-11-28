"""`proposal-implementation` is a core plus slices, and every agent reads only its slices.

The skill used to be one 267 KB `SKILL.md` and one 177 KB
`references/usage.md`. Pi and OpenCode read at most 50 KB in one read, so the
doctrine its three agents were told to "load and follow" was, past its first
fifth, doctrine they never saw. The core (`SKILL.md`) now keeps what the
orchestrator needs on every call and names every moved range with one
`Section reference:` line where the range stood; the worked invocations are
split into several `usage*.md` slices the core names in order; and each agent
names the slices it applies.

These tests hold that shape: every reference a reader is sent to exists,
every reference file is reachable from the core, every file fits in one read,
and no agent is told to load the whole skill again.
"""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_text import (  # noqa: E402  (path set above)
    SECTION_REFERENCE_RE, section_references, skill_text, stage_references)

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "proposal-implementation"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"
AGENTS = ROOT / ".claude" / "agents"

#: The one-read cap of Pi's and OpenCode's file reader.
SINGLE_READ_CAP = 50 * 1024

#: Every agent `proposal-implementation` delegates a stretch to.
IMPLEMENTATION_AGENTS = ("implementation-build", "implementation-walk", "paper-replicator")

#: A path into this skill's `references/`, written relative to the skill
#: (`references/x.md`) or from the repository (`skills/proposal-implementation/...`,
#: `.claude/skills/proposal-implementation/...`).
REFERENCE_PATH_RE = re.compile(
    r"(?:(?<=[\s`(\"'])|^)(?:(?:\.claude/)?skills/proposal-implementation/)?"
    r"references/([a-z0-9-]+\.md)", re.MULTILINE)

#: The agent's own line naming each slice it reads.
AGENT_SECTION_LINE_RE = re.compile(
    r"^Section reference: `\.claude/skills/proposal-implementation/references/"
    r"(?P<name>[a-z0-9-]+\.md)`\. Read it [^\n]+\.$", re.MULTILINE)

#: The worked-invocation slices, named in order in the core's References.
USAGE_LINE_RE = re.compile(r"^- `references/(usage(?:-[a-z0-9-]+)?\.md)` — ", re.MULTILINE)


def core() -> str:
    return SKILL_MD.read_text(encoding="utf-8")


def agent_body(name: str) -> str:
    return (AGENTS / f"{name}.md").read_text(encoding="utf-8").split("---\n", 2)[2]


def map_row(agent: str) -> str:
    row = re.search(rf"^\| `{re.escape(agent)}` \|.*$", core(), re.MULTILINE)
    assert row, f"the slice map has no row for {agent}"
    return row.group(0)


class ReferencesExistTests(unittest.TestCase):

    def test_every_reference_the_core_names_exists(self) -> None:
        named = REFERENCE_PATH_RE.findall(core())
        self.assertTrue(named, "the core names no reference")
        for name in sorted(set(named)):
            with self.subTest(reference=name):
                self.assertTrue((REFERENCES / name).is_file(),
                                f"SKILL.md names references/{name}, which does not exist")

    def test_every_reference_an_agent_names_exists(self) -> None:
        for agent in IMPLEMENTATION_AGENTS:
            named = REFERENCE_PATH_RE.findall(agent_body(agent))
            with self.subTest(agent=agent):
                self.assertTrue(AGENT_SECTION_LINE_RE.findall(agent_body(agent)),
                                f"{agent} names no reference slice")
                for name in sorted(set(named)):
                    if "<" in name:
                        continue
                    self.assertTrue((REFERENCES / name).is_file(),
                                    f"{agent} names references/{name}, which does not exist")

    def test_every_reference_file_is_named_by_the_core(self) -> None:
        named = set(REFERENCE_PATH_RE.findall(core()))
        named.update(path.name for _, path in stage_references(SKILL_MD))
        files = sorted(path.name for path in REFERENCES.glob("*.md"))
        self.assertTrue(files, "references/ holds no Markdown file")
        self.assertEqual([name for name in files if name not in named], [],
                         "these reference files are reachable from no line of the core")

    def test_every_section_reference_line_names_a_file(self) -> None:
        lines = section_references(SKILL_MD)
        self.assertTrue(lines, "the core carries no `Section reference:` line")
        for path in lines:
            with self.subTest(reference=path.name):
                self.assertTrue(path.is_file(), path)

    def test_the_worked_invocations_are_named_in_order(self) -> None:
        """`usage.md` was one file; its slices are listed in the core in the
        order they read as one, starting with `usage.md` itself."""
        names = USAGE_LINE_RE.findall(core())
        self.assertGreater(len(names), 1, "the worked invocations are not split")
        self.assertEqual(names[0], "usage.md")
        self.assertEqual(len(names), len(set(names)))
        on_disk = sorted(path.name for path in REFERENCES.glob("usage*.md"))
        self.assertEqual(sorted(names), on_disk)


class ShippedTests(unittest.TestCase):

    def test_no_slice_is_ignored_by_git(self) -> None:
        """A slice `.gitignore` swallows never reaches a clone, and every
        pointer to it breaks there (`Target*.md` once matched a slice named
        `target-layout.md`)."""
        if not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        for path in sorted(REFERENCES.glob("*.md")):
            with self.subTest(reference=path.name):
                ignored = subprocess.run(
                    ["git", "-C", str(ROOT), "check-ignore", "-q", str(path)],
                    capture_output=True, check=False).returncode == 0
                self.assertFalse(ignored, f"{path.name} is ignored by git")


class SingleReadTests(unittest.TestCase):

    def test_every_markdown_file_fits_in_one_read(self) -> None:
        for path in sorted(SKILL_DIR.rglob("*.md")):
            with self.subTest(file=path.relative_to(SKILL_DIR).as_posix()):
                self.assertLessEqual(path.stat().st_size, SINGLE_READ_CAP)


class AgentsReadSlicesTests(unittest.TestCase):

    def test_no_agent_is_told_to_load_the_whole_skill(self) -> None:
        for agent in IMPLEMENTATION_AGENTS:
            with self.subTest(agent=agent):
                flat = " ".join(agent_body(agent).split()).lower()
                self.assertNotIn("load it and follow it", flat)

    def test_the_skill_line_still_comes_first(self) -> None:
        for agent in IMPLEMENTATION_AGENTS:
            body = agent_body(agent)
            with self.subTest(agent=agent):
                first = re.search(r"^Skill: (.*)$", body, re.MULTILINE)
                self.assertIsNotNone(first, f"{agent} has no `Skill:` line")
                self.assertTrue(first.group(1).startswith(
                    "`.claude/skills/proposal-implementation/SKILL.md`"), first.group(0))
                self.assertEqual(
                    re.findall(r"skills/([\w-]+)/SKILL\.md", body)[0], "proposal-implementation")
                slices = AGENT_SECTION_LINE_RE.search(body)
                self.assertIsNotNone(slices, f"{agent} names no `Section reference:` line")
                self.assertLess(first.start(), slices.start(),
                                f"{agent}: a slice line comes before the `Skill:` line")

    def test_the_core_maps_every_agent_to_the_slices_it_reads(self) -> None:
        for agent in IMPLEMENTATION_AGENTS:
            with self.subTest(agent=agent):
                mapped = set(re.findall(r"`references/([a-z0-9-]+\.md)`", map_row(agent)))
                read = set(AGENT_SECTION_LINE_RE.findall(agent_body(agent)))
                self.assertTrue(read)
                self.assertEqual(read, mapped)

    def test_the_delegation_rows_still_name_their_agent_and_precondition(self) -> None:
        for agent in IMPLEMENTATION_AGENTS:
            with self.subTest(agent=agent):
                row = re.search(rf"^\| \w+ \| this skill delegates to the `{re.escape(agent)}` "
                                r"agent \|.*$", core(), re.MULTILINE)
                self.assertIsNotNone(row, f"the core's delegation table has no row for {agent}")
        self.assertIn("| Measure this before delegating |", core())


class SectionReferenceExpansionTests(unittest.TestCase):

    def test_a_section_reference_line_is_the_only_pointer_form(self) -> None:
        loose = [line for line in core().splitlines()
                 if line.startswith("Section reference:")
                 and not SECTION_REFERENCE_RE.fullmatch(line)]
        self.assertEqual(loose, [])

    def test_every_slice_appears_once_verbatim_in_the_expanded_skill(self) -> None:
        expanded = skill_text(SKILL_MD)
        for path in section_references(SKILL_MD):
            with self.subTest(reference=path.name):
                body = path.read_text(encoding="utf-8").rstrip("\n")
                self.assertEqual(expanded.count(body), 1)

    def test_the_expanded_skill_keeps_the_stage_and_section_order(self) -> None:
        """The Command Roster, the Decision Gates and the stage sections still
        read in the order they stood in the single file."""
        expanded = skill_text(SKILL_MD)
        order = ["## Hard Rules", "## Decision Gates", "## Flow A — first pass",
                 "## How a gate is asked", "## Flow B — every later pass",
                 "### The remote-execution seam", "### The report contract",
                 "## Output Contract", "## Command Roster",
                 "### The rest of the surface", "## References"]
        positions = [expanded.index(heading) for heading in order]
        self.assertEqual(positions, sorted(positions))


if __name__ == "__main__":
    unittest.main()
