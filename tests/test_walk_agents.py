"""The two walk agents read one shared procedure instead of carrying two copies.

`experiments-walk` and `implementation-walk` walk the same flow for two skills
and were ~90% identical; the copies drifted once (the rehearsal contradiction).
Their shared procedure now lives in one file both name. Each agent keeps its
frontmatter, its `Skill:` line first, its slice references, its per-skill
differences, and every block another test reads out of the agent's own bytes
(the role discipline, the estimate, the split and the session-chain rule).
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / ".claude" / "agents"

#: The shared procedure, as each agent names it (`.claude/skills/` is the
#: Claude Code spelling; other harnesses' projections rewrite it to `skills/`).
SHARED_REFERENCE = ".claude/skills/_core/implementation/walk-procedure.md"
SHARED = ROOT / "skills" / "_core" / "implementation" / "walk-procedure.md"

#: The one-read cap of Pi's and OpenCode's file reader
#: (`tests/test_skill_read_budget.py` covers SKILL.md and references/ only).
SINGLE_READ_CAP = 51_200

#: Each walk agent and the skill its `Skill:` line binds.
WALKS = {
    "experiments-walk": "experimental-implementation",
    "implementation-walk": "proposal-implementation",
}

#: Each agent's per-skill difference, which stays in the agent.
OWN_DIFFERENCES = {
    "experiments-walk": ("with `--record` into the experiments tree",
                         "`experimental-implementation`'s own arrival"),
    "implementation-walk": ("with `--record` into the product tree",
                            "`proposal-implementation`'s own arrival",
                            "references/next-step-<nextStep>.md"),
}

#: Distinctive paragraphs of the shared procedure, flattened.
SHARED_PARAGRAPHS = (
    "`walk` is the command that runs what exists. It executes the published "
    "subcommands as subprocesses",
    "Every refusal carries an `objective` block. Read it, find the stage, "
    "resolve what blocks, continue.",
    "Mechanics of a rehearsal, learned the expensive way:",
    "Wait with `poll`, which only reads the state.",
    "run `remote_cli preflight --target <repo> --entrypoint <job "
    "folder>/runner.ipynb`",
    "Run `launch-plan --job <job>` (with `--worker <account>`) before "
    "`generate-job` and again before `gate`.",
)


def flat(text: str) -> str:
    return " ".join(text.split())


def agent_text(name: str) -> str:
    return (AGENTS / f"{name}.md").read_text(encoding="utf-8")


def body(name: str) -> str:
    return agent_text(name).split("\n---\n", 1)[1]


class SharedProcedureTests(unittest.TestCase):

    def test_both_agents_name_the_shared_file_and_it_exists(self) -> None:
        self.assertTrue(SHARED.is_file(), SHARED)
        for agent in WALKS:
            with self.subTest(agent=agent):
                self.assertIn(f"`{SHARED_REFERENCE}`", agent_text(agent))

    def test_the_shared_file_fits_one_read(self) -> None:
        self.assertLessEqual(SHARED.stat().st_size, SINGLE_READ_CAP)

    def test_the_shared_procedure_is_not_duplicated_in_the_agents(self) -> None:
        shared = flat(SHARED.read_text(encoding="utf-8"))
        for paragraph in SHARED_PARAGRAPHS:
            with self.subTest(paragraph=paragraph[:40]):
                self.assertIn(paragraph, shared)
                for agent in WALKS:
                    self.assertNotIn(paragraph, flat(agent_text(agent)), agent)

    def test_the_shared_file_names_paths_every_harness_resolves(self) -> None:
        """Skill files are not rewritten for other harnesses, and a workspace
        without Claude Code has no `.claude/skills` link, so the shared file
        names `skills/...` paths only."""
        self.assertNotIn(".claude/", SHARED.read_text(encoding="utf-8"))

    def test_the_shared_file_names_no_single_skill(self) -> None:
        shared = SHARED.read_text(encoding="utf-8")
        for word in ("experiments tree", "product tree",
                     "skills/experimental-implementation/",
                     "skills/proposal-implementation/"):
            self.assertNotIn(word, shared, word)


class EachAgentKeepsItsOwnTests(unittest.TestCase):

    def test_the_skill_line_comes_first(self) -> None:
        for agent, skill in WALKS.items():
            with self.subTest(agent=agent):
                lines = [line for line in body(agent).splitlines()
                         if line.strip() and not line.startswith("#")]
                self.assertTrue(lines[0].startswith(
                    f"Skill: `.claude/skills/{skill}/SKILL.md`"), lines[0])
                named = re.findall(r"skills/([\w-]+)/SKILL\.md", body(agent))
                self.assertEqual(named[0], skill)

    def test_each_agent_keeps_its_per_skill_difference(self) -> None:
        for agent, fragments in OWN_DIFFERENCES.items():
            with self.subTest(agent=agent):
                text = flat(agent_text(agent))
                for fragment in fragments:
                    self.assertIn(fragment, text, fragment)

    def test_the_implementation_walk_keeps_its_slice_lines(self) -> None:
        lines = re.findall(r"^Section reference: `[^`]+`", body("implementation-walk"),
                           re.MULTILINE)
        self.assertEqual(len(lines), 11)


if __name__ == "__main__":
    unittest.main()
