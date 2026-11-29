"""The revision-analyst's verdicts (odd/tasks/paper-revision-cycle.md, S5): packet, validation, staleness, plan.

The agent judges meaning; the module only applies verdicts that point at a real observation and a real judge
revision, quote words that are there, and belong to the judge's current round. Anything else is reported and
never applied.
"""

from __future__ import annotations

import json
from pathlib import Path

from skills._core.command_center import paper_revisions as pr
from skills._core.command_center import revision_cycle as rc

JURY_TEXT = (
    "# Review\n\n"
    "- The comparison lacks a baseline with the method of Smith 2020.\n"
    "- The introduction does not justify the sample size.\n"
    "- The discussion ignores the cost of labelling.\n"
)
REVISION = "Add a baseline comparison with the method of Smith 2020"


def _root(tmp_path: Path) -> Path:
    (tmp_path / ".papersmith").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "sections").mkdir()
    pr.ingest_review(tmp_path, 1, "Reviewer 2", "r.md", JURY_TEXT.encode())
    return tmp_path


def _judge(root: Path, round_number: int = 1) -> None:
    rounds = [{"round": round_number, "revisions": [{"rank": 1, "text": REVISION, "status": "pending"},
                                                    {"rank": 2, "text": "Justify the sample size", "status": "done"}]}]
    (root / ".papersmith" / "paper_review.json").write_text(json.dumps({"rounds": rounds}), encoding="utf-8")


def _verdicts(root: Path, entries: list[dict], round_number: int = 1) -> None:
    folder = root / rc.SEMANTIC_DIR
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"round-{round_number}.json").write_text(
        json.dumps({"schema": 1, "round": round_number, "verdicts": entries}), encoding="utf-8")


def _observation(root: Path, fragment: str) -> dict:
    analysis = rc.analyze_round(root, 1)
    return next(o for r in analysis["reviewers"] for o in r["observations"] if fragment in o["text"])


def test_the_packet_lists_every_observation_and_the_judge_revisions(tmp_path):
    root = _root(tmp_path)
    _judge(root)
    result = rc.semantic_packet(root, 1)
    packet = json.loads(Path(result["packet"]).read_text(encoding="utf-8"))
    assert result["observations"] == 3
    assert packet["judge_round"] == 1
    assert {o["id"] for o in packet["observations"]} == {"reviewer-2-o1", "reviewer-2-o2", "reviewer-2-o3"}
    assert [r["rank"] for r in packet["judge_revisions"]] == [1, 2]


def test_a_packet_needs_a_judge_round_to_compare_against(tmp_path):
    root = _root(tmp_path)
    try:
        rc.semantic_packet(root, 1)
    except rc.CycleError as refusal:
        assert refusal.code == "NO_JUDGE_ROUND"
    else:
        raise AssertionError("a packet without a judge round must be refused")


def test_a_valid_verdict_replaces_the_lexical_mark_and_is_labelled_semantic(tmp_path):
    root = _root(tmp_path)
    _judge(root)
    rc.semantic_packet(root, 1)
    _verdicts(root, [{"id": "reviewer-2-o1", "verdict": "partly covered", "judge_rank": 1,
                      "reason": "the revision asks for a baseline but not the exact method",
                      "quote": "Add a baseline comparison with the method of Smith 2020"}])
    analysis = rc.analyze_round(root, 1)
    assert analysis["basis"] == "semantic"
    assert analysis["semantic"] == {"status": "applied", "applied": 1, "problems": []}
    observation = _observation(root, "baseline")
    assert observation["status"] == "partly covered"
    assert observation["judge_rank"] == 1
    assert observation["basis"] == "semantic"
    assert _observation(root, "sample size")["basis"] == "lexical"


def test_an_invalid_verdict_is_reported_and_never_applied(tmp_path):
    root = _root(tmp_path)
    _judge(root)
    rc.semantic_packet(root, 1)
    _verdicts(root, [
        {"id": "reviewer-2-o9", "verdict": "covered", "judge_rank": 1, "reason": "x", "quote": "x"},
        {"id": "reviewer-2-o1", "verdict": "maybe", "reason": "x", "quote": "x"},
        {"id": "reviewer-2-o1", "verdict": "covered", "judge_rank": 1, "reason": "", "quote": REVISION},
        {"id": "reviewer-2-o1", "verdict": "covered", "judge_rank": 7, "reason": "x", "quote": REVISION},
        {"id": "reviewer-2-o2", "verdict": "new", "reason": "not in the revisions", "quote": "does not justify"},
    ])
    check = rc.check_semantic(root, 1)
    assert check["status"] == "applied"
    assert len(check["problems"]) == 4
    assert set(check["verdicts"]) == {"reviewer-2-o2"}
    assert _observation(root, "baseline")["basis"] == "lexical"


def test_a_quote_that_is_not_in_the_observation_or_the_revision_is_refused(tmp_path):
    root = _root(tmp_path)
    _judge(root)
    rc.semantic_packet(root, 1)
    _verdicts(root, [{"id": "reviewer-2-o1", "verdict": "covered", "judge_rank": 1, "reason": "same",
                      "quote": "a sentence the reviewer never wrote"}])
    check = rc.check_semantic(root, 1)
    assert check["verdicts"] == {}
    assert "word for word" in check["problems"][0]


def test_verdicts_for_an_older_judge_round_are_stale_and_ignored(tmp_path):
    root = _root(tmp_path)
    _judge(root, round_number=1)
    rc.semantic_packet(root, 1)
    _verdicts(root, [{"id": "reviewer-2-o1", "verdict": "covered", "judge_rank": 1, "reason": "same",
                      "quote": REVISION}])
    _judge(root, round_number=2)
    analysis = rc.analyze_round(root, 1)
    assert analysis["semantic"]["status"] == "stale"
    assert analysis["basis"] == "lexical"


def test_a_verdict_file_that_does_not_parse_is_reported(tmp_path):
    root = _root(tmp_path)
    _judge(root)
    rc.semantic_packet(root, 1)
    (root / rc.SEMANTIC_DIR / "round-1.json").write_text("{not json", encoding="utf-8")
    check = rc.check_semantic(root, 1)
    assert check["status"] == "invalid"
    assert check["verdicts"] == {}


def test_the_plan_takes_partly_covered_observations_and_leaves_out_the_non_concerns(tmp_path):
    root = _root(tmp_path)
    _judge(root)
    rc.semantic_packet(root, 1)
    _verdicts(root, [
        {"id": "reviewer-2-o1", "verdict": "partly covered", "judge_rank": 1, "reason": "partly",
         "quote": "baseline with the method of Smith 2020"},
        {"id": "reviewer-2-o3", "verdict": "not a concern", "reason": "only describes the discussion",
         "quote": "The discussion ignores the cost of labelling"},
    ])
    plan = rc.generate_plan(root, 1)
    texts = [item["text"] for item in plan["items"]]
    assert any("baseline" in t for t in texts)
    assert not any("labelling" in t for t in texts)
    linked = next(item for item in plan["items"] if "baseline" in item["text"])
    assert linked["judge_rank"] == 1
    assert not any(item["source"] == "judge:1" for item in plan["items"])


def test_the_semantic_check_command_reports_status_and_problems(tmp_path, capsys):
    root = _root(tmp_path)
    _judge(root)
    assert rc.main(["--root", str(root), "semantic-packet", "1"]) == 0
    _verdicts(root, [{"id": "reviewer-2-o1", "verdict": "new", "reason": "no revision asks for it",
                      "quote": "The comparison lacks a baseline"}])
    capsys.readouterr()
    assert rc.main(["--root", str(root), "semantic-check", "1"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["result"]["status"] == "applied"
    assert output["result"]["problems"] == []
