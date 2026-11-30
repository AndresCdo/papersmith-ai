"""The revision cycle's HTTP surface (odd/tasks/paper-revision-cycle.md, S1, S2, S6)."""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from skills._core.command_center import server


def _workspace() -> Path:
    root = Path(tempfile.mkdtemp(prefix="revisions-api-"))
    (root / ".papersmith").mkdir()
    return root


def _client(root: Path) -> TestClient:
    return TestClient(server.create_app(root, history_store=None))


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


SAME = {"Origin": "http://testserver"}


def test_get_lists_three_rounds_and_an_empty_draft():
    client = _client(_workspace())
    body = client.get("/api/revisions").json()
    assert [r["round"] for r in body["rounds"]] == [1, 2, 3]
    assert body["draft"]["latest"] is None


def test_post_review_stores_it_and_get_shows_it():
    root = _workspace()
    client = _client(root)
    response = client.post("/api/revisions/review", headers=SAME, json={
        "round": 1, "reviewer": "Jurado A", "filename": "informe.md",
        "content_base64": _b64(b"# Informe\n\nSe requiere otro experimento.\n"),
    })
    assert response.status_code == 200, response.text
    assert response.json()["ok"] is True
    assert response.json()["version"] == 1
    state = client.get("/api/revisions").json()
    assert state["rounds"][0]["reviewers"][0]["id"] == "jurado-a"


def test_post_review_with_round_four_is_refused_with_a_code():
    client = _client(_workspace())
    response = client.post("/api/revisions/review", headers=SAME, json={
        "round": 4, "reviewer": "A", "filename": "a.md", "content_base64": _b64(b"x"),
    })
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_ROUND"


def test_post_with_malformed_base64_is_refused():
    client = _client(_workspace())
    response = client.post("/api/revisions/draft", headers=SAME, json={
        "filename": "draft.md", "content_base64": "@@not base64@@",
    })
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_BASE64"


def test_post_draft_stores_a_version_and_get_reports_it():
    root = _workspace()
    client = _client(root)
    response = client.post("/api/revisions/draft", headers=SAME, json={
        "filename": "tesis.md", "content_base64": _b64(b"# Capitulo 1\n\nTexto.\n"),
    })
    assert response.status_code == 200, response.text
    state = client.get("/api/revisions").json()
    assert state["draft"]["latest"]["version"] == 1
    assert state["draft"]["latest"]["format"] == "md"


def test_cross_origin_upload_is_rejected():
    client = _client(_workspace())
    response = client.post("/api/revisions/draft", headers={"Origin": "http://evil.example"}, json={
        "filename": "draft.md", "content_base64": _b64(b"x"),
    })
    assert response.status_code == 403
    assert response.json()["code"] == "CROSS_ORIGIN"


def test_a_non_json_body_is_refused():
    client = _client(_workspace())
    response = client.post("/api/revisions/review", headers={**SAME, "Content-Type": "application/json"},
                           content=b"not json")
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_JSON"
