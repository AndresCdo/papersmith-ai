#!/usr/bin/env python3
"""Search every ingested paper at once: a BM25 section index over `guidance/`.

The papers are the ones `paper_guidance.ingested_papers` finds
(`guidance/<root>/<paper>/<paper>.md`); each one is cut into sections with
`paper_guidance.segment_markdown`, and every section is a row of a SQLite FTS5
table at `<root>/.papersmith/guidance.fts.sqlite`. That file is a derived
cache: delete it and the next run rebuilds it.

    build   index the papers whose Markdown changed (sha256), drop the papers
            that disappeared, leave the rest untouched
    search  refresh the index when stale, then rank sections by BM25

Every hit carries its provenance: the paper folder, the heading path, the
byte range of the section in the Markdown, its page when the paper has page
markers (else null), the score (higher is better) and a short snippet. The
query is tokenized to words and every word is quoted, so FTS5 syntax in the
query is plain text. All words must match first; when none does, any word
may (`"mode": "any"`). A SQLite without FTS5 (or
`PAPERSMITH_GUIDANCE_NO_FTS5=1`) scans the same sections by substring with
the same result shape (`"mode": "substring"`).

A hit is a candidate, never evidence: read the fragment with
`pdf_fragment.py` (MCP `papersmith.ingest_fragment`) and let the verbatim-
quote verifiers decide whether a quote holds. Stdlib only, no network.

Usage:
    python guidance_index.py build [--root .] [--json]
    python guidance_index.py search "tangent space" [--root .] [--limit 10]
        [--paper <folder>] [--no-write] [--json]

`--no-write` never touches the workspace: a fresh index is opened read-only,
a stale or missing one is built in memory for this one query.

Exit codes: 0 found (or built), 1 nothing matched, 2 usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE.parents[1] / "paper-writing" / "scripts"))
import paper_guidance  # noqa: E402
import pdf_fragment  # noqa: E402

INDEX_RELPATH = Path(".papersmith") / "guidance.fts.sqlite"
SCHEMA_VERSION = "1"
DEFAULT_LIMIT = 10
SNIPPET_CHARS = 200
#: A section longer than this is cut at paragraph boundaries, so a hit points
#: at a passage rather than at a whole chapter.
MAX_CHUNK_BYTES = 4000
NO_FTS5_ENV = "PAPERSMITH_GUIDANCE_NO_FTS5"
_WORD = re.compile(r"\w+", re.UNICODE)


class UsageError(Exception):
    """The request cannot be answered as asked (exit 2)."""


# --------------------------------------------------------------------------- #
# Papers and their sections
# --------------------------------------------------------------------------- #


def discover(root: Path) -> dict[str, Path]:
    """`{workspace-relative paper folder: markdown path}` for every ingested paper."""
    guidance = paper_guidance.resolve_guidance_dir(None, forge_root=root)
    papers: dict[str, Path] = {}
    for entries in paper_guidance.ingested_papers(guidance).values():
        for entry in entries:
            markdown = Path(entry["markdown"])
            papers[markdown.parent.relative_to(root).as_posix()] = markdown
    return dict(sorted(papers.items()))


def _page_at(markers: list[tuple[int, int]], start: int, end: int) -> int | None:
    """The page a byte range starts on: the last marker at or before `start`,
    else the first marker inside the range."""
    before = [page for offset, page in markers if offset <= start]
    if before:
        return before[-1]
    inside = [page for offset, page in markers if start < offset < end]
    return inside[0] if inside else None


def _split(raw: bytes, start: int, end: int) -> list[tuple[int, int]]:
    """`[start, end)` cut at blank lines into pieces of at most MAX_CHUNK_BYTES
    (a single longer paragraph stays whole)."""
    pieces: list[tuple[int, int]] = []
    piece_start = cursor = start
    while True:
        gap = raw.find(b"\n\n", cursor, end)
        stop = end if gap < 0 else gap + 2
        if stop - piece_start > MAX_CHUNK_BYTES and cursor > piece_start:
            pieces.append((piece_start, cursor))
            piece_start = cursor
        cursor = stop
        if gap < 0:
            break
    pieces.append((piece_start, end))
    return [piece for piece in pieces if raw[piece[0]:piece[1]].strip()]


def sections(markdown: str) -> list[dict]:
    """Non-overlapping sections of one paper, each `{heading, byte_start,
    byte_end, page, body}`; the heading path joins the ancestors' titles."""
    raw = markdown.encode("utf-8")
    headings = paper_guidance.segment_markdown(markdown)["headings"]
    markers = [(len(markdown[:m.start()].encode("utf-8")), int(m.group(1)))
               for m in pdf_fragment._PAGE_MARKER.finditer(markdown)]
    spans: list[tuple[str, int, int]] = []
    first = headings[0]["byte_start"] if headings else len(raw)
    if first > 0:
        spans.append(("", 0, first))
    stack: list[dict] = []
    for index, heading in enumerate(headings):
        while stack and stack[-1]["level"] >= heading["level"]:
            stack.pop()
        stack.append(heading)
        end = headings[index + 1]["byte_start"] if index + 1 < len(headings) else len(raw)
        spans.append((" > ".join(item["title"] for item in stack), heading["byte_start"], end))
    rows = []
    for path, start, end in spans:
        for piece_start, piece_end in _split(raw, start, end):
            body = pdf_fragment._clean(raw[piece_start:piece_end].decode("utf-8"))
            if body:
                rows.append({"heading": path, "byte_start": piece_start, "byte_end": piece_end,
                             "page": _page_at(markers, piece_start, piece_end), "body": body})
    return rows


# --------------------------------------------------------------------------- #
# The index
# --------------------------------------------------------------------------- #


def fts5_available() -> bool:
    if os.environ.get(NO_FTS5_ENV):
        return False
    try:
        probe = sqlite3.connect(":memory:")
        probe.execute("CREATE VIRTUAL TABLE probe USING fts5(body)")
        probe.close()
        return True
    except sqlite3.Error:
        return False


def _engine(fts5: bool) -> str:
    return "fts5" if fts5 else "scan"


def _create(conn: sqlite3.Connection, fts5: bool) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS papers (
            folder TEXT PRIMARY KEY, markdown TEXT NOT NULL, sha256 TEXT NOT NULL,
            mtime_ns INTEGER NOT NULL, size INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY, folder TEXT NOT NULL, heading TEXT NOT NULL,
            byte_start INTEGER NOT NULL, byte_end INTEGER NOT NULL, page INTEGER,
            body TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS chunks_folder ON chunks(folder);
        """
    )
    if fts5:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING "
                     "fts5(heading, body, tokenize='unicode61 remove_diacritics 2')")
    conn.executemany("INSERT OR REPLACE INTO meta VALUES (?, ?)",
                     [("schema", SCHEMA_VERSION), ("engine", _engine(fts5))])


def _usable(conn: sqlite3.Connection, fts5: bool) -> bool:
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta"))
    except sqlite3.Error:
        return False
    return meta.get("schema") == SCHEMA_VERSION and meta.get("engine") == _engine(fts5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _plan(conn: sqlite3.Connection, papers: dict[str, Path]) -> tuple[list, list, list]:
    """(to index `[(folder, path, sha, stat)]`, touched `[(folder, stat)]`,
    removed folders) against what the index holds."""
    held = {row[0]: row[1:] for row in conn.execute(
        "SELECT folder, sha256, mtime_ns, size FROM papers")}
    to_index, touched = [], []
    for folder, path in papers.items():
        stat = path.stat()
        old = held.get(folder)
        if old and (old[1], old[2]) == (stat.st_mtime_ns, stat.st_size):
            continue
        digest = _sha256(path)
        if old and old[0] == digest:
            touched.append((folder, stat))
        else:
            to_index.append((folder, path, digest, stat))
    removed = sorted(set(held) - set(papers))
    return to_index, touched, removed


def _drop(conn: sqlite3.Connection, folder: str, fts5: bool) -> None:
    if fts5:
        conn.execute("DELETE FROM chunks_fts WHERE rowid IN "
                     "(SELECT id FROM chunks WHERE folder = ?)", (folder,))
    conn.execute("DELETE FROM chunks WHERE folder = ?", (folder,))
    conn.execute("DELETE FROM papers WHERE folder = ?", (folder,))


def _apply(conn: sqlite3.Connection, root: Path, plan: tuple, fts5: bool) -> None:
    to_index, touched, removed = plan
    for folder in removed:
        _drop(conn, folder, fts5)
    for folder, stat in touched:
        conn.execute("UPDATE papers SET mtime_ns = ?, size = ? WHERE folder = ?",
                     (stat.st_mtime_ns, stat.st_size, folder))
    for folder, path, digest, stat in to_index:
        _drop(conn, folder, fts5)
        try:
            markdown = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"Warning: skipped {folder}: {exc}", file=sys.stderr)
            continue
        conn.execute("INSERT INTO papers VALUES (?, ?, ?, ?, ?)",
                     (folder, path.relative_to(root).as_posix(), digest,
                      stat.st_mtime_ns, stat.st_size))
        for row in sections(markdown):
            cursor = conn.execute(
                "INSERT INTO chunks (folder, heading, byte_start, byte_end, page, body) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (folder, row["heading"], row["byte_start"], row["byte_end"], row["page"],
                 row["body"]))
            if fts5:
                # Only the section's own title is weighted: the ancestors'
                # titles would make every section of a paper match its title.
                conn.execute("INSERT INTO chunks_fts (rowid, heading, body) VALUES (?, ?, ?)",
                             (cursor.lastrowid, row["heading"].rpartition(" > ")[2], row["body"]))


def _counts(conn: sqlite3.Connection) -> tuple[int, int]:
    papers = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    return papers, chunks


def _report(conn: sqlite3.Connection, plan: tuple, fts5: bool, where: str) -> dict:
    papers, chunks = _counts(conn)
    return {"index": where, "engine": _engine(fts5), "papers": papers, "chunks": chunks,
            "reindexed": [item[0] for item in plan[0]],
            "unchanged": papers - len(plan[0]), "removed": plan[2]}


def build(root: Path, fts5: bool | None = None) -> tuple[sqlite3.Connection, dict]:
    """Bring the persisted index up to date; return it open, with the report."""
    fts5 = fts5_available() if fts5 is None else fts5
    path = root / INDEX_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    papers = discover(root)
    conn = sqlite3.connect(path, timeout=30)
    if not _usable(conn, fts5):
        conn.close()
        path.unlink(missing_ok=True)  # a derived cache of another schema or engine
        conn = sqlite3.connect(path, timeout=30)
    with conn:
        _create(conn, fts5)
        plan = _plan(conn, papers)
        _apply(conn, root, plan, fts5)
    return conn, _report(conn, plan, fts5, "persisted")


def open_read_only(root: Path, fts5: bool | None = None) -> tuple[sqlite3.Connection, str]:
    """A fresh persisted index opened read-only, else one built in memory."""
    fts5 = fts5_available() if fts5 is None else fts5
    papers = discover(root)
    path = root / INDEX_RELPATH
    if path.is_file():
        try:
            conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
            if _usable(conn, fts5):
                to_index, _touched, removed = _plan(conn, papers)
                if not to_index and not removed:
                    return conn, "persisted"
            conn.close()
        except sqlite3.Error:
            pass
    conn = sqlite3.connect(":memory:")
    with conn:
        _create(conn, fts5)
        _apply(conn, root, _plan(conn, papers), fts5)
    return conn, "memory"


# --------------------------------------------------------------------------- #
# Search
# --------------------------------------------------------------------------- #


def terms(query: str) -> list[str]:
    """The query's words, deduplicated in order; FTS5 syntax is never kept."""
    seen: list[str] = []
    for word in _WORD.findall(query.casefold()):
        if word not in seen:
            seen.append(word)
    return seen


def _match(words: list[str], joiner: str) -> str:
    return joiner.join('"' + word.replace('"', '""') + '"' for word in words)


def snippet(body: str, words: list[str]) -> str:
    text = re.sub(r"\s+", " ", body).strip()
    folded = text.casefold()
    positions = [folded.find(word) for word in words if folded.find(word) >= 0]
    start = max(0, min(positions) - SNIPPET_CHARS // 4) if positions else 0
    piece = text[start:start + SNIPPET_CHARS]
    return ("…" if start else "") + piece + ("…" if start + SNIPPET_CHARS < len(text) else "")


def _filter_clause(folders: list[str] | None) -> tuple[str, list]:
    if folders is None:
        return "", []
    return f" AND c.folder IN ({','.join('?' * len(folders))})", list(folders)


def _fts_search(conn, words, joiner, limit, folders) -> list[tuple]:
    clause, params = _filter_clause(folders)
    return conn.execute(
        "SELECT c.folder, p.markdown, c.heading, c.byte_start, c.byte_end, c.page, "
        "-bm25(chunks_fts, 2.0, 1.0) AS score, c.body FROM chunks_fts "
        "JOIN chunks c ON c.id = chunks_fts.rowid JOIN papers p ON p.folder = c.folder "
        f"WHERE chunks_fts MATCH ?{clause} ORDER BY score DESC, c.id LIMIT ?",
        [_match(words, joiner), *params, limit]).fetchall()


def _scan_search(conn, words, need_all, limit, folders) -> list[tuple]:
    clause, params = _filter_clause(folders)
    scored = []
    for row in conn.execute(
            "SELECT c.folder, p.markdown, c.heading, c.byte_start, c.byte_end, c.page, c.id, "
            "c.body FROM chunks c JOIN papers p ON p.folder = c.folder WHERE 1 = 1"
            f"{clause}", params):
        text = row[7].casefold()
        counts = [text.count(word) for word in words]
        if (all(counts) if need_all else any(counts)):
            scored.append((float(sum(counts)), row[6], row))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [(*row[:6], score, row[7]) for score, _id, row in scored[:limit]]


def _resolve_paper(conn: sqlite3.Connection, paper: str | None) -> list[str] | None:
    if paper is None:
        return None
    wanted = paper.strip().strip("/")
    held = [row[0] for row in conn.execute("SELECT folder FROM papers ORDER BY folder")]
    chosen = [folder for folder in held if folder == wanted or folder.endswith("/" + wanted)
              or folder.startswith(wanted + "/")]
    if not chosen:
        raise UsageError(f"no ingested paper matches --paper {paper!r}")
    return chosen


def search(conn: sqlite3.Connection, query: str, *, limit: int = DEFAULT_LIMIT,
           paper: str | None = None, fts5: bool | None = None) -> dict:
    fts5 = fts5_available() if fts5 is None else fts5
    words = terms(query)
    if not words:
        raise UsageError(f"the query {query!r} holds no searchable word")
    if limit < 1:
        raise UsageError("--limit must be positive")
    folders = _resolve_paper(conn, paper)
    result: dict = {"query": query, "terms": words, "engine": _engine(fts5)}
    if fts5:
        rows = _fts_search(conn, words, " ", limit, folders)
        result["mode"] = "all"
        if not rows and len(words) > 1:
            rows = _fts_search(conn, words, " OR ", limit, folders)
            result["mode"] = "any"
            result["note"] = "no section holds every word; ranked sections holding any word"
    else:
        rows = _scan_search(conn, words, True, limit, folders)
        result["mode"], result["matched"] = "substring", "all"
        if not rows and len(words) > 1:
            rows = _scan_search(conn, words, False, limit, folders)
            result["matched"] = "any"
            result["note"] = ("SQLite FTS5 unavailable: substring scan; no section holds "
                              "every word, so sections holding any word are listed")
    result["hits"] = [
        {"paper": folder, "markdown": markdown, "heading": heading, "byte_start": start,
         "byte_end": end, "page": page, "score": round(float(score), 4),
         "snippet": snippet(body, words)}
        for folder, markdown, heading, start, end, page, score, body in rows
    ]
    result["papers_indexed"] = _counts(conn)[0]
    return result


# --------------------------------------------------------------------------- #
# Command line
# --------------------------------------------------------------------------- #


def _print_hits(result: dict) -> None:
    if "note" in result:
        print(f"[{result['note']}]")
    for hit in result["hits"]:
        page = f" p.{hit['page']}" if hit["page"] is not None else ""
        print(f"{hit['score']:>8.3f}  {hit['paper']}{page}  [{hit['byte_start']}:{hit['byte_end']}]"
              f"  {hit['heading'] or '(before the first heading)'}\n          {hit['snippet']}")


def main(argv: list[str] | None = None) -> int:
    # One usage row: the skill-audit probe reads the flag roster from it.
    os.environ.setdefault("COLUMNS", "240")
    parser = argparse.ArgumentParser(description="Search every ingested paper's sections (BM25).")
    sub = parser.add_subparsers(dest="command", required=True)
    build_p = sub.add_parser("build", help="index the changed papers, drop the removed ones")
    build_p.add_argument("--root", default=".", help="the workspace root")
    build_p.add_argument("--json", action="store_true", help="answer as JSON")
    search_p = sub.add_parser("search", help="rank sections of every ingested paper")
    search_p.add_argument("query", help="words to look for; search syntax is read as text")
    search_p.add_argument("--root", default=".", help="the workspace root")
    search_p.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="most hits returned")
    search_p.add_argument("--paper", help="only this paper folder (or its name, or its topic)")
    search_p.add_argument("--no-write", action="store_true",
                          help="never write the index; build it in memory when stale")
    search_p.add_argument("--json", action="store_true", help="answer as JSON")
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"Usage error: --root {args.root} is not a directory.", file=sys.stderr)
        return 2
    fts5 = fts5_available()
    try:
        if args.command == "build":
            conn, report = build(root, fts5)
            conn.close()
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=1))
            else:
                print(f"{report['papers']} papers, {report['chunks']} sections "
                      f"({len(report['reindexed'])} re-indexed, {len(report['removed'])} removed)"
                      f" in {INDEX_RELPATH}")
            return 0
        if args.no_write:
            conn, where = open_read_only(root, fts5)
        else:
            conn, _report_unused = build(root, fts5)
            where = "persisted"
        try:
            result = search(conn, args.query, limit=args.limit, paper=args.paper, fts5=fts5)
        finally:
            conn.close()
    except UsageError as exc:
        print(f"Usage error: {exc}", file=sys.stderr)
        return 2
    except sqlite3.Error as exc:
        print(f"Error: the index at {INDEX_RELPATH} cannot be used ({exc})", file=sys.stderr)
        return 2
    if not result["hits"]:
        print(f"Not found: no ingested paper section holds {args.query!r} "
              f"({result['papers_indexed']} papers indexed)", file=sys.stderr)
        return 1
    result["index"] = where
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        _print_hits(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
