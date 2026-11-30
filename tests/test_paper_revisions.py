"""The revision cycle's ingestion (odd/tasks/paper-revision-cycle.md, S1, S2, S4, S6).

Journal reviews are stored per round (1 to 3) and per reviewer; a base draft is
stored once per upload. Every upload is a new version: nothing is overwritten
or deleted. Text extraction reports its status honestly.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from skills._core.command_center import paper_revisions as pr


def _root(tmp_path: Path) -> Path:
    (tmp_path / ".papersmith").mkdir()
    return tmp_path


def _has_pandoc() -> bool:
    return shutil.which("pandoc") is not None


# --- S1: reviews per round and reviewer --------------------------------------

def test_a_markdown_review_is_stored_under_its_round_and_reviewer(tmp_path):
    root = _root(tmp_path)
    result = pr.ingest_review(root, 1, "Reviewer 2 (Dr. Gómez)", "review.md",
                              b"# Review\n\nThe novelty claim is weak.\n")
    assert result["round"] == 1
    assert result["reviewer"] == "reviewer-2-dr-gomez"
    assert result["version"] == 1
    assert result["text_status"] == "ok"
    stored = root / ".papersmith" / "revisions" / "rounds" / "round-1" / "reviewer-2-dr-gomez" / "v01"
    assert (stored / "original.md").read_bytes() == b"# Review\n\nThe novelty claim is weak.\n"
    assert "novelty claim is weak" in (stored / "text.md").read_text(encoding="utf-8")


def test_a_second_upload_of_the_same_reviewer_is_a_new_version_and_keeps_the_first(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 2, "R1", "a.txt", b"first pass")
    second = pr.ingest_review(root, 2, "R1", "b.txt", b"second pass")
    assert second["version"] == 2
    base = root / ".papersmith" / "revisions" / "rounds" / "round-2" / "r1"
    assert (base / "v01" / "original.txt").read_bytes() == b"first pass"
    assert (base / "v02" / "original.txt").read_bytes() == b"second pass"


def test_rounds_are_only_one_two_or_three(tmp_path):
    root = _root(tmp_path)
    with pytest.raises(pr.RevisionError) as raised:
        pr.ingest_review(root, 4, "R1", "a.md", b"x")
    assert raised.value.code == "INVALID_ROUND"


def test_a_review_in_an_unsupported_format_is_refused(tmp_path):
    root = _root(tmp_path)
    with pytest.raises(pr.RevisionError) as raised:
        pr.ingest_review(root, 1, "R1", "review.docx", b"PK")
    assert raised.value.code == "UNSUPPORTED_FORMAT"


def test_a_reviewer_label_with_no_letters_is_refused(tmp_path):
    root = _root(tmp_path)
    with pytest.raises(pr.RevisionError) as raised:
        pr.ingest_review(root, 1, "!!!", "a.md", b"x")
    assert raised.value.code == "INVALID_REVIEWER"


def test_an_empty_upload_is_refused(tmp_path):
    root = _root(tmp_path)
    with pytest.raises(pr.RevisionError) as raised:
        pr.ingest_review(root, 1, "R1", "a.md", b"")
    assert raised.value.code == "EMPTY_FILE"


def test_an_oversized_upload_is_refused(tmp_path):
    root = _root(tmp_path)
    with pytest.raises(pr.RevisionError) as raised:
        pr.ingest_review(root, 1, "R1", "a.txt", b"x" * (pr.MAX_UPLOAD_BYTES + 1))
    assert raised.value.code == "TOO_LARGE"


# --- S4: honest extraction -----------------------------------------------------

def test_a_pdf_without_pdftotext_is_kept_and_marked_tool_missing(tmp_path, monkeypatch):
    root = _root(tmp_path)
    monkeypatch.setattr(pr.shutil, "which", lambda name: None)
    result = pr.ingest_review(root, 3, "R1", "review.pdf", b"%PDF-1.4 fake")
    assert result["text_status"] == "tool_missing"
    stored = root / ".papersmith" / "revisions" / "rounds" / "round-3" / "r1" / "v01"
    assert (stored / "original.pdf").read_bytes() == b"%PDF-1.4 fake"
    assert not (stored / "text.md").exists()


def test_a_failed_pdf_extraction_is_reported_not_hidden(tmp_path, monkeypatch):
    root = _root(tmp_path)
    monkeypatch.setattr(pr.shutil, "which", lambda name: "/usr/bin/pdftotext")

    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, args[0], stderr=b"Syntax Error")

    monkeypatch.setattr(pr.subprocess, "run", fail)
    result = pr.ingest_review(root, 1, "R1", "review.pdf", b"%PDF-1.4 broken")
    assert result["text_status"] == "failed"


# --- S2: base draft ---------------------------------------------------------------

def test_a_draft_upload_creates_a_new_version_each_time(tmp_path):
    root = _root(tmp_path)
    pr.ingest_draft(root, "draft.md", b"# Intro\n\nFirst.\n")
    second = pr.ingest_draft(root, "draft.md", b"# Intro\n\nSecond.\n")
    assert second["version"] == 2
    base = root / ".papersmith" / "revisions" / "draft"
    assert (base / "v01" / "original.md").exists()
    assert (base / "v02" / "original.md").exists()


def test_a_draft_accepts_pdf_tex_md_and_docx_and_refuses_others(tmp_path):
    root = _root(tmp_path)
    for name in ("d.pdf", "d.tex", "d.md", "d.docx"):
        assert pr.DRAFT_EXTENSIONS.__contains__(Path(name).suffix)
    with pytest.raises(pr.RevisionError) as raised:
        pr.ingest_draft(root, "draft.odt", b"x")
    assert raised.value.code == "UNSUPPORTED_FORMAT"


@pytest.mark.skipif(not _has_pandoc(), reason="pandoc is not installed")
def test_a_tex_draft_is_extracted_to_markdown_with_pandoc(tmp_path):
    root = _root(tmp_path)
    tex = b"\\documentclass{article}\\begin{document}\\section{Introduction}Hypotheses here.\\end{document}\n"
    result = pr.ingest_draft(root, "thesis.tex", tex)
    assert result["text_status"] == "ok"
    text = (root / ".papersmith" / "revisions" / "draft" / "v01" / "text.md").read_text(encoding="utf-8")
    assert "Introduction" in text and "Hypotheses here" in text


@pytest.mark.skipif(not _has_pandoc(), reason="pandoc is not installed")
def test_a_docx_draft_is_extracted_to_markdown_with_pandoc(tmp_path):
    root = _root(tmp_path)
    source = tmp_path / "source.md"
    source.write_text("# Methods\n\nThe protocol is fixed.\n", encoding="utf-8")
    docx = tmp_path / "source.docx"
    subprocess.run(["pandoc", str(source), "-o", str(docx)], check=True)
    result = pr.ingest_draft(root, "thesis.docx", docx.read_bytes())
    assert result["text_status"] == "ok"
    text = (root / ".papersmith" / "revisions" / "draft" / "v01" / "text.md").read_text(encoding="utf-8")
    assert "protocol is fixed" in text


# --- state read back -------------------------------------------------------------

def test_state_lists_every_round_and_the_draft(tmp_path):
    root = _root(tmp_path)
    pr.ingest_review(root, 1, "R1", "a.md", b"one")
    pr.ingest_review(root, 1, "R1", "a.md", b"two")
    pr.ingest_review(root, 1, "R2", "b.txt", b"other")
    pr.ingest_draft(root, "draft.md", b"# Body\n")
    state = pr.state(root)
    assert [item["round"] for item in state["rounds"]] == [1, 2, 3]
    round_one = state["rounds"][0]["reviewers"]
    assert {r["id"]: len(r["versions"]) for r in round_one} == {"r1": 2, "r2": 1}
    assert state["rounds"][1]["reviewers"] == []
    assert state["draft"]["latest"]["version"] == 1
