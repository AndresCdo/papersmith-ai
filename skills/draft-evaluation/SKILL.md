---
name: draft-evaluation
description: "Trigger: a base draft (paper, thesis or document) was uploaded and must be judged before it is revised. Scores style, AI use and approval chances, gives a final verdict, and adds the improvements to the revision plan the operator approves."
---

# Draft evaluation

A base draft the operator uploads in the Revisions tab (or `revision_cycle` ingestion)
is judged on three dimensions by the `draft-judge` agent: style (higher is better),
AI use (the likelihood that passages were model-written, so higher is riskier) and
approval (the chance the draft is accepted, higher is better). The final verdict is
`approve`, `revise` or `reject`, each with a reason.

## Why this skill was invoked, and where it has to arrive

**Why this skill was invoked, and where it has to arrive.** Declared here and in
`skills/draft-evaluation/objective.py`, held equal by a test. A draft's structure is
not its quality: the structural evaluation says which sections exist, and this skill
says whether the text is good enough to approve.

**Purpose:** judge an uploaded base draft on its style, its AI use and its approval
chances, with a final verdict and the improvements the operator approves.

| Stage | Establishes | Behind you when |
| --- | --- | --- |
| `read` | The draft's text is extracted and its structure recorded, so every judgement has the text in front of it | the draft has no extracted text, or its extraction failed |
| `judged` | Style, AI use and approval are each judged with a score, a reason and a quote the draft contains, and a final verdict is recorded | a judgement is missing, or the scores were refused with their problems listed |
| `reconstructed` | The problem tree and the hypotheses the draft states are recovered, each with a quote, and every part it leaves out is named as unclear with a reason | a recovered element has no quote from the draft, or a part the draft lacks is not named as unclear |
| `planned` | The improvements the judges name are in the revision plan, where the operator approves them with the rest | this is the arrival; it is behind nobody |

**Arrival:** the base draft judged on style, AI use and approval with a final verdict,
and its improvements in the plan the operator approves.

**Human stops:** approving the plan, which decides what changes in the paper; acting
on the final verdict, which is the operator's call.

## The procedure

1. `read`: the draft must have text. Check `evaluate-draft` in the revision cycle: a
   draft whose text was not extracted is reported, not judged.
2. `judged`: run `draft-packet`, which writes `.papersmith/revisions/draft-evaluation/packet.json`.
   The judging delegates to the `draft-judge` agent. Measure this before delegating: the
   packet exists and its `text` is not empty. The agent writes
   `.papersmith/revisions/draft-evaluation/scores.json`; run `draft-check` until its status
   is `applied`. Scores for an older draft version are stale and never applied.
3. `reconstructed`: the same agent writes `.papersmith/revisions/draft-evaluation/artifacts.json` with the
   central problem, causes, pillars and hypotheses the draft states, each with a quote, and an `unclear`
   list for every part the draft does not state. Run `artifacts-check` until its status is `applied`.
4. `planned`: run `draft-plan`. It adds each improvement to the revision plan once; the
   operator approves the plan with `plan-approve`.

Commands print JSON: `{"ok": true, "result": ...}` or `{"ok": false, "code", "message"}`.

## When a delegated agent cannot be spawned

The judging is defined in full by its own agent file: `.claude/agents/draft-judge.md`.
When that agent cannot be spawned (the harness has no sub-agent mechanism, the agent is
not registered in this session, or the spawn fails), perform the judging inline: read that
file and follow it as written, writing the same scores file. Its `tools:` line still bounds
the work: it judges and writes the scores file, and never edits the draft, the plan or the paper.
Say in the reply that the judging ran inline and why the agent could not be spawned.
