"""`experimental-implementation` and `skill-audit` are a core plus slices.

Both `SKILL.md` files had grown past the 50 KB one-read cap of Pi's and
OpenCode's file reader, and every agent bound to them was told to "load it and
follow it", so whatever sat past the cap was doctrine the agent never saw. Each
core now keeps its flow and gates and leaves one `Section reference:` line
where each moved range stood; `tests/skill_text.py` expands those lines, so
every pin reads the same text it read before the move.

These tests hold that shape: every reference a reader is sent to exists, every
reference file is reachable from its core, every file fits in one read, every
bound agent names the slices it reads instead of loading the whole skill, no
agent is sent to the slice that only records settled history, and the tables
`skill-audit`'s own CLI and recipes parse out of its `SKILL.md` at run time
stayed in that raw file.
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_text import (  # noqa: E402  (path set above)
    SECTION_REFERENCE_RE, STAGE_REFERENCE_RE, section_references, skill_text)

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
AGENTS = ROOT / ".claude" / "agents"

#: The one-read cap every skill file must fit (`tests/test_skill_read_budget.py`).
SINGLE_READ_CAP = 51_200

#: Each split skill, and the agents whose `Skill:` line binds them to it.
BOUND_AGENTS = {
    "experimental-implementation": (
        "experiments-build", "experiments-walk", "experiments-reviewer"),
    "skill-audit": ("audit-report",),
}

#: Slices that only record settled history, with nothing for an agent to do:
#: they stay reachable from the core and no agent is pointed at them.
HISTORY_ONLY = {
    "experimental-implementation": ("settled.md",),
    "skill-audit": (),
}

#: An agent's own line naming one slice of its bound skill.
AGENT_SECTION_LINE_RE = re.compile(
    r"^Section reference: `\.claude/skills/(?P<skill>[a-z0-9-]+)/references/"
    r"(?P<name>[a-z0-9-]+\.md)`\. Read it [^\n]+\.$", re.MULTILINE)


def core(skill: str) -> Path:
    return SKILLS / skill / "SKILL.md"


def named_references(skill: str) -> list[Path]:
    """Every reference a `Section reference:` or `Stage reference:` line of
    the core names, in order."""
    text = core(skill).read_text(encoding="utf-8")
    paths = [match["path"] for match in SECTION_REFERENCE_RE.finditer(text)]
    paths += [match["path"] for match in STAGE_REFERENCE_RE.finditer(text)]
    return [SKILLS / skill / path for path in paths]


def agent_body(agent: str) -> str:
    text = (AGENTS / f"{agent}.md").read_text(encoding="utf-8")
    return text.split("\n---\n", 1)[1]


class EverySliceIsReachableTests(unittest.TestCase):

    def test_each_split_core_names_at_least_one_section_reference(self):
        for skill in BOUND_AGENTS:
            with self.subTest(skill=skill):
                self.assertTrue(section_references(core(skill)),
                                f"{skill}/SKILL.md names no section reference")

    def test_every_named_reference_exists(self):
        for skill in BOUND_AGENTS:
            for path in named_references(skill):
                with self.subTest(skill=skill, reference=path.name):
                    self.assertTrue(path.is_file(), f"{path} does not exist")

    def test_every_reference_file_is_named_by_its_core(self):
        for skill in BOUND_AGENTS:
            text = core(skill).read_text(encoding="utf-8")
            for path in sorted((SKILLS / skill / "references").glob("*.md")):
                with self.subTest(skill=skill, reference=path.name):
                    self.assertIn(f"references/{path.name}", text,
                                  f"{skill}/SKILL.md never names {path.name}")

    def test_every_markdown_file_fits_one_read(self):
        for skill in BOUND_AGENTS:
            for path in sorted((SKILLS / skill).rglob("*.md")):
                with self.subTest(path=str(path.relative_to(ROOT))):
                    size = path.stat().st_size
                    self.assertLessEqual(
                        size, SINGLE_READ_CAP,
                        f"{path.relative_to(ROOT)} is {size} bytes")


class BoundAgentsReadOnlyTheirSlicesTests(unittest.TestCase):

    def test_the_bound_agents_are_the_ones_listed_here(self):
        for skill, expected in BOUND_AGENTS.items():
            with self.subTest(skill=skill):
                bound = sorted(
                    path.stem for path in AGENTS.glob("*.md")
                    if re.search(
                        rf"^Skill: `\.claude/skills/{skill}/SKILL\.md`",
                        path.read_text(encoding="utf-8"), re.MULTILINE))
                self.assertEqual(bound, sorted(expected))

    def test_the_skill_line_comes_first(self):
        for skill, agents in BOUND_AGENTS.items():
            for agent in agents:
                with self.subTest(agent=agent):
                    lines = [line for line in agent_body(agent).splitlines()
                             if line.strip() and not line.startswith("#")]
                    self.assertTrue(
                        lines[0].startswith(
                            f"Skill: `.claude/skills/{skill}/SKILL.md`."),
                        f"{agent}: first line is {lines[0]!r}")

    def test_no_bound_agent_is_told_to_load_the_whole_skill(self):
        for agents in BOUND_AGENTS.values():
            for agent in agents:
                with self.subTest(agent=agent):
                    self.assertNotIn("load it and follow it",
                                     agent_body(agent).lower())

    def test_every_slice_an_agent_names_exists_in_its_bound_skill(self):
        for skill, agents in BOUND_AGENTS.items():
            for agent in agents:
                body = agent_body(agent)
                with self.subTest(agent=agent):
                    self.assertTrue(AGENT_SECTION_LINE_RE.search(body)
                                    or "never load the whole skill" in body,
                                    f"{agent} names no slice")
                for match in AGENT_SECTION_LINE_RE.finditer(body):
                    with self.subTest(agent=agent, reference=match["name"]):
                        self.assertEqual(match["skill"], skill)
                        self.assertTrue(
                            (SKILLS / skill / "references" / match["name"])
                            .is_file(), match.group(0))

    def test_no_agent_is_sent_to_a_history_only_slice(self):
        for skill, names in HISTORY_ONLY.items():
            for name in names:
                with self.subTest(skill=skill, reference=name):
                    self.assertTrue(
                        (SKILLS / skill / "references" / name).is_file())
                    for path in sorted(AGENTS.glob("*.md")):
                        self.assertNotIn(
                            f"{skill}/references/{name}",
                            path.read_text(encoding="utf-8"), path.name)


class SkillAuditRuntimeTablesStayInTheCoreTests(unittest.TestCase):
    """`skill-audit`'s CLI reads its moves and stages tables out of its own
    raw `SKILL.md`, and its self-probe recipes read their declared tables and
    extraction anchors out of that same raw file; none of them expands a
    `Section reference:` line, so none of those may move."""

    SKILL_DIR = SKILLS / "skill-audit"

    def raw(self) -> str:
        return (self.SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")

    def test_the_tables_the_cli_parses_at_run_time_stay_in_the_core(self):
        source = (self.SKILL_DIR / "scripts" / "audit_cli.py").read_text(
            encoding="utf-8")
        headers = re.findall(
            r'^(?:MOVES|STAGES)_TABLE_HEADER = "([^"]+)"$', source,
            re.MULTILINE)
        self.assertEqual(len(headers), 2, headers)
        for header in headers:
            with self.subTest(header=header):
                self.assertIn(header + "\n", self.raw())

    def test_what_each_self_recipe_reads_from_skill_md_did_not_move(self):
        """A recipe's table or anchor that the expanded text holds is in the
        raw core too: whatever a self-probe found before the split, it finds
        in the same file now (and what it did not find, it still does not)."""
        raw, expanded = self.raw(), skill_text(self.SKILL_DIR / "SKILL.md")
        checked = 0
        for recipe in sorted(
                (self.SKILL_DIR / "references" / "probes").glob(
                    "skill-audit.*.json")):
            spec = json.loads(recipe.read_text(encoding="utf-8"))
            sites = [spec.get("declared", {})] + spec.get("doctrineSites", [])
            for site in sites:
                if site.get("path") == "SKILL.md" and site.get("table"):
                    checked += 1
                    needle = site["table"] + "\n"
                    with self.subTest(recipe=recipe.name, table=site["table"]):
                        self.assertEqual(needle in raw, needle in expanded)
            for state in spec.get("states", []):
                site = state.get("site", {})
                if site.get("path") == "SKILL.md" and state.get("extract"):
                    checked += 1
                    pattern = re.compile(state["extract"])
                    with self.subTest(recipe=recipe.name, state=state["name"]):
                        self.assertIn(state["name"], raw)
                        self.assertEqual(
                            [m.group(0) for m in pattern.finditer(raw)],
                            [m.group(0) for m in pattern.finditer(expanded)])
        self.assertGreaterEqual(checked, 4, "no recipe site was checked")

    def test_the_tables_the_self_recipes_parse_are_in_the_core(self):
        for header in ("| Path | Holds |", "| Subcommand | Derives | Emits |"):
            with self.subTest(header=header):
                self.assertIn(header + "\n", self.raw())

if __name__ == "__main__":
    unittest.main()


class SplitIntegrityRegressionTests(unittest.TestCase):
    """Two failure modes a split can introduce that the size and naming checks
    above cannot see (stage C verifier probes)."""

    ROOT = Path(__file__).resolve().parents[1]
    LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")

    def test_every_probe_recipe_heading_is_in_its_site_file(self) -> None:
        """skill-audit's CLI reads each recipe's doctrine site raw; a heading
        moved into a reference leaves the roster's doctrine side empty, and
        the probe still exits 0."""
        recipes = sorted((self.ROOT / "skills/skill-audit/references/probes").glob("*.json"))
        self.assertTrue(recipes)
        for recipe in recipes:
            spec = json.loads(recipe.read_text(encoding="utf-8"))
            subject = spec.get("subject")
            for site in spec.get("doctrineSites", []):
                heading = site.get("headingVerbatim")
                if not heading:
                    continue
                with self.subTest(recipe=recipe.name, site=site["path"]):
                    candidates = [self.ROOT / "skills" / name / site["path"]
                                  for name in ([Path(subject).name] if subject else [])]
                    candidates += list((self.ROOT / "skills").glob(f"*/{site['path']}"))
                    holders = [path for path in candidates if path.is_file()
                               and heading in path.read_text(encoding="utf-8").splitlines()]
                    self.assertTrue(holders, f"{recipe.name}: no {site['path']} holds {heading!r}")

    def test_every_relative_link_in_a_reference_resolves(self) -> None:
        """A link written relative to SKILL.md breaks when its text moves into
        `references/`; it must resolve from the reference's own folder."""
        broken = []
        for path in sorted((self.ROOT / "skills").glob("*/references/*.md")):
            in_fence = False
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.lstrip().startswith("```"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                for target in self.LINK_RE.findall(line):
                    if "://" in target or target.startswith("mailto:"):
                        continue
                    if not (path.parent / target).exists():
                        broken.append(f"{path.relative_to(self.ROOT)}:{number} -> {target}")
        self.assertEqual(broken, [])
