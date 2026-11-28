### 2. Build one `EditAction` per resolved locus

| Kind | Fields | Notes |
| --- | --- | --- |
| `replace` | `targetEntryId`, `replacementText` | The default for a rewritten paragraph, definition, or block. |
| `insert` | `anchorEntryId`, `position` (`before`\|`after`\|`inside_start`\|`inside_end`), `content` | Adds new content at a resolved anchor. |
| `delete` | `targetEntryId`, `instructionEvidence`, `reason` | Removes the resolved target. |
| `move` / `copy` | `sourceEntryIds` (one entry), `destinationAnchorId`, `position`, `moveMode` (`LITERAL`\|`ADAPTIVE`), `removeSource`, `cleanupLevel`, `transformedContent`? | A relocation. |

For `move`/`copy`: the kind, source, destination, and position are whatever the user's own instruction asked for — you review and refute them, you do not invent them. A `LITERAL` relocation carries the source content byte-for-byte (omit `transformedContent`). An `ADAPTIVE` relocation (the moved/copied text must be reworded to fit its new context) requires you to supply that reworded text yourself in `transformedContent` — never leave it to the engine, and never fabricate wording you have no basis for.

**Never alter text you were not authorized to touch.** For every kind, everything outside the declared locus is left completely untouched — this is enforced by the engine, not by convention.

**Keep your replacement/inserted content well-formed Markdown, or the engine will reject it.** The candidate validator refuses a successor that fuses or malforms Markdown/display blocks (`successor-markdown-block-safety`). Concretely, when you write `replacementText`/`content`:
- **Preserve block-boundary blank lines.** End a block-scoped replacement with the same trailing blank-line separation the original block had, so it does not fuse with the following block (e.g. a section body that ends before the next `## ` heading keeps its terminating `\n\n`).
- **Display math is its own block.** Write a `$$ … $$` display equation on its own lines with blank lines around it — never inline inside a prose sentence — and keep every `$$` balanced and every LaTeX command well-formed. Inline or unbalanced display math is rejected.
- Patch only complete Markdown blocks; do not cut a replacement off mid-block.
- **Every ATX heading stands on its own line.** A `#`–`######` marker followed by a space anywhere else on a line is refused as `atx-heading-standalone`. A marker inside a backtick code span (`` `## Results` ``) is text, not a heading, and passes, and so does a backslash-escaped one (`\## Results`), which a Markdown reader prints as text.
- **Label a section you want tracked downstream.** `proposal-implementation`'s `verify` reports which sections moved between two revisions, keyed by the label a heading starts with: a number (`## 3. Formulation`), a dotted number (`### 3.1 Kernel`) or an identifier (`### O1. Objective`), as defined once in `skills/_core/conventions/sections.json`. Keep a section's label unchanged across revisions; a heading with no label is reported as part of the labelled section around it.
If the engine returns `successor-markdown-block-safety` or `atx-heading-standalone`, the fix is a well-formed replacement (fix the spacing / make the equation a standalone block / put the heading on its own line), never a workaround. The preview runs the accept turn's own pre-publish validation, so either refusal arrives at the preview as `CANDIDATE_VALIDATION_FAILED`, before any acceptance token is issued, with `nextAction: "repair_candidate"` and one blocker naming the rule, its message and its repair step.

#### The canonical form: how this document spells mathematics

Every byte you send the engine — `replacementText`, `content`, `transformedContent` — obeys these. They are what makes the `.md` render, and the engine now blocks a candidate that breaks any of them (`mathCanonicalForm`).

1. **Inline math is `$…$`**, opened and closed on the same line. Never `\(…\)`.
2. **Display math is `$$` alone on its own line**, opening and closing, with a blank line before and after the block. Never `$$…$$` inside a prose line. Never `\[…\]`. (A LaTeX line break with spacing, `\\[1em]`, is not a delimiter and is fine.)
3. **Notation is LaTeX commands, never Unicode glyphs**: `\varepsilon` not `ε`, `\sum` not `∑`, `\leq` not `≤`, `\mathcal L` not `ℒ`, `\infty` not `∞`. Checked inside math delimiters, where notation lives; prose may be any Unicode it needs.
4. **Numbering is `\tag{N}`**; cite in the document's own prose form, `(Ec. N)`. A citation whose tag does not exist blocks the candidate.
5. **Chat rendering is a view, never a source.** See [Showing mathematics in chat](#showing-mathematics-in-chat) — Unicode belongs in what you say to the user, never in a byte the engine stores. Rule 3 enforces this: a leaked glyph fails the candidate.

#### Removing mathematics requires saying so

The preview returns a `mathDelta`: which mathematical atoms — display equations, inline math, `\tag` values, LaTeX macros, `(Ec. N)` citations — existed before and are gone after.

```json
"mathDelta": { "lost": [{ "id": "display:2a32c3fe", "kind": "display", "text": "x_{t+1}=A x_t" }], "added": [] }
```

**Read that list. It is the only thing standing between a rewritten section and mathematics that silently disappears from the paper.** Byte coverage guards what lies outside the locus; inside it, this is the guard.

To publish, echo the ids of every lost atom in `acknowledgedMathRemovals` on the accept call. Leave one out and the engine answers `MATH_REMOVALS_NOT_ACKNOWLEDGED` and publishes nothing.

```json
{ "operation": "CREATE_SUCCESSOR", "…": "…", "acceptSuccessor": true, "successorAcceptanceToken": "…", "acknowledgedMathRemovals": ["display:2a32c3fe"] }
```

Editing an equation counts as removing its previous form — that is deliberate. Before you acknowledge anything, tell the user in plain language what is leaving the document and confirm it was part of what they approved. An acknowledgment you cannot justify from the deliberation is a defect, not a formality.

### 3. Call the engine: `CREATE_SUCCESSOR` + `resolvedDecisions`

Send this as the next line on the SAME `--serve` stdin you resolved the entry ID on in step 1:

```json
{
  "operation": "CREATE_SUCCESSOR",
  "sourceFilename": "<managed-filename>.md",
  "instruction": "<the user's request, in their own words>",
  "selectedEntryId": "<the same query used to resolve the entry ID above>",
  "resolvedDecisions": [
    { "kind": "replace", "targetEntryId": "<resolved entry ID>", "replacementText": "<new text>" }
  ]
}
```

For more than one independent locus in the same version, use `selectedEntryIds` (plural — one query per entry) instead of `selectedEntryId`, and supply one decision per resolved locus in `resolvedDecisions`.

No `ANTHROPIC_API_KEY` and no model configuration are ever required — this call never makes a network or model call. There is no separate `PROPOSAL_DELIBERATION_MODEL` setting anymore, and no per-call cost budget to manage; the environment is only `PROPOSAL_DELIBERATION_PROJECT_ROOT` (defaults to cwd) and `PROPOSAL_DELIBERATION_SESSION_ID`.

**The instruction cap: 65,536 characters.** Every operation's `instruction` — for `CREATE_INITIAL_REVISION`, the whole idea — is at most 65,536 characters (JavaScript string length, UTF-16 code units). A longer one is refused before anything runs, `status: "blocked"`, `code: "INSTRUCTION_TOO_LONG"`, `nextAction: "shorten_instruction"`, nothing written. The successor preview and the first revision's result carry `instructionBudget: { "limit": 65536, "used": <n>, "remaining": <65536 - n> }`, so you can see the room left before you grow an instruction further.

### 4. Preview, then accept, in the same session

The call above only **previews**: it returns `status: "awaiting_acceptance"`, an `acceptanceToken`, the would-be `targetFilename`, and (once approved decisions are large enough) a non-blocking `growthAdvisory`. Nothing is written yet.

To publish, send the identical request with `acceptSuccessor: true` and `successorAcceptanceToken: "<the returned acceptanceToken>"` as the next line on the SAME `--serve` stdin — the acceptance token is short-lived, single-use, and held in that process's memory only. So by this point one `--serve` process (opened in step 0) has already carried the resolve line, the preview line, and now the accept line:

```
node skills/proposal-deliberation/cli.mjs --serve
```

```
{"operation":"RESOLVE_TARGET", ...}
{"operation":"CREATE_SUCCESSOR", ...}
{"operation":"CREATE_SUCCESSOR", ..., "acceptSuccessor":true, "successorAcceptanceToken":"<from the preview line>"}
```

Never split resolve/preview/accept across separate one-shot invocations of `cli.mjs` — a fresh process has no memory of the previous one's acceptance token (and pays a fresh cold start for nothing). Keep the same `--serve` process open for the rest of the deliberation, too: resolving and applying a later version reuses it exactly the same way.

**Record why, and who decided.** The receipt keeps an `instructionHash`, not the instruction, so on its own it cannot say why the revision exists. Add `"rationale": "<why, at most 2000 characters>"` and `"decider": "agent"` or `"human"` to the request and the successor's receipt (`.proposal-deliberation/receipts/<file>.json`) records both verbatim beside the hash. Both are optional: a receipt without them, including every receipt written before 0.14.0, validates exactly as before. Send them on the accept line (sending them on the preview too is harmless); `decider` states who took the decision — `human` when the user accepted the change, `agent` when you decided it yourself — and never what you would have liked it to be. A blank or over-long `rationale` or any other `decider` is refused `DECISION_RECORD_INVALID` before anything runs, and either field on an operation other than `CREATE_SUCCESSOR` is refused `DECISION_RECORD_UNSUPPORTED`.

A successful accept returns `status: "published"`, the new managed filename and hash, a `receiptId`, `manifestStatus: "COMMITTED"`, and `auditStatus`/`selfAuditStatus: "PASS"`. Treat anything else — a different status, a failed audit, or a `recoveryStatus` other than `not_required` — as incomplete; do not tell the user the edit is done.

### 5. One version per homogeneous batch

In-place edits (`replace`/`insert`/`delete`) publish as one successor version. A relocation (`move`/`copy`) publishes as a separate version. A batch that mixes both kinds still completes in one accept call, but produces two published versions in sequence — the response's `versions` array reports both.

### 6. The engine is still your safety net

The engine independently re-resolves every locus at call time and validates what you supplied against it — it does not trust you blindly, because you can still err (name the wrong section, alter text outside your authorization, or send a malformed decision). Treat a rejection as a real defect in your own resolution, not an engine bug:

- `WRONG_TARGET_ENTRY_ID` — your decision's target does not match what the engine resolved for that locus. Re-resolve (step 1) and retry.
- `ALTERED_REPLACEMENT_TEXT` — for an exact-block fidelity edit, your replacement text does not match the block the user asked to preserve byte-for-byte. Copy it exactly.
- `MALFORMED_DECISION_SHAPE` / `UNEXPECTED_DECISION_FIELD` / `WRONG_ACTION_KIND` — your decision's shape or kind does not match the table above.
- `NO_MATCHING_DECISION` / `AMBIGUOUS_MATCHING_DECISIONS` — every resolved locus needs exactly one decision; none or more than one was supplied for it.
- `DECISIONS_OUTSIDE_SELECTION` — a single `selectedEntryId` was sent with decisions for other sections too (listed in `outsideSelection`); those would have been dropped, so nothing is previewed. Send one query per section in `selectedEntryIds`.
- `SOURCE_EQUALS_DESTINATION` / `HIERARCHY_CYCLE_DESTINATION_DESCENDANT` / `NO_OP_PLAN` — the relocation or replacement you described is structurally impossible (self-referential, nests inside itself, or changes nothing). Ask the user to clarify instead of forcing it through.

None of this is negotiable and none of it is something you should work around — if the engine rejects a decision, the fix is a better resolution or a clarified instruction, never a different request shape designed to slip past validation.
