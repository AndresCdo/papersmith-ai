"""`papersmith.guidance_search`: the cross-paper section search through the
MCP server, read-only by construction (it never persists the index)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from mcp_series import build_workspace, call_many, tool_call

from papersmith.mcp.registry import TOOLS

NAME = "papersmith.guidance_search"


def _spec():
    [spec] = [spec for spec in TOOLS if spec.name == NAME]
    return spec


def _files(root: Path) -> dict[str, str]:
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()
            and "__pycache__" not in path.parts and path.suffix not in (".pyc", ".pyo")}


@pytest.fixture(scope="module")
def workspace(tmp_path_factory) -> Path:
    root = build_workspace(tmp_path_factory.mktemp("mcp-guidance-search"))
    for topic, paper, body in (
        ("eeg", "riemann", "# Riemann\n\n## Method\n\nTangent space projection of covariances.\n"),
        ("nlp", "kernel", "# Kernel\n\n## Results\n\nKernelized attention on long sequences.\n"),
    ):
        folder = root / "guidance" / topic / paper
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{paper}.md").write_text(body, encoding="utf-8")
    return root


def test_the_tool_is_listed_read_only_and_closed_world() -> None:
    spec = _spec()
    assert spec.surface == "skill" and spec.result_json is True
    assert spec.annotations["readOnlyHint"] is True
    assert spec.annotations["destructiveHint"] is False
    assert spec.annotations["openWorldHint"] is False
    assert spec.input_schema["required"] == ["query"]
    assert set(spec.input_schema["properties"]) == {"query", "limit", "paper"}


def test_the_child_argv_runs_the_script_without_writing(tmp_path: Path) -> None:
    plan = _spec().build({"query": "-attention NEAR(x)", "limit": 3, "paper": "kernel"}, tmp_path)
    assert plan.kind == "paper"
    assert plan.tokens == (
        str(tmp_path / "skills" / "paper-ingestion" / "scripts" / "guidance_index.py"),
        "search", "--root", str(tmp_path), "--json", "--no-write",
        "--limit", "3", "--paper", "kernel", "--", "-attention NEAR(x)",
    )
    bare = _spec().build({"query": "attention"}, tmp_path)
    assert bare.tokens[-2:] == ("--", "attention") and "--limit" not in bare.tokens


def test_a_search_returns_hits_and_leaves_the_workspace_byte_identical(workspace: Path) -> None:
    before = _files(workspace)
    [response] = call_many(workspace, [tool_call(NAME, {"query": "tangent space"})])
    result = response["result"]
    assert result["isError"] is False, result
    [hit] = result["structuredContent"]["hits"]
    assert hit["paper"] == "guidance/eeg/riemann"
    assert hit["heading"] == "Riemann > Method"
    assert _files(workspace) == before


def test_nothing_matched_is_an_error_result(workspace: Path) -> None:
    [response] = call_many(workspace, [tool_call(NAME, {"query": "xylophone"})])
    result = response["result"]
    assert result["isError"] is True
    assert result["structuredContent"]["code"] == "USER_ERROR"
    assert "xylophone" in result["structuredContent"]["detail"]
