"""The revision cycle's analysis, plan, iterations and draft evaluation (odd/tasks/paper-revision-cycle.md, S5).

Analysis crosswalks each jury observation with the latest round of the judge's revisions (lexical, and
labelled as such). The plan is iterable and never loses history. Approving the plan creates a new
iteration snapshot; a submission snapshot is recorded once. Earlier snapshots are never removed.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from skills._core.command_center import paper_revisions as pr
from skills._core.command_center import revision_cycle as rc


def _root(tmp_path: Path) -> Path:
    (tmp_path / ".papersmith").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "sections").mkdir()
    return tmp_path


def _judge(root: Path, revisions: list[dict]) -> None:
    rounds = [{"round": 1, "revisions": revisions}]
    (root / ".papersmith" / "paper_review.json").write_text(json.dumps({"rounds": rounds}), encoding="utf-8")


JURY_TEXT = (
    "# Review\n\n"
    "- The comparison lacks a baseline with the method of Smith 2020.\n"
    "- The introduction does not justify the sample size.\n"
    "Overall the writing is clear.\n"
)


# --- analysis (S5) ---------------------------------------------------------------

def test_observations_are_extracted_from_a_review_and_judged_against_the_latest_round(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 1, "Reviewer 2", "r.md", JURY_TEXT.encode())
    _judge(root, [{"rank": 1, "text": "Add a baseline comparison with the method of Smith 2020", "status": "pending"}])
    analysis = rc.analyze_round(root, 1)
    assert analysis["round"] == 1
    assert analysis["judge_round"] == 1
    reviewer = analysis["reviewers"][0]
    assert reviewer["id"] == "reviewer-2"
    texts = [o["text"] for o in reviewer["observations"]]
    assert any("baseline" in t for t in texts)
    baseline = next(o for o in reviewer["observations"] if "baseline" in o["text"])
    assert baseline["status"] == "covered"
    assert baseline["judge_rank"] == 1
    assert baseline["basis"] == "lexical"
    sample = next(o for o in reviewer["observations"] if "sample size" in o["text"])
    assert sample["status"] == "new"
    assert "Overall the writing is clear." not in texts


def test_without_a_judge_round_every_observation_is_unjudged(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 2, "R1", "r.md", JURY_TEXT.encode())
    analysis = rc.analyze_round(root, 2)
    assert analysis["judge_round"] is None
    assert all(o["status"] == "no judge round" for o in analysis["reviewers"][0]["observations"])


def test_a_round_without_reviews_has_no_reviewers(tmp_path):
    analysis = rc.analyze_round(_root(tmp_path), 3)
    assert analysis["reviewers"] == []


# --- plan (S5) ----------------------------------------------------------------------

def test_the_plan_starts_from_new_observations_and_unresolved_judge_revisions(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 1, "R1", "r.md", JURY_TEXT.encode())
    _judge(root, [
        {"rank": 1, "text": "Add a baseline comparison with the method of Smith 2020", "status": "pending"},
        {"rank": 2, "text": "Fix the abstract", "status": "done"},
    ])
    plan = rc.generate_plan(root, 1)
    texts = [item["text"] for item in plan["items"]]
    assert any("sample size" in t for t in texts)
    assert not any("Fix the abstract" in t for t in texts)
    assert plan["status"] == "draft"
    assert all(item["status"] == "open" for item in plan["items"])


def test_the_plan_is_revised_without_losing_history(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 1, "R1", "r.md", JURY_TEXT.encode())
    plan = rc.generate_plan(root, 1)
    first_id = plan["items"][0]["id"]
    rc.revise_plan(root, "edit", item_id=first_id, text="Reword the baseline request", action="run method X")
    rc.revise_plan(root, "drop", item_id=first_id)
    rc.revise_plan(root, "add", text="Report confidence intervals", action="add CI to tables")
    plan = rc.load_plan(root)
    dropped = next(item for item in plan["items"] if item["id"] == first_id)
    assert dropped["status"] == "dropped"
    assert dropped["text"] == "Reword the baseline request"
    assert any(item["text"] == "Report confidence intervals" for item in plan["items"])
    assert [entry["action"] for entry in plan["history"]][-3:] == ["edit", "drop", "add"]


def test_a_plan_with_no_open_item_cannot_be_approved(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 1, "R1", "r.md", JURY_TEXT.encode())
    rc.generate_plan(root, 1)
    for item in rc.load_plan(root)["items"]:
        rc.revise_plan(root, "drop", item_id=item["id"])
    with pytest.raises(rc.CycleError) as raised:
        rc.approve_plan(root, label="iteration")
    assert raised.value.code == "PLAN_EMPTY"


# --- iterations (S5) -------------------------------------------------------------------

def _manuscript(root: Path, body: str) -> None:
    (root / "paper" / "main.tex").write_text(body, encoding="utf-8")
    (root / "paper" / "refs.bib").write_text("@article{a, title={A}}\n", encoding="utf-8")
    (root / "sections" / "01-intro.md").write_text("Intro text.\n", encoding="utf-8")


def test_approving_the_plan_creates_a_new_iteration_and_keeps_the_earlier_ones(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 1, "R1", "r.md", JURY_TEXT.encode())
    rc.generate_plan(root, 1)
    _manuscript(root, "\\documentclass{article}\\begin{document}v1\\end{document}\n")
    first = rc.approve_plan(root, label="iteration")
    assert first["iteration"] == 1
    _manuscript(root, "\\documentclass{article}\\begin{document}v2\\end{document}\n")
    rc.generate_plan(root, 1)
    second = rc.approve_plan(root, label="iteration")
    assert second["iteration"] == 2
    snapshots = root / ".papersmith" / "revisions" / "iterations"
    first_dir = snapshots / "01-iteration"
    second_dir = snapshots / "02-iteration"
    assert (first_dir / "paper" / "main.tex").read_text(encoding="utf-8").endswith("v1\\end{document}\n")
    assert (second_dir / "paper" / "main.tex").read_text(encoding="utf-8").endswith("v2\\end{document}\n")
    manifest = json.loads((second_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["label"] == "iteration"
    assert "paper/main.tex" in manifest["files"]
    assert manifest["files"]["paper/main.tex"]["sha256"]


def test_the_submission_is_recorded_once_and_survives_later_iterations(tmp_path):
    root = _root(tmp_path)
    _manuscript(root, "\\documentclass{article}\\begin{document}sent\\end{document}\n")
    submitted = rc.record_submission(root, journal="Revista X", note="first submission")
    assert submitted["label"] == "submission"
    with pytest.raises(rc.CycleError) as raised:
        rc.record_submission(root, journal="Revista X")
    assert raised.value.code == "ALREADY_SUBMITTED"
    sub = root / ".papersmith" / "revisions" / "iterations" / "00-submission"
    assert (sub / "paper" / "main.tex").is_file()
    assert json.loads((sub / "manifest.json").read_text(encoding="utf-8"))["journal"] == "Revista X"


# --- draft evaluation (S2 phase 2, structural) -----------------------------------------

def test_a_draft_is_evaluated_for_structure_and_a_type_suggestion(tmp_path):
    root = _root(tmp_path)
    draft = (
        "# Introduction\n\nWe study graph models for molecular property prediction.\n\n"
        "# Results\n\nThe proposed model improves accuracy on three benchmarks.\n"
    )
    pr.ingest_draft(root, "draft.md", draft.encode())
    evaluation = rc.evaluate_draft(root)
    assert evaluation["words"] > 10
    assert "Introduction" in evaluation["sections_found"]
    assert "Methods" in evaluation["sections_missing"]
    assert "Conclusions" in evaluation["sections_missing"]
    assert "suggested" in evaluation["paper_type"]
    assert evaluation["pending"] == ["restructuring the problem tree, hypotheses and experiments (not built yet)"]


def test_evaluating_a_missing_draft_is_refused(tmp_path):
    with pytest.raises(rc.CycleError) as raised:
        rc.evaluate_draft(_root(tmp_path))
    assert raised.value.code == "NO_DRAFT"
