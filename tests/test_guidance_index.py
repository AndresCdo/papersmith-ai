"""`guidance_index.py`: one BM25 section index over every ingested paper.

Every test builds a tiny workspace with the exact two-level layout
`paper_guidance.ingested_papers` walks (`guidance/<root>/<paper>/<paper>.md`)
and drives the script through its command line, the way an agent does.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "skills" / "paper-ingestion" / "scripts" / "guidance_index.py"
INDEX = Path(".papersmith") / "guidance.fts.sqlite"

PAPER_ONE = """<!-- page 1 -->
# Riemannian Alignment of EEG Covariances

Abstract text about covariance matrices on the manifold.

## 1 Introduction

Brain-computer interfaces decode motor imagery from EEG signals.

<!-- page 2 -->
## 2 Method

### 2.1 Tangent space

We project every covariance matrix onto the tangent space at the Riemannian mean.
"""

PAPER_TWO = """# Attention Is a Kernel

## Background

Transformers rely on scaled dot-product attention over token embeddings.

## Results

Kernelized attention matches softmax attention on long sequences.
"""

PAPER_THREE = """# Datasets for Motor Imagery

## Survey

A survey of public motor imagery datasets recorded with dry electrodes.
"""


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture()
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "ws"
    _write(root / "guidance" / "eeg" / "riemann" / "riemann.md", PAPER_ONE)
    _write(root / "guidance" / "eeg" / "riemann" / "riemann.json", "{}")
    _write(root / "guidance" / "nlp" / "kernel" / "kernel.md", PAPER_TWO)
    _write(root / "guidance" / "eeg" / "datasets" / "datasets.md", PAPER_THREE)
    # Not an ingested paper: a loose file and a folder without its own <name>.md.
    _write(root / "guidance" / "eeg" / "notes.md", "# Notes\n\nmotor imagery attention\n")
    _write(root / "guidance" / "eeg" / "draft" / "other.md", "# Other\n\nattention\n")
    return root


def run(workspace: Path, *argv: str, env: dict | None = None) -> subprocess.CompletedProcess:
    merged = dict(os.environ)
    merged.pop("PAPERSMITH_GUIDANCE_NO_FTS5", None)
    merged.update(env or {})
    command, *rest = argv
    return subprocess.run([sys.executable, str(SCRIPT), command, "--root", str(workspace), *rest],
                          capture_output=True, text=True, env=merged, check=False)


def run_json(workspace: Path, *argv: str, env: dict | None = None) -> dict:
    completed = run(workspace, argv[0], "--json", *argv[1:], env=env)
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout)


def test_build_indexes_every_ingested_paper_and_nothing_else(workspace: Path) -> None:
    report = run_json(workspace, "build")
    assert sorted(report["reindexed"]) == [
        "guidance/eeg/datasets", "guidance/eeg/riemann", "guidance/nlp/kernel"]
    assert report["papers"] == 3
    assert report["chunks"] >= 9
    assert report["removed"] == []
    assert (workspace / INDEX).is_file()


def test_incremental_build_skips_unchanged_reindexes_changed_and_drops_removed(
        workspace: Path) -> None:
    run_json(workspace, "build")
    again = run_json(workspace, "build")
    assert again["reindexed"] == [] and again["unchanged"] == 3

    kernel = workspace / "guidance" / "nlp" / "kernel" / "kernel.md"
    stat = kernel.stat()
    os.utime(kernel, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
    touched = run_json(workspace, "build")
    assert touched["reindexed"] == [], "same bytes, new mtime: nothing to re-index"

    kernel.write_text(PAPER_TWO + "\n## Appendix\n\nA quaternion appendix.\n", encoding="utf-8")
    (workspace / "guidance" / "eeg" / "datasets" / "datasets.md").unlink()
    changed = run_json(workspace, "build")
    assert changed["reindexed"] == ["guidance/nlp/kernel"]
    assert changed["removed"] == ["guidance/eeg/datasets"]
    assert changed["papers"] == 2

    hits = run_json(workspace, "search", "quaternion")["hits"]
    assert [hit["paper"] for hit in hits] == ["guidance/nlp/kernel"]
    assert run(workspace, "search", "dry electrodes").returncode == 1


def test_search_returns_provenance_for_every_hit(workspace: Path) -> None:
    result = run_json(workspace, "search", "tangent space")
    assert result["mode"] == "all"
    [hit] = result["hits"]
    assert set(hit) >= {"paper", "markdown", "heading", "byte_start", "byte_end", "page",
                        "score", "snippet"}
    assert hit["paper"] == "guidance/eeg/riemann"
    assert hit["markdown"] == "guidance/eeg/riemann/riemann.md"
    assert hit["heading"] == ("Riemannian Alignment of EEG Covariances > 2 Method > "
                              "2.1 Tangent space")
    assert hit["page"] == 2
    assert isinstance(hit["score"], float)
    assert "tangent space" in hit["snippet"]
    assert len(hit["snippet"]) <= 220
    raw = (workspace / hit["markdown"]).read_bytes()[hit["byte_start"]:hit["byte_end"]]
    assert raw.decode("utf-8").startswith("### 2.1 Tangent space")


def test_page_is_null_when_the_paper_has_no_page_markers(workspace: Path) -> None:
    [hit] = run_json(workspace, "search", "kernelized")["hits"]
    assert hit["page"] is None


def test_search_builds_the_index_itself_when_it_is_missing_or_stale(workspace: Path) -> None:
    assert not (workspace / INDEX).exists()
    assert run_json(workspace, "search", "softmax")["hits"]
    _write(workspace / "guidance" / "nlp" / "fresh" / "fresh.md", "# Fresh\n\nzeppelin\n")
    assert run_json(workspace, "search", "zeppelin")["hits"][0]["paper"] == "guidance/nlp/fresh"


def test_all_words_first_then_any_word_fallback_is_reported(workspace: Path) -> None:
    both = run_json(workspace, "search", "motor imagery")
    assert both["mode"] == "all"
    assert {hit["paper"] for hit in both["hits"]} == {"guidance/eeg/riemann",
                                                      "guidance/eeg/datasets"}
    either = run_json(workspace, "search", "softmax electrodes")
    assert either["mode"] == "any"
    assert {hit["paper"] for hit in either["hits"]} == {"guidance/nlp/kernel",
                                                        "guidance/eeg/datasets"}
    assert "any" in either["note"]


@pytest.mark.parametrize("query", [
    '"unbalanced attention', "attention*", "NEAR(attention softmax)", "-attention",
    "(attention) AND OR NOT", "heading:attention", "^attention", "attention + {x}",
])
def test_fts_hostile_input_never_errors(workspace: Path, query: str) -> None:
    completed = run(workspace, "search", "--json", "--", query)
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout)["hits"]


def test_paper_filter_narrows_to_one_folder(workspace: Path) -> None:
    hits = run_json(workspace, "search", "motor", "--paper", "guidance/eeg/datasets")["hits"]
    assert {hit["paper"] for hit in hits} == {"guidance/eeg/datasets"}
    by_name = run_json(workspace, "search", "motor", "--paper", "riemann")["hits"]
    assert {hit["paper"] for hit in by_name} == {"guidance/eeg/riemann"}


def test_limit_caps_the_hits(workspace: Path) -> None:
    assert len(run_json(workspace, "search", "attention", "--limit", "1")["hits"]) == 1


def test_no_match_exits_one_and_bad_usage_exits_two(workspace: Path) -> None:
    missing = run(workspace, "search", "xylophone")
    assert missing.returncode == 1 and missing.stdout == ""
    assert "xylophone" in missing.stderr
    punctuation = run(workspace, "search", "--", "\"()*")
    assert punctuation.returncode == 2 and "no searchable word" in punctuation.stderr
    assert run(workspace, "search", "attention", "--limit", "0").returncode == 2
    assert run(workspace, "search", "attention", "--paper", "nope").returncode == 2
    assert run(workspace, "frobnicate").returncode == 2


def test_no_write_search_leaves_the_workspace_untouched(workspace: Path) -> None:
    result = run_json(workspace, "search", "softmax", "--no-write")
    assert result["hits"] and result["index"] == "memory"
    assert not (workspace / INDEX).exists()
    run_json(workspace, "build")
    before = (workspace / INDEX).read_bytes()
    fresh = run_json(workspace, "search", "softmax", "--no-write")
    assert fresh["index"] == "persisted"
    assert (workspace / INDEX).read_bytes() == before


def test_substring_scan_keeps_the_same_result_shape(workspace: Path) -> None:
    env = {"PAPERSMITH_GUIDANCE_NO_FTS5": "1"}
    fts = run_json(workspace, "search", "tangent space")["hits"][0]
    scan = run_json(workspace, "search", "tangent space", env=env)
    assert scan["mode"] == "substring" and scan["engine"] == "scan"
    [hit] = scan["hits"]
    assert set(hit) == set(fts)
    assert {key: hit[key] for key in ("paper", "heading", "byte_start", "byte_end", "page")} == \
        {key: fts[key] for key in ("paper", "heading", "byte_start", "byte_end", "page")}
    either = run_json(workspace, "search", "softmax electrodes", env=env)
    assert either["matched"] == "any" and len(either["hits"]) == 2
    assert run(workspace, "search", "xylophone", env=env).returncode == 1
