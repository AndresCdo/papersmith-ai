"""`proposal-deliberation` and `experimental-deliberation` are a core plus slices.

Each skill's `SKILL.md` used to be one file over the 50 KB that Pi and
OpenCode read in one call (59 KB and 70 KB), so an agent told to "load and
follow" it never saw its last part, which is where the publish recipe sat.
Each core now keeps the deliberation flow and its gates, and the largest
per-operation sections live under that skill's own `references/`, each named
by a `Section reference:` line where it stood. Each agent bound to one of
these skills names the slices it applies.

These tests hold that shape: every reference a reader is sent to exists,
every reference file is reachable from its core, every file fits in one
read, and no bound agent is told to load the whole skill.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_text import (  # noqa: E402  (path set above)
    SECTION_REFERENCE_RE, section_references, skill_text)

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
AGENTS = ROOT / ".claude" / "agents"

#: The one-read cap of Pi's and OpenCode's file reader.
SINGLE_READ_CAP = 50 * 1024

#: Each split skill and the agents bound to it by their `Skill:` line.
BOUND_AGENTS = {
    "proposal-deliberation": ("deliberation-publish",),
    "experimental-deliberation": ("experimental-publish", "experimental-validation"),
}

#: The slices each bound agent applies, and so names.
AGENT_SLICES = {
    "deliberation-publish": {"publishing-the-successor.md"},
    "experimental-publish": {"applying-an-approved-change.md", "canonical-form.md"},
    "experimental-validation": {"canonical-form.md"},
}


def reference_path_re(skill: str) -> re.Pattern[str]:
    """A path into `skill`'s `references/`, written relative to the skill
    (`references/x.md`) or from the repository (`skills/<skill>/...`,
    `.claude/skills/<skill>/...`). Another skill's `references/` does not
    match."""
    return re.compile(
        r"(?:(?<=[\s`(\"'])|^)(?:(?:\.claude/)?skills/" + re.escape(skill) + r"/)?"
        r"references/([a-z0-9-]+\.md)", re.MULTILINE)


def agent_section_line_re(skill: str) -> re.Pattern[str]:
    """The agent's own line naming one slice of `skill` it reads."""
    return re.compile(
        r"^Section reference: `\.claude/skills/" + re.escape(skill) + r"/references/"
        r"(?P<name>[a-z0-9-]+\.md)`\. Read it [^\n]+$", re.MULTILINE)


def agent_body(name: str) -> str:
    return (AGENTS / f"{name}.md").read_text(encoding="utf-8").split("---\n", 2)[2]


class ReferencesExistTests(unittest.TestCase):

    def test_every_reference_the_core_names_exists(self) -> None:
        for skill in BOUND_AGENTS:
            core = SKILLS / skill / "SKILL.md"
            named = reference_path_re(skill).findall(core.read_text(encoding="utf-8"))
            with self.subTest(skill=skill):
                self.assertTrue(named, f"{skill}'s core names no reference")
                for name in sorted(set(named)):
                    self.assertTrue((core.parent / "references" / name).is_file(),
                                    f"{skill}/SKILL.md names references/{name}, which does not exist")

    def test_every_section_reference_line_names_a_file(self) -> None:
        for skill in BOUND_AGENTS:
            lines = section_references(SKILLS / skill / "SKILL.md")
            with self.subTest(skill=skill):
                self.assertTrue(lines, f"{skill}'s core carries no `Section reference:` line")
                for path in lines:
                    self.assertTrue(path.is_file(), path)

    def test_every_reference_file_is_reachable_from_the_core(self) -> None:
        """Named by the core itself, or by a slice the core expands into."""
        for skill in BOUND_AGENTS:
            references = SKILLS / skill / "references"
            core = SKILLS / skill / "SKILL.md"
            named = set(reference_path_re(skill).findall(
                core.read_text(encoding="utf-8") + "\n" + skill_text(core)))
            # A slice links its sibling references relative to its own folder.
            for slice_path in section_references(core):
                named.update(re.findall(r"\]\(([a-z0-9-]+\.md)",
                                        slice_path.read_text(encoding="utf-8")))
            files = sorted(path.name for path in references.glob("*.md"))
            with self.subTest(skill=skill):
                self.assertTrue(files, f"{skill}/references/ holds no Markdown file")
                self.assertEqual([name for name in files if name not in named], [],
                                 f"these {skill} reference files are reachable from no line of the core")

    def test_every_reference_an_agent_names_exists(self) -> None:
        for skill, agents in BOUND_AGENTS.items():
            for agent in agents:
                named = reference_path_re(skill).findall(agent_body(agent))
                with self.subTest(agent=agent):
                    self.assertEqual(set(named), AGENT_SLICES[agent])
                    for name in sorted(set(named)):
                        self.assertTrue((SKILLS / skill / "references" / name).is_file(),
                                        f"{agent} names references/{name}, which does not exist")


class SingleReadTests(unittest.TestCase):

    def test_every_skill_file_fits_in_one_read(self) -> None:
        for skill in BOUND_AGENTS:
            for path in sorted((SKILLS / skill).rglob("*.md")):
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertLessEqual(path.stat().st_size, SINGLE_READ_CAP)


class AgentsReadSlicesTests(unittest.TestCase):

    def test_no_bound_agent_is_told_to_load_the_whole_skill(self) -> None:
        for agents in BOUND_AGENTS.values():
            for agent in agents:
                with self.subTest(agent=agent):
                    flat = " ".join(agent_body(agent).split())
                    self.assertNotIn("load it and follow it", flat.lower())

    def test_the_skill_line_comes_first_and_the_slices_after_it(self) -> None:
        for skill, agents in BOUND_AGENTS.items():
            for agent in agents:
                body = agent_body(agent)
                with self.subTest(agent=agent):
                    first = re.search(r"^Skill: (.*)$", body, re.MULTILINE)
                    self.assertIsNotNone(first, f"{agent} has no `Skill:` line")
                    self.assertTrue(first.group(1).startswith(
                        f"`.claude/skills/{skill}/SKILL.md`"), first.group(0))
                    self.assertEqual(re.findall(r"skills/([\w-]+)/SKILL\.md", body)[0], skill)
                    lines = list(agent_section_line_re(skill).finditer(body))
                    self.assertEqual({line["name"] for line in lines}, AGENT_SLICES[agent])
                    for line in lines:
                        self.assertLess(first.start(), line.start(),
                                        f"{agent}: a slice line comes before the `Skill:` line")


class SectionReferenceExpansionTests(unittest.TestCase):

    def test_a_section_reference_line_is_the_only_pointer_form(self) -> None:
        for skill in BOUND_AGENTS:
            core = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            loose = [line for line in core.splitlines()
                     if line.startswith("Section reference:")
                     and not SECTION_REFERENCE_RE.fullmatch(line)]
            with self.subTest(skill=skill):
                self.assertEqual(loose, [])

    def test_every_slice_appears_once_verbatim_in_the_expanded_skill(self) -> None:
        for skill in BOUND_AGENTS:
            core = SKILLS / skill / "SKILL.md"
            expanded = skill_text(core)
            for path in section_references(core):
                with self.subTest(skill=skill, reference=path.name):
                    body = path.read_text(encoding="utf-8").rstrip("\n")
                    self.assertEqual(expanded.count(body), 1)

    def test_the_core_keeps_the_flow_and_its_delegations(self) -> None:
        """The delegation map stays in the core, raw: the orchestrator reads
        it before it can know which slice to open."""
        for skill, agents in BOUND_AGENTS.items():
            core = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=skill):
                self.assertIn("## The objective flow", core)
                self.assertIn("Measure this before delegating", core)
                for agent in agents:
                    self.assertIn(f"delegates to the `{agent}` agent", core)


if __name__ == "__main__":
    unittest.main()
