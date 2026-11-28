"""Every figure check has one owner, and no check is dropped between two.

`figure-auditor` used to repeat `figure-visual-reviewer`'s visual judgement:
its "visual half" listed clarity, overlaps, arrow legibility and legend
problems and let it read the raster itself (`assistedReading`), while the
visual reviewer judged the same things on the same figure. Two owners of
one check means two verdicts that can disagree, and a model call spent
twice on one question.

The split these tests hold:

- `figure-auditor` owns the deterministic work: `figure audit` (the
  semantic, obligation-bound verdict), `figure-review probe` and `measure`
  (the dimensions a script reads from the PDF and its raster), typographic
  parity, and its verdict shape.
- `figure-visual-reviewer` owns the by-eye pass: what a reader sees on the
  rendered figure.
- Wherever the paper-writing orchestration delegates to `figure-auditor`,
  the same text runs the `figure-visual-reviewer` pass, so the by-eye checks
  the auditor no longer makes still run wherever they used to.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / ".claude" / "agents"
AUDITOR = AGENTS / "figure-auditor.md"
VISUAL = AGENTS / "figure-visual-reviewer.md"
PAPER_WRITING = ROOT / "skills" / "paper-writing"

#: Checks that need eyes on the rendered figure. Each is owned by the visual
#: reviewer alone; the first five are the ones `figure-auditor`'s old visual
#: half named, kept verbatim so the move is checkable word for word.
VISUAL_CHECKS = (
    "clarity",
    "overlaps",
    "arrow legibility",
    "text running out of bounds",
    "legend problems",
    "legibility at print scale",
    "centring and balance",
    "overlaps and crowding",
    "labels and arrows read correctly",
)

#: The auditor's own reading of the raster, which the visual pass replaced.
AUDITOR_NEVER = ("assistedreading", "follow its checklist")

#: Deterministic checks and the verdict shape `figure-auditor` keeps.
DETERMINISTIC_CHECKS = (
    "paper_cli.py figure audit",
    "--block",
    "unmatched_nodes",
    "missing_pipeline_steps",
    "label_mismatches",
    "unmeasured_reason",
    "review_cli.py probe",
    "review_cli.py raster",
    "raster_toolchain_absent",
    "review_cli.py measure",
    "--printed-width-pt",
    "printed-font-range",
    "text_below_print_floor",
    "text_above_print_cap",
    "`background`",
    "`whitespace`",
    "`in-figure-title`",
    "no_text_layer",
    "pdf_unreadable",
    "typographic parity",
    "diagram_source_absent",
    "section_contracts_unreadable",
    "block_absent",
    "`visual` block",
    "must never upgrade an `unmeasured` dimension to `pass`",
)

#: The commands that are the auditor's alone; the visual reviewer never runs them.
VISUAL_NEVER_RUNS = ("figure audit", "review_cli.py")


def flat(path: Path) -> str:
    """The file's text, lower-cased, with every run of whitespace one space."""
    return " ".join(path.read_text(encoding="utf-8").split()).lower()


def orchestration_files() -> list[Path]:
    return [PAPER_WRITING / "SKILL.md",
            *sorted((PAPER_WRITING / "references").glob("*.md"))]


class OwnershipTableTests(unittest.TestCase):

    def test_every_visual_check_is_owned_by_the_visual_reviewer(self) -> None:
        visual = flat(VISUAL)
        for check in VISUAL_CHECKS:
            with self.subTest(check=check):
                self.assertIn(check, visual)

    def test_the_auditor_makes_no_visual_judgement(self) -> None:
        auditor = flat(AUDITOR)
        for check in (*VISUAL_CHECKS, *AUDITOR_NEVER):
            with self.subTest(check=check):
                self.assertNotIn(check, auditor)

    def test_every_deterministic_check_stays_with_the_auditor(self) -> None:
        auditor = flat(AUDITOR)
        for check in DETERMINISTIC_CHECKS:
            with self.subTest(check=check):
                self.assertIn(check, auditor)

    def test_the_visual_reviewer_runs_none_of_the_auditor_commands(self) -> None:
        visual = flat(VISUAL)
        for command in VISUAL_NEVER_RUNS:
            with self.subTest(command=command):
                self.assertNotIn(command, visual)

    def test_each_agent_names_the_other_as_the_owner_of_the_rest(self) -> None:
        self.assertIn("`figure-visual-reviewer`", flat(AUDITOR))
        self.assertIn("`figure-auditor`", flat(VISUAL))


class OrchestrationTests(unittest.TestCase):

    def test_every_delegation_to_the_auditor_runs_the_visual_pass(self) -> None:
        """Each paragraph (or map row) that hands a figure to `figure-auditor`
        also runs the `figure-visual-reviewer` pass on it."""
        found = 0
        for path in orchestration_files():
            text = path.read_text(encoding="utf-8")
            for block in re.split(r"\n\s*\n", text):
                if "delegates to the `figure-auditor` agent" not in block:
                    continue
                for unit in (block.splitlines() if block.lstrip().startswith("|")
                             else [block]):
                    if "delegates to the `figure-auditor` agent" not in unit:
                        continue
                    found += 1
                    with self.subTest(file=path.name, text=unit[:80]):
                        self.assertIn("`figure-visual-reviewer`", unit)
        self.assertGreaterEqual(found, 2, "the delegation paragraph and the "
                                "map row should both be checked")

    def test_the_visual_pass_starts_wherever_the_auditor_runs(self) -> None:
        obligations = flat(PAPER_WRITING / "references" / "figure-obligations.md")
        self.assertIn("wherever `figure-auditor` audits a figure, the "
                      "orchestrator also runs the `figure-visual-reviewer` pass",
                      obligations)


if __name__ == "__main__":
    unittest.main()


class AuditorRasterOrderTests(unittest.TestCase):
    """`measure` reads the raster `raster` writes and refuses without one, so
    the auditor rasterizes first (stage D verifier probe)."""

    def test_the_auditor_rasterizes_before_it_measures(self) -> None:
        text = (ROOT / ".claude/agents/figure-auditor.md").read_text(encoding="utf-8")
        self.assertLess(text.index("review_cli.py raster"), text.index("review_cli.py measure"))
