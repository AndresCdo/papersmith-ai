"""The revision cycle's ingestion: journal reviews per round and the base draft.

Odd/tasks/paper-revision-cycle.md, S1, S2, S4 and S6. Everything lives under
``.papersmith/revisions/``:

- ``rounds/round-N/<reviewer>/vNN/`` holds one journal reviewer's upload for
  round N (1 to 3): ``original.<ext>``, ``text.md`` when extracted, ``meta.json``;
- ``draft/vNN/`` holds each upload of the base draft (paper, thesis or document).

Every upload is a new version, so nothing is overwritten or deleted. The
server never trusts a client path: directory names come from validated round
numbers and slugged labels only.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROUNDS = (1, 2, 3)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
REVIEW_EXTENSIONS = frozenset({".pdf", ".md", ".txt"})
DRAFT_EXTENSIONS = frozenset({".pdf", ".tex", ".md", ".docx"})
EXCERPT_CHARS = 400
EXTRACT_TIMEOUT_SECONDS = 120
REVISIONS_DIR = ".papersmith/revisions"


class RevisionError(Exception):
    """A refused upload: ``code`` is machine-readable, ``message`` for people."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def decode_content(content_base64: Any) -> bytes:
    """The upload's bytes from its base64 text; a malformed value is refused, never guessed."""
    import base64
    import binascii

    if not isinstance(content_base64, str) or not content_base64:
        raise RevisionError("EMPTY_FILE", "the upload has no content")
    try:
        return base64.b64decode(content_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise RevisionError("INVALID_BASE64", f"the upload content is not valid base64 ({exc})") from exc


def slugify(label: str) -> str:
    """A reviewer label as a directory name: ascii, lowercase, dashes."""
    folded = unicodedata.normalize("NFKD", str(label or "")).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")[:40].strip("-")
    if not slug:
        raise RevisionError("INVALID_REVIEWER", "the reviewer label needs at least one letter or digit")
    return slug


def _check_payload(filename: str, payload: bytes, allowed: frozenset[str]) -> str:
    name = Path(str(filename or "")).name
    extension = Path(name).suffix.lower()
    if extension not in allowed:
        listed = ", ".join(sorted(allowed))
        raise RevisionError("UNSUPPORTED_FORMAT", f"{name or 'the file'} is not one of: {listed}")
    if not payload:
        raise RevisionError("EMPTY_FILE", f"{name} is empty")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise RevisionError("TOO_LARGE", f"{name} is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB")
    return extension


def _require_tool(name: str) -> str | None:
    return shutil.which(name)


def extract_text(path: Path, extension: str) -> tuple[str | None, str]:
    """The text of an uploaded file as ``(text, status)``.

    ``status`` is ``ok``, ``tool_missing`` (the converter is not installed),
    ``failed`` (the converter refused the file) or ``unsupported``. Text is
    ``None`` unless the status is ``ok``.
    """
    if extension in (".md", ".txt"):
        return path.read_text(encoding="utf-8", errors="replace"), "ok"
    if extension == ".pdf":
        if _require_tool("pdftotext") is None:
            return None, "tool_missing"
        command = ["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"]
    elif extension in (".tex", ".docx"):
        if _require_tool("pandoc") is None:
            return None, "tool_missing"
        source_format = "latex" if extension == ".tex" else "docx"
        command = ["pandoc", "-f", source_format, "-t", "gfm", "--wrap=none", str(path)]
    else:
        return None, "unsupported"
    try:
        completed = subprocess.run(command, check=True, capture_output=True, timeout=EXTRACT_TIMEOUT_SECONDS)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return None, "failed"
    return completed.stdout.decode("utf-8", errors="replace"), "ok"


def _next_version(directory: Path) -> int:
    if not directory.is_dir():
        return 1
    numbers = [int(entry.name[1:]) for entry in directory.iterdir()
               if entry.is_dir() and re.fullmatch(r"v\d{2,}", entry.name)]
    return max(numbers, default=0) + 1


def _store(directory: Path, filename: str, payload: bytes, extension: str, extra: dict[str, Any]) -> dict[str, Any]:
    """Write one new version; the original is kept whatever the extraction says."""
    directory.mkdir(parents=True, exist_ok=True)
    version = _next_version(directory)
    target = directory / f"v{version:02d}"
    target.mkdir()
    (target / f"original{extension}").write_bytes(payload)
    text, status = extract_text(target / f"original{extension}", extension)
    if text is not None:
        (target / "text.md").write_text(text, encoding="utf-8")
    meta = {
        "version": version,
        "filename": Path(filename).name,
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "text_status": status,
        "excerpt": (text or "").strip()[:EXCERPT_CHARS],
        **extra,
    }
    (target / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def ingest_review(root: Path, round_number: int, reviewer: str, filename: str, payload: bytes) -> dict[str, Any]:
    """Store one journal reviewer's review for round 1, 2 or 3 as a new version."""
    if not isinstance(round_number, int) or isinstance(round_number, bool) or round_number not in ROUNDS:
        raise RevisionError("INVALID_ROUND", "the round is 1, 2 or 3")
    extension = _check_payload(filename, payload, REVIEW_EXTENSIONS)
    reviewer_id = slugify(reviewer)
    directory = Path(root) / REVISIONS_DIR / "rounds" / f"round-{round_number}" / reviewer_id
    meta = _store(directory, filename, payload, extension,
                  {"round": round_number, "reviewer": reviewer_id, "label": str(reviewer).strip()})
    return meta


def ingest_draft(root: Path, filename: str, payload: bytes) -> dict[str, Any]:
    """Store one upload of the base draft (paper, thesis or document) as a new version."""
    extension = _check_payload(filename, payload, DRAFT_EXTENSIONS)
    directory = Path(root) / REVISIONS_DIR / "draft"
    return _store(directory, filename, payload, extension, {"format": extension.lstrip(".")})


def _versions(directory: Path) -> list[dict[str, Any]]:
    found = []
    if not directory.is_dir():
        return found
    for entry in sorted(directory.iterdir()):
        meta_file = entry / "meta.json"
        if entry.is_dir() and re.fullmatch(r"v\d{2,}", entry.name) and meta_file.is_file():
            try:
                found.append(json.loads(meta_file.read_text(encoding="utf-8")))
            except ValueError:
                found.append({"version": int(entry.name[1:]), "text_status": "unreadable"})
    return found


def state(root: Path) -> dict[str, Any]:
    """Every round with its reviewers and versions, and the draft's versions, read-only."""
    base = Path(root) / REVISIONS_DIR
    rounds = []
    for number in ROUNDS:
        round_dir = base / "rounds" / f"round-{number}"
        reviewers = []
        if round_dir.is_dir():
            for reviewer_dir in sorted(round_dir.iterdir()):
                if reviewer_dir.is_dir():
                    versions = _versions(reviewer_dir)
                    reviewers.append({"id": reviewer_dir.name,
                                      "label": versions[-1].get("label", reviewer_dir.name) if versions else reviewer_dir.name,
                                      "versions": versions})
        rounds.append({"round": number, "reviewers": reviewers})
    draft_versions = _versions(base / "draft")
    return {"rounds": rounds,
            "draft": {"versions": draft_versions, "latest": draft_versions[-1] if draft_versions else None}}
