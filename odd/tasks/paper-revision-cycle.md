# Paper revision cycle: journal reviews and base draft ingestion (release TBD)
Objective: a new `Revisions` tab in `smith ui` that ingests (1) the journal reviewers' reviews per round 1, 2 and 3 after submission, and (2) a base draft (paper, thesis or document) for the restructuring mode. Branch `feat/paper-revision-cycle`. Runner: `.venv/bin/python -m pytest`; UI: `npm test` and `npm run build` in `ui/`. Delivery: ordinary repository policy; no push.

## Specs
- S1: operator request, verbatim: «cargar o incluir las revisiones del paper por parte de expertos despues de enviar a revista, con control de ronda 1, ronda 2 y ronda 3.»
  - Each round is 1, 2 or 3. A reviewer's review is stored per round and per reviewer.
  - Accepted formats for reviews: PDF, MD, TXT.
  - Every upload is a new version. Earlier versions are never overwritten or deleted.
- S2: operator request, verbatim: «se deben ingestar tanto las revisiones de los jurados cuando existan en 1, como el borrador de paper, tesis o documento base en 2»
  - Phase 2 ingests a base draft: paper, thesis or document.
  - Accepted formats for the draft: PDF, TEX, MD, DOCX (operator choice: «para el tipo de paper los formatos mas completos»).
  - The draft is stored with its original, and its text is extracted to MD. Every upload is a new version.
- S3: operator request, verbatim: «la pestaña debe aparecer en el tablero que usamos en smith cuando lanzamos smith ui, el mismo con el que el usuario interactua»
  - The tab lives in the dashboard `smith ui` serves: `skills/_core/command_center/static/index.html` (the legacy board), with its panel in `static/revisions-panel.js`, next to the PDF Preview tab.
  - The React app in `ui/` is not served by `smith ui` by default, so it is not the target.
- S4: extraction is honest. Text is extracted with `pdftotext` for PDF and `pandoc` for TEX, MD and DOCX. A missing tool or a failed extraction returns a typed status (`tool_missing`, `failed`, `unsupported`), never a silent empty text.
- S5: analysis of each review against the judge's latest round: a lexical crosswalk (`basis: lexical`), refined by the `revision-analyst` agent, whose verdicts (`covered`, `partly covered`, `new`, `not a concern`) label the observations they cover `basis: semantic`. Each verdict needs a reason and a quote that appears word for word in the observation or the cited revision; verdicts for another judge round are stale and ignored. An iterable improvement plan (add, edit, drop, approve; history kept), iteration snapshots created on approval, a submission snapshot recorded once, and a structural evaluation of the base draft with a paper-type suggestion. Not yet: the style, AI-use and approval judges, and running the downstream phases (problem tree, hypotheses, experiments, PDF) from an approved iteration; approval lists them as `next_steps`.
- S7: the base draft is judged on style (higher is better), AI use (likelihood of model-written passages, higher is riskier) and approval (higher is better), each with a reason and a quote the draft contains, plus a final verdict (approve, revise, reject). The `draft-judge` agent (skill `draft-evaluation`) writes the scores; `draft_judgment` validates them and adds the improvements to the revision plan, which the operator approves. Scores for an older draft are stale.
- S6: writes are contained. Reviewer labels are slugged; the server never trusts a client path; uploads are capped at 20 MiB.

## Tasks
| ID | Specs | Route | Status | Evidence |
| --- | --- | --- | --- | --- |
| T1 | S1, S4, S6 | inline (one understood module) | pending | `skills/_core/command_center/paper_revisions.py`, tests |
| T2 | S2, S4, S6 | inline | pending | draft ingestion in the same module, tests |
| T3 | S1, S2 (API) | inline | pending | `GET /api/revisions`, `POST /api/revisions/review`, `POST /api/revisions/draft`, tests |
| T4 | S3 | inline | done | `static/revisions-panel.js`, `static/index.html` (nav, pane, script, refresh), `static/i18n/{en,es}.js`, `tests/command-center-revisions-panel.test.mjs`, `tests/test_command_center_revisions_panel.py` |
| T6 | S5 | inline | done | `skills/_core/command_center/revision_cycle.py`, endpoints under `/api/revisions/*`, CLI `python -m skills._core.command_center.revision_cycle`, tests `test_revision_cycle*.py` |
| T5 | S3 (bundle) | dropped | n/a | Not needed: the legacy board is plain HTML and JS. A `vite build` would replace the shipped index.html and break the static export |
| T8 | S7 | inline | done | `skills/_core/command_center/draft_judgment.py`, `skills/draft-evaluation/`, `.claude/agents/draft-judge.md`, `server.py` (`/api/revisions/draft-judgment`, judgment in `draft-evaluation`), `static/revisions-panel.js`, tests `test_draft_judgment*.py`, `test_draft_evaluation_skill.py` |
| T7 | S5 | inline | done | `skills/revision-cycle/` (SKILL.md, objective.py), `.claude/agents/revision-analyst.md` (stretch `judged`, bound to the skill, projected to the other harnesses), `revision_cycle.py` (`semantic_packet`, `check_semantic`, `analyze_round`, plan), `state_extractor.AGENT_STAGES` (audit), tests `test_revision_semantic.py`, `test_revision_cycle_skill.py`; pins updated in `test_papersmith_generators.py` and `test_agents_view_review.py` |

## Log
- L1 (2026-11-29), operator's original request, verbatim: «explora como construir un panel despues del panel previsualizacion pdf que permita: 1) cargar o ibcluir las revisiones del paper por parte de expertos despues de enviar a revista, con control de ronda 1, ronda 2 y ronda 3. sw debe analizar la revision de cada jurado, cotejarla con la revision final del juez smith, y proponer un plan de mejora. ese plan de poder iterarse fon el usuario por terminal cli o ppr el panel de smith ui, y al aprobarlo, debe crearse una nueva iteracion del paper, sin borrar las anteriores y la del envio ... 2) el usuario podra iniciar un proyecto smith pero modo evaluacion reestructuracion. en ese caso tendremos un birrador de paper, tesis, dociemnto base y el usuario indicara donde encotnrarlo.»
- L2 (2026-11-29): operator confirmed the tab in `ui/`, the ingestion of jury reviews per round and the base draft, and the draft formats PDF, TEX, MD and DOCX.
- L3 (2026-11-29): scope of this slice is S1-S4 and S6. S5 (analysis, plan, iterations, judges) follows in later slices.
- L4 (2026-11-29), operator's correction, verbatim: «la pestaña debe aparecer en el tablero que usamos en smith cuando lanzamos smith ui, el mismo con el que el usuario interactua». The React tab built earlier in `ui/` was discarded as unused; S3 now targets the legacy board.
- L5 (2026-11-29), operator's request, verbatim: «continua con los pendientes». Implemented S5 as listed above; the semantic judges and the downstream cascade remain to be built.
- L6 (2026-11-29), operator's answer to the proposal to judge the reviews semantically with an agent, verbatim: «si». Implemented T7: the `revision-analyst` agent writes the verdicts, and the module validates them.
- L7 (2026-11-29): the 24 failures of the agent contract tests came from `revision-analyst` without a skill. The operator chose option 1, a skill with its own objective and stage: `skills/revision-cycle` declares the flow and the agent is bound to it, mapped to the audit stage.
- L8 (2026-11-29), operator's request, verbatim: «ataca los pendientes en el orden que propones». Order: commit (done, two work units), draft judges (T8), restructuring mode, browser check.
