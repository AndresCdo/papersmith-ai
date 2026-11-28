# Update notice and guidance search

Objective: smith tells users when a newer release is on PyPI, and agents can search every ingested paper at once with provenance.
Branch: feat/update-notice-and-guidance-search. Delivery: ask-on-risk. Runner: `.micromamba/envs/papersmith/bin/python -m pytest` with `TMPDIR` set to a non-hidden `mktemp -d -p ~ psm-XXXX` directory (/tmp is over quota).

## Specs

- S1 (update notice) — "explora luego que podemos hacer paea que smith sugiera a los usuarios hacer la actualizacion cuando se lanza un nuevo release". Accepted proposal: `smith status`, `smith doctor` and `smith ui` read the latest release from `https://pypi.org/pypi/papersmith-ai/json` at most once a day; silent without network; opt-out; the suggested command matches how smith was installed (pipx, uv tool, pip, git checkout); the dashboard shows a badge.
  - Acceptance: a newer PyPI version than `papersmith.__version__` yields a notice naming both versions and the channel's upgrade command plus `smith upgrade` for workspaces; equal/older/pre-release yields nothing; network failure, timeout (<= 2 s) or malformed JSON yields nothing and never changes the exit code; cache at `$XDG_CACHE_HOME/papersmith/latest.json` (default `~/.cache/papersmith/latest.json`) is reused for 24 h; `PAPERSMITH_NO_UPDATE_CHECK=1` or `CI` set disables any network call; `smith status --json` carries an optional `update` field; tests never hit the network.
- S2 (guidance search, first RAG slice) — "explora, si vale la pena implementar un estrategia rag, usando grafos y neo4j que permita aprovechar los docuemntos del mcp tipo banco proyectos, como el bancolia y con los papers ingestados del sota, para que le sea mas eficiente a smith proponer ideas, mejorar la redaccion del paper, construir la matematica, el codigo". Accepted recommendation: no GraphRAG/Neo4j; a stdlib SQLite FTS5/BM25 section index over `guidance/` with provenance, a CLI and an MCP tool, and agents pointed at it and at `papersmith.ingest_fragment`.
  - Acceptance: index built from each ingested paper's Markdown via `paper_guidance.segment_markdown`; stored at `.papersmith/guidance.fts.sqlite`; rebuilt incrementally when a paper's Markdown changes; each hit returns paper folder, section heading, byte range, page when known, BM25 score and a short snippet; all-words query first, any-word fallback when it returns nothing; substring fallback when SQLite lacks FTS5; MCP tool `papersmith.guidance_search` (read-only); `paper-reviewer`, `paper-replicator` and `section-grounding-auditor` name the search and `papersmith.ingest_fragment`, and state that a hit is a candidate only: the verbatim-quote verifiers still decide.

## Tasks

- T1 — S1 — delegated (parallel writer A, disjoint surface) — status: done — commit: 0c1d8a0e
- T2 — S2 — delegated (parallel writer B, disjoint surface) — status: done — commit: this slice (feat(ingestion))
- T3 — S1-S2 — inline (parent: harness projections, CHANGELOG, seam suite) — status: done — commit: this slice (feat(ingestion))

## Log

- L1 (2026-11-28, user, verbatim): "dale" — answering "¿Mergeo y hago push de `feat/efficiency-followups` y luego implemento el aviso de versión nueva y el primer paso del índice local?"
- L2: route evidence — T1 and T2 are independent units of behavior with disjoint edit surfaces, each several files and well over 100 lines, launched together: Writer trigger (a). Risk: T1 none of items 1-6 beyond an added optional JSON field (not high risk); T2 adds an MCP tool and a CLI (additions, not high risk).
- L3: evidence — writer A: tests/test_update_check.py 35 passed; writer B: 23 passed (RED observed first); real PyPI smoke: 0.87.0 current → no notice, faked 9.9.0 cache → status note and doctor WARN with the clone command, opt-out → "not checked". Guidance search smoke on a copy of qmleegV2: 66 papers, 2,378 sections, cold build 0.30 s, query 0.05 s. Seam suite (-n 8): 12422 passed, 2 failed — the known release-version test and `test_the_toy_targets_left_nothing_behind`, which passes alone (15 passed; parallel-run interference).
