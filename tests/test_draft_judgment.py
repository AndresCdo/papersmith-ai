"""The base draft's judges: packet, validation of the scores, staleness and the improvement plan.

The draft-judge agent judges meaning. The module applies scores only when every judgement is complete, its quote
is in the draft word for word, and the draft is the one the packet was written for.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from skills._core.command_center import draft_judgment as dj
from skills._core.command_center import paper_revisions as pr
from skills._core.command_center import revision_cycle as rc

DRAFT = (
    "# Introduction\n\nThe sample is small and the labels were not audited.\n\n"
    "# Methods\n\nWe compare two classifiers on one split.\n\n"
    "# Results\n\nAccuracy rises by three points.\n\n"
    "# Conclusions\n\nThe method works.\n"
)


def _root(tmp_path: Path) -> Path:
    (tmp_path / ".papersmith").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "sections").mkdir()
    return tmp_path


def _upload(root: Path, text: str = DRAFT, filename: str = "tesis.md") -> None:
    pr.ingest_draft(root, filename, text.encode("utf-8"))


def _scores(**overrides) -> dict:
    data = {
        "judges": {
            "style": {"score": 62, "reason": "short declarative sentences", "quote": "The sample is small"},
            "ai_use": {"score": 18, "reason": "no generic phrasing", "quote": "We compare two classifiers"},
            "approval": {"score": 55, "reason": "the claim outruns the sample", "quote": "The method works"},
        },
        "final": {"verdict": "revise", "reason": "the conclusion needs the sample caveat"},
        "improvements": [{"dimension": "approval", "text": "Qualify the conclusion with the sample size"}],
    }
    data.update(overrides)
    return data


def _write_scores(root: Path, data) -> None:
    path = root / dj.SCORES_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_the_packet_carries_the_text_its_structure_and_the_judged_dimensions(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    result = dj.draft_packet(root)
    packet = json.loads(Path(result["packet"]).read_text(encoding="utf-8"))
    assert packet["draft_version"] == 1
    assert set(packet["dimensions"]) == {"style", "ai_use", "approval"}
    assert "labels were not audited" in packet["text"]
    assert packet["structure"]["sections_missing"] == []


def test_a_packet_without_a_draft_is_refused(tmp_path):
    with pytest.raises(dj.DraftError) as refusal:
        dj.draft_packet(_root(tmp_path))
    assert refusal.value.code == "NO_DRAFT"


def test_valid_scores_are_applied_with_every_judgement(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    _write_scores(root, _scores())
    checked = dj.check_scores(root)
    assert checked["status"] == "applied"
    assert checked["problems"] == []
    assert checked["scores"]["judges"]["ai_use"]["score"] == 18
    assert checked["scores"]["final"]["verdict"] == "revise"


def test_invalid_judgements_are_reported_and_never_applied(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    data = _scores()
    data["judges"]["style"]["score"] = 150
    data["judges"]["ai_use"]["reason"] = ""
    data["judges"]["approval"]["quote"] = "a sentence the draft never wrote"
    data["final"]["verdict"] = "maybe"
    data["improvements"] = [{"dimension": "tone", "text": "x"}]
    _write_scores(root, data)
    checked = dj.check_scores(root)
    assert checked["status"] == "invalid"
    assert checked["scores"] is None
    assert len(checked["problems"]) == 5


def test_scores_that_do_not_parse_are_reported(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    (root / dj.SCORES_FILE).write_text("{oops", encoding="utf-8")
    assert dj.check_scores(root)["status"] == "invalid"


def test_scores_for_an_older_draft_are_stale(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    _write_scores(root, _scores())
    _upload(root, text=DRAFT + "\nA new section.\n", filename="tesis-v2.md")
    assert dj.check_scores(root)["status"] == "stale"


def test_no_scores_file_means_none(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    assert dj.check_scores(root)["status"] == "none"


def test_the_improvements_join_the_plan_once_and_the_operator_approves_them(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    _write_scores(root, _scores())
    first = dj.add_improvements(root)
    assert first == {"added": 1, "items": 1}
    again = dj.add_improvements(root)
    assert again == {"added": 0, "items": 1}
    plan = rc.load_plan(root)
    assert plan["items"][0]["source"] == "draft:approval"
    assert plan["round"] is None


def test_improvements_are_not_planned_from_invalid_scores(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    _write_scores(root, {"judges": {}})
    with pytest.raises(dj.DraftError) as refusal:
        dj.add_improvements(root)
    assert refusal.value.code == "SCORES_NOT_APPLIED"


def test_an_approved_plan_refuses_new_draft_improvements(tmp_path):
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    _write_scores(root, _scores())
    dj.add_improvements(root)
    plan = rc.load_plan(root)
    plan["status"] = "approved"
    rc._save_plan(root, plan)
    with pytest.raises(dj.DraftError) as refusal:
        dj.add_improvements(root)
    assert refusal.value.code == "PLAN_APPROVED"


def test_the_cli_refuses_a_missing_draft_with_a_code(tmp_path, capsys):
    root = _root(tmp_path)
    assert dj.main(["--root", str(root), "draft-packet"]) == 2
    assert json.loads(capsys.readouterr().out)["code"] == "NO_DRAFT"


def test_the_cli_checks_and_plans_the_scores(tmp_path, capsys):
    root = _root(tmp_path)
    _upload(root)
    assert dj.main(["--root", str(root), "draft-packet"]) == 0
    _write_scores(root, _scores())
    capsys.readouterr()
    assert dj.main(["--root", str(root), "draft-check"]) == 0
    assert json.loads(capsys.readouterr().out)["result"]["status"] == "applied"
    assert dj.main(["--root", str(root), "draft-plan"]) == 0
    assert json.loads(capsys.readouterr().out)["result"] == {"added": 1, "items": 1}


def _artifacts(**overrides) -> dict:
    data = {
        "problem_tree": {
            "central_problem": {"text": "Labels are scarce for the target domain",
                                "quote": "the labels were not audited"},
            "causes": [{"text": "Annotation is costly", "quote": "The sample is small"}],
            "pillars": [{"text": "Data quality", "quote": "We compare two classifiers"}],
            "hypotheses": [{"text": "Audited labels raise accuracy", "quote": "Accuracy rises by three points",
                            "pillar": 1}],
        },
        "unclear": [{"area": "novelty", "reason": "the draft does not say what is new against the baseline"}],
    }
    data.update(overrides)
    return data


def _write_artifacts(root: Path, data) -> None:
    path = root / dj.ARTIFACTS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _ready(tmp_path: Path) -> Path:
    root = _root(tmp_path)
    _upload(root)
    dj.draft_packet(root)
    return root


def test_a_reconstruction_with_its_gaps_named_is_applied(tmp_path):
    root = _ready(tmp_path)
    _write_artifacts(root, _artifacts())
    checked = dj.check_artifacts(root)
    assert checked["status"] == "applied", checked["problems"]
    assert checked["artifacts"]["problem_tree"]["hypotheses"][0]["pillar"] == 1
    assert checked["artifacts"]["unclear"][0]["area"] == "novelty"


def test_an_unquoted_element_is_refused(tmp_path):
    root = _ready(tmp_path)
    data = _artifacts()
    data["problem_tree"]["causes"][0]["quote"] = "a sentence the draft never wrote"
    _write_artifacts(root, data)
    checked = dj.check_artifacts(root)
    assert checked["status"] == "invalid"
    assert any("word for word" in p for p in checked["problems"])


def test_a_hypothesis_pointing_at_no_pillar_is_refused(tmp_path):
    root = _ready(tmp_path)
    data = _artifacts()
    data["problem_tree"]["hypotheses"][0]["pillar"] = 4
    _write_artifacts(root, data)
    assert dj.check_artifacts(root)["status"] == "invalid"


def test_a_missing_central_problem_must_be_named_as_unclear(tmp_path):
    root = _ready(tmp_path)
    data = _artifacts(unclear=[])
    data["problem_tree"]["central_problem"] = None
    _write_artifacts(root, data)
    checked = dj.check_artifacts(root)
    assert checked["status"] == "invalid"
    assert any("central_problem" in p for p in checked["problems"])
    data["unclear"] = [{"area": "central_problem", "reason": "the draft opens without stating a problem"}]
    _write_artifacts(root, data)
    assert dj.check_artifacts(root)["status"] == "applied"


def test_artifacts_for_an_older_draft_are_stale(tmp_path):
    root = _ready(tmp_path)
    _write_artifacts(root, _artifacts())
    _upload(root, text=DRAFT + "\nAnother section.\n", filename="tesis-v2.md")
    assert dj.check_artifacts(root)["status"] == "stale"


def test_no_artifacts_file_means_none(tmp_path):
    assert dj.check_artifacts(_ready(tmp_path))["status"] == "none"
