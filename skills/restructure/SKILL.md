---
name: restructure
description: "Trigger: a base draft the operator already wrote must be rebuilt around its problem tree, hypotheses and experiments. Writes each section from the draft's reconstruction, keeping only what the operator approves."
---

# Restructure

The restructure line rebuilds a base draft the operator already wrote. Its problem
tree, hypotheses and experiments become the paper's sections, in `sections-restructure/`.
The draft is reconstructed beforehand by `draft-evaluation`
(`.papersmith/revisions/draft-evaluation/artifacts.json`); this skill reads that
reconstruction and never invents an element the draft does not state.

## Why this skill was invoked, and where it has to arrive

**Why this skill was invoked, and where it has to arrive.** Declared here and in
`skills/restructure/objective.py`, held equal by a test. A rebuilt section is not
finished because it was written: it is finished when the operator has approved it,
and a section written from an element with no quote is refused.

**Purpose:** rebuild a base draft the operator already wrote around its problem tree,
its hypotheses and its experiments, each section approved by the operator before it
is written.

| Stage | Establishes | Behind you when |
| --- | --- | --- |
| `read` | The base draft and its reconstruction (artifacts.json from draft-evaluation) are read, and every element of the reconstruction has a quote from the draft or an unclear entry | the reconstruction is missing, or an element has neither a quote nor an unclear entry |
| `rebuilt` | The problem tree, the hypotheses and the experiments are written as the sections of sections-restructure/, each element carrying its quote or its unclear marker | a section is missing, or the rebuild step refused an element without a quote or an unclear entry |
| `approved` | Every rebuilt section is approved by the operator and archived, so the paper's sections are the approved ones and nothing else | this is the arrival; it is behind nobody |

**Arrival:** every rebuilt section of the base draft approved by the operator, each
element carrying a quote from the draft or an unclear marker, and nothing written that
the operator did not approve.

**Human stops:** approving each rebuilt section, because it becomes part of the paper;
launching the paper, which the operator decides under ordinary repository policy.

## The procedure

1. `read`: confirm `.papersmith/revisions/draft-evaluation/artifacts.json` exists and
   that every element has a quote from the draft or an `unclear` entry. A missing
   reconstruction is reported, not rebuilt from memory of the draft.
2. `rebuilt`: write the sections in order: `04-problem-tree.md`, then `05-hypotheses.md`,
   then `06-methods.md` (the experiments) and `07-results.md`. Each element carries its
   quote. Run `python -m skills._core.command_center.restructure_rebuild --root <dir> rebuild-check`
   until it prints `ok: true`; a refusal names its code and the element, and that element
   goes back to the draft's reconstruction, never into the section.
3. `approved`: present each section to the operator. The operator approves it or
   asks for a change; an approved section is archived, and a changed one is rebuilt
   and presented again. Nothing is written into `paper/` before its approval.

The judgement of the reconstruction is delegated to `draft-evaluation`; this skill
does not re-judge the draft's style, AI use or approval.
