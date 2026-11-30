"""The revision cycle's HTTP surface: analysis, plan operations, submission and draft evaluation (S5)."""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from skills._core.command_center import server

SAME = {"Origin": "http://testserver"}


def _workspace() -> Path:
    root = Path(tempfile.mkdtemp(prefix="cycle-api-"))
    (root / ".papersmith").mkdir()
    (root / "paper").mkdir()
    (root / "sections").mkdir()
    (root / "paper" / "main.tex").write_text("\\documentclass{article}\\begin{document}x\\end{document}\n", encoding="utf-8")
    return root


def _client(root: Path) -> TestClient:
    return TestClient(server.create_app(root, history_store=None))


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def test_the_plan_endpoint_is_empty_before_any_plan():
    body = _client(_workspace()).get("/api/revisions/plan").json()
    assert body == {"plan": None, "iterations": []}


def test_analysis_refuses_a_round_outside_one_to_three():
    response = _client(_workspace()).get("/api/revisions/analysis?round=7")
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_ROUND"


def test_generate_then_approve_creates_an_iteration_over_http():
    root = _workspace()
    client = _client(root)
    client.post("/api/revisions/review", headers=SAME, json={
        "round": 1, "reviewer": "R1", "filename": "r.md",
        "content_base64": _b64(b"- The sample size is not justified.\n"),
    })
    generated = client.post("/api/revisions/plan", headers=SAME, json={"op": "generate", "round": 1})
    assert generated.status_code == 200, generated.text
    assert generated.json()["result"]["status"] == "draft"
    approved = client.post("/api/revisions/plan", headers=SAME, json={"op": "approve", "label": "iteration"})
    assert approved.status_code == 200, approved.text
    assert approved.json()["result"]["iteration"] == 1
    assert (root / ".papersmith" / "revisions" / "iterations" / "01-iteration" / "manifest.json").is_file()


def test_an_unknown_plan_operation_is_refused_with_a_code():
    response = _client(_workspace()).post("/api/revisions/plan", headers=SAME, json={"op": "explode"})
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_OPERATION"


def test_a_submission_is_recorded_once_over_http():
    root = _workspace()
    client = _client(root)
    first = client.post("/api/revisions/submission", headers=SAME, json={"journal": "Revista X"})
    assert first.status_code == 200, first.text
    second = client.post("/api/revisions/submission", headers=SAME, json={"journal": "Revista X"})
    assert second.status_code == 422
    assert second.json()["code"] == "ALREADY_SUBMITTED"


def test_a_cross_origin_plan_change_is_rejected():
    response = _client(_workspace()).post("/api/revisions/plan", headers={"Origin": "http://evil.example"},
                                          json={"op": "generate", "round": 1})
    assert response.status_code == 403


def test_the_draft_evaluation_without_a_draft_is_refused():
    response = _client(_workspace()).get("/api/revisions/draft-evaluation")
    assert response.status_code == 422
    assert response.json()["code"] == "NO_DRAFT"
