Objective: stage D of the 2026-11-28 efficiency audit — remove duplicated agent doctrine (walk agents) and overlapping agent work (figure checks) without losing quality, on Claude Code, OpenCode, Pi and Antigravity.
Branch: feat/efficiency-stage-d (from main 6b2c57f5) · Delivery: ask-on-risk · Runner: `TMPDIR=<non-hidden home dir> .micromamba/envs/papersmith/bin/pytest -n 8 --dist loadfile` + `npm run -s test:node` + `scripts/sync-repo-harness.py --check`

## Specs

- S1 — Walk agents: `experiments-walk` and `implementation-walk` are ~90% identical (the audit counted 218 of ~240 lines) and drifted once already (the rehearsal contradiction fixed in stage A). Their shared procedure lives in ONE file both agents read; each agent file keeps only its description, frontmatter, its `Skill:` line first, its slice references, the per-skill differences (stage references for proposal-implementation; "experiments tree" vs "product tree") and the blocks tests require to be copied in every agent. Agent names, stretches, arrivals and every caller (phase maps, office desks, delegation phrases) stay unchanged.
- S2 — Figure checks: `figure-auditor` repeats `figure-visual-reviewer`'s visual judgment (overlaps, legibility; figure-auditor.md:59-79 applies the figure-review checklist). Each check gets one owner: `figure-auditor` keeps the deterministic `figure audit`/`measure` work and its verdict, `figure-visual-reviewer` owns the visual pass; nothing either checks today goes unchecked.
- S3 — Projections regenerated; every test passes; `tests/test_skill_read_budget.py` still holds.

## Tasks

- [ ] D1 — S1 shared walk procedure · route: delegated (parallel writer) · Risk: item 3 (agent prompts four harnesses consume) · commit: —
- [ ] D2 — S2 one owner per figure check · route: delegated (parallel writer) · Risk: item 3 · commit: —

## Log

- L1 (2026-11-28, user, verbatim): "realiza una revision exahustiva del los proceos en smith, tienpos de ejecucion en cada fase, errores o reprocesos que hemos cometidos en proyectos usando smith (mira proyectos y engram para ver proyectos) revisa cada agentr dentro de smith y cada skill, mira si debemos depurar o quitar agentes o skills, o mejorarlas con tu skill creator, buscamos eficiencia sin perder calidad"
- L2 (2026-11-28, user, verbatim): "dale y luego continua con etapa D" — after stage C closed; stage D was described as merging the walk agents and the figure agents.
- L3: Design choice (parent): the walk "merge" is one shared procedure file rather than a renamed single agent, because a rename ripples through phase maps (state_extractor.py:208,211, phase_actions.py:154), office desks, delegation phrases, generated flow diagrams and tests for a maintenance-only gain; the runtime cost per spawn is about the same either way. The publish-agent merge (72% overlap) stays out: its gain is small and it needs the arrival test reworked.
