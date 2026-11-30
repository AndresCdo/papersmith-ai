"""The restructure rebuild step reads the base draft's reconstruction and refuses what it cannot stand behind.

It reuses `draft_judgment.check_artifacts`: an element with no quote from the draft, or a missing part not named in
`unclear`, is refused and never reaches a section (odd/tasks/restructure-line.md, T4, S2 and S4).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from skills._core.command_center import draft_judgment as dj
from skills._core.command_center import paper_revisions as pr
from skills._core.command_center import restructure_rebuild as rr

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


def _ready(tmp_path: Path) -> Path:
    root = _root(tmp_path)
    pr.ingest_draft(root, "tesis.md", DRAFT.encode("utf-8"))
    dj.draft_packet(root)
    return root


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


def _write(root: Path, data) -> None:
    path = root / dj.ARTIFACTS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_an_applied_reconstruction_is_the_input_of_the_sections(tmp_path):
    root = _ready(tmp_path)
    _write(root, _artifacts())
    rebuilt = rr.rebuild_input(root)
    assert rebuilt["problem_tree"]["central_problem"]["quote"] == "the labels were not audited"
    assert rebuilt["unclear"] == [
        {"area": "novelty", "reason": "the draft does not say what is new against the baseline"}]


def test_an_element_with_no_quote_from_the_draft_is_refused(tmp_path):
    root = _ready(tmp_path)
    data = _artifacts()
    data["problem_tree"]["causes"] = [{"text": "Annotation is costly", "quote": "a sentence the draft never says"}]
    _write(root, data)
    with pytest.raises(rr.RebuildRefusal) as refusal:
        rr.rebuild_input(root)
    assert refusal.value.code == "RECONSTRUCTION_INVALID"
    assert "cause" in refusal.value.message


def test_a_missing_part_not_named_in_unclear_is_refused(tmp_path):
    root = _ready(tmp_path)
    data = _artifacts(unclear=[])
    data["problem_tree"]["hypotheses"] = []
    _write(root, data)
    with pytest.raises(rr.RebuildRefusal) as refusal:
        rr.rebuild_input(root)
    assert refusal.value.code == "RECONSTRUCTION_INVALID"
    assert "hypotheses" in refusal.value.message


def test_a_missing_part_named_in_unclear_is_allowed(tmp_path):
    root = _ready(tmp_path)
    data = _artifacts(unclear=[{"area": "hypotheses", "reason": "the draft states no hypothesis"}])
    data["problem_tree"]["hypotheses"] = []
    _write(root, data)
    assert rr.rebuild_input(root)["problem_tree"]["hypotheses"] == []


def test_no_reconstruction_means_no_rebuild(tmp_path):
    root = _ready(tmp_path)
    with pytest.raises(rr.RebuildRefusal) as refusal:
        rr.rebuild_input(root)
    assert refusal.value.code == "NO_RECONSTRUCTION"


def test_a_reconstruction_of_an_older_draft_is_stale_and_refused(tmp_path):
    root = _ready(tmp_path)
    _write(root, _artifacts())
    packet = json.loads((root / dj.PACKET_FILE).read_text(encoding="utf-8"))
    packet["draft_version"] = packet["draft_version"] + 99
    (root / dj.PACKET_FILE).write_text(json.dumps(packet), encoding="utf-8")
    with pytest.raises(rr.RebuildRefusal) as refusal:
        rr.rebuild_input(root)
    assert refusal.value.code == "RECONSTRUCTION_STALE"


def test_the_cli_prints_the_input_or_the_refusal_with_a_code(tmp_path, capsys):
    root = _ready(tmp_path)
    assert rr.main(["--root", str(root), "rebuild-check"]) == 2
    assert json.loads(capsys.readouterr().out)["code"] == "NO_RECONSTRUCTION"
    _write(root, _artifacts())
    assert rr.main(["--root", str(root), "rebuild-check"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
