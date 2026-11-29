"""The base draft's judgement over HTTP: the evaluation carries it, and its operations are origin-checked."""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from skills._core.command_center import server

SAME = {"Origin": "http://testserver"}
DRAFT = b"# Introduction\n\nThe sample is small.\n\n# Methods\n\nOne split.\n"


def _workspace() -> Path:
    root = Path(tempfile.mkdtemp(prefix="draft-api-"))
    (root / ".papersmith").mkdir()
    (root / "paper").mkdir()
    (root / "sections").mkdir()
    (root / "paper" / "main.tex").write_text("\\documentclass{article}\\begin{document}x\\end{document}\n", encoding="utf-8")
    return root


def _client(root: Path) -> TestClient:
    return TestClient(server.create_app(root, history_store=None))


def test_the_evaluation_without_scores_reports_no_judgement_yet():
    root = _workspace()
    client = _client(root)
    client.post("/api/revisions/draft", headers=SAME, json={
        "filename": "tesis.md", "content_base64": base64.b64encode(DRAFT).decode("ascii")})
    body = client.get("/api/revisions/draft-evaluation").json()
    assert body["judgment"]["status"] == "none"


def test_the_packet_operation_writes_the_packet_over_http():
    root = _workspace()
    client = _client(root)
    client.post("/api/revisions/draft", headers=SAME, json={
        "filename": "tesis.md", "content_base64": base64.b64encode(DRAFT).decode("ascii")})
    response = client.post("/api/revisions/draft-judgment", headers=SAME, json={"op": "packet"})
    assert response.status_code == 200, response.text
    assert (root / ".papersmith" / "revisions" / "draft-evaluation" / "packet.json").is_file()


def test_an_unknown_judgement_operation_is_refused_with_a_code():
    response = _client(_workspace()).post("/api/revisions/draft-judgment", headers=SAME, json={"op": "explode"})
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_OPERATION"


def test_a_cross_origin_judgement_operation_is_rejected():
    response = _client(_workspace()).post("/api/revisions/draft-judgment", headers={"Origin": "http://evil.example"},
                                          json={"op": "packet"})
    assert response.status_code == 403
