Objective: stage C of the 2026-11-28 efficiency audit — every skill file an agent loads fits one read of every harness (Pi/OpenCode 50 KB, Claude ~25k tokens), by splitting oversized skills into a core plus `references/` slices, with nothing lost and quality unchanged, on Claude Code, OpenCode, Pi and Antigravity.
Branch: feat/efficiency-stage-c (from main ea3d6aed) · Delivery: ask-on-risk · Runner: `TMPDIR=<non-hidden home dir> .micromamba/envs/papersmith/bin/pytest -n 8 --dist loadfile` + `npm run -s test:node` + `scripts/sync-repo-harness.py --check`

## Specs

- S1 — Every `skills/*/SKILL.md` and `skills/*/references/*.md` is at most 51,200 bytes (`tests/test_skill_read_budget.py`). Over budget at the start: proposal-implementation SKILL.md 267,182 and references/usage.md 177,157; remote-execution 185,894; skill-audit 72,627; experimental-deliberation 69,794; proposal-deliberation 59,382; experimental-implementation 51,891.
- S2 — Pure move, the B1 pattern: each moved range goes verbatim into one reference file, a `Section reference:` (or existing `Stage reference:`) line stands where it was, `tests/skill_text.py` expands it, and tests that pin raw SKILL.md text read the expanded text; no rule is reworded or lost (a containment check per skill).
- S3 — Each agent bound to a split skill names only the slices it applies, keeps its `Skill:` line first and is never told to load the whole skill; projections regenerated for OpenCode, Pi and Antigravity.
- S4 — Change-log prose with nothing for an agent to do (e.g. remote-execution's "used to claim", "The retired … before this change") may move to a reference that no agent is pointed at, never deleted.

## Tasks

- [ ] C0 — S1 acceptance test `tests/test_skill_read_budget.py` · route: inline · commit: —
- [ ] C1 — proposal-implementation (SKILL.md + references/usage.md) and its agents (implementation-build, implementation-walk, paper-replicator) · route: delegated (parallel writer) · Risk: item 3 (agent prompts four harnesses consume) · commit: —
- [ ] C2 — remote-execution SKILL.md (no agent edits; report agent pointers) · route: delegated (parallel writer) · Risk: item 3 · commit: —
- [ ] C3 — proposal-deliberation + experimental-deliberation and their agents (deliberation-publish, experimental-publish, experimental-validation) · route: delegated (parallel writer) · Risk: item 3 · commit: —
- [ ] C4 — experimental-implementation + skill-audit and their agents (experiments-build, experiments-walk, experiments-reviewer, audit-report) · route: delegated (parallel writer) · Risk: item 3 · commit: —

## Log

- L1 (2026-11-28, user, verbatim): "realiza una revision exahustiva del los proceos en smith, tienpos de ejecucion en cada fase, errores o reprocesos que hemos cometidos en proyectos usando smith (mira proyectos y engram para ver proyectos) revisa cada agentr dentro de smith y cada skill, mira si debemos depurar o quitar agentes o skills, o mejorarlas con tu skill creator, buscamos eficiencia sin perder calidad"
- L2 (2026-11-28, user, verbatim): "continua" — after the stage B close listed stage C (split proposal-implementation 267 KB and remote-execution 185 KB) as pending.
- L3: Scan at branch start found seven files over budget (S1). C0 RED observed. Units run in parallel with disjoint edit surfaces; the parent owns git, `tests/skill_text.py`, `tests/test_skill_read_budget.py` and the projection sync.
