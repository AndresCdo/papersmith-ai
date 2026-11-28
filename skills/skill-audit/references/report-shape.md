## The shape of a report

`check-report` enforces this. A shape enforced only by prose is a
hand-maintained roster, which is the class this skill exists to find.

The current report shape is `skill-audit-report/1`. A report predating this
shape (no `## Report integrity` section at all) is not judged against it —
see `report-integrity` below — and this sentence is the one place the
version is stated; `REPORT_SCHEMA_VERSION` is held to it by a lock, never
restated as a second literal.

That version is **not** a compatibility escape, and this is the one place
that says so. Every item in the table below is judged against every report
carrying `## Report integrity`, including a report signed before that item
existed; the only unjudged report is one with no `## Report integrity`
section at all. So `remedy`, which arrived after the first reports were
signed, retroactively invalidates a previously-valid report whose `## Not
adjudicable` carries a `- Move: 6` finding -- `check-report` exits `1`
naming that finding, and no version bump exempts it. The remedy is to re-run
the audit and issue a new report, never to hand-edit the old one into
agreement: an audit report is a record of what was true when it was written,
and `- Self-digest:` exists to make editing one visible.

| Item | Required content | Rejected when |
| --- | --- | --- |
| `report-integrity` | `## Report integrity`, the report's first `## ` section, carrying `- Schema: skill-audit-report/N` and `- Self-digest:` — a canonical-content digest over the report's own text with that one line excluded, reusing the existing `sha256:` spelling and canonical-string-then-hash idiom `frozen_digest` already uses | Both fields absent together means the report predates this shape and is not judged (a separate outcome, never `1`); exactly one of the two present is `tampered`, never read as predating; a present digest that disagrees with recomputation is `tampered`; the section is present but is not the report's first `## ` heading |
| `supersedes` | Optional `- Supersedes: sha256:<hex>` inside `## Report integrity`, naming the OTHER report's own self-digest, never this report's own — checked with `check-report --supersedes-report <path>`, which recomputes the named companion's self-digest and compares `## Frozen`'s `- Subject:` values, never `- Digest:` (a genuine re-validation is expected to change the subject digest) | The value is not shaped `sha256:<hex>`; the value equals this report's own `- Self-digest:` (a report cannot supersede itself); the flag is supplied but the report carries no `- Supersedes:` line; the named companion is unreadable, predates, or postdates the schema, or either side's `- Subject:` is absent; the recomputed companion digest disagrees with the declared value; the two `- Subject:` values disagree |
| `ranked-findings` | Findings, ordered, each naming **both halves** at `file:line` | A finding cites a single `file:line`; that is a candidate, not a finding |
| `move-number` | The move that found each finding | A finding names no move |
| `move-outcomes` | `## Move outcomes`, one row per move named in the moves table above, each `ran` or `skipped: <reason>` | A move has no row, or a `skipped` row carries no reason |
| `evidence-marker` | Per finding, `CONFIRMED by execution` or `read-only` | A finding carries neither; there is no default, and a missing marker is never read as confirmed |
| `found-by` | Per finding, `both`, `one`, or `not-compared` | A finding carries none of the three; there is no default, and a missing marker is never read as `one` |
| `adjudication` | Per finding, one of the adjudications above | A finding carries none, or carries a value outside the table |
| `clean-section` | `## Clean, stated as results`, with the enumeration that supports each entry | An entry's only support is that a suite passed |
| `unchecked-section` | `## Unchecked`, naming what was not enumerated | A surface that was never enumerated is absent, or is reported as clean |
| `falsifier` | The observation that would overturn this report | Absent |
| `changed-line-forecast` | The size of the fix that would follow, in changed lines | Absent |
| `frozen` | `## Frozen`, naming the digest every finding's own `- Digest:` must agree with. The section also carries `- Subject:` and `- Exclude:`, neither demanded by this item -- but `- Subject:` is load-bearing beyond its own report: `supersedes` above compares it across two reports, so a report omitting it can neither supersede nor be superseded, and one whose `- Subject:` drifts silently stops being comparable to its own predecessors | A report carries no `## Frozen`, or a finding's digest disagrees with it |
| `repair-units` | `## Repair units`, a table naming each unit's findings and its own changed-line forecast, a grouping distinct from move or adjudication | A finding belongs to no unit or to more than one, or a forecast cell is not an integer |
| `disputed-severity` | `## Disputed severity`, bare heading; when non-empty, exactly two `- Position:` lines per dispute, each citing `file:line`, recorded verbatim, with no ranking | The heading is absent, or a dispute's positions are unpaired, or a position carries no citation |
| `stage-outcomes` | `## Stage outcomes`, one row per stage named in the stages table above, each `ran` or `skipped: <reason>` | A stage has no row, or a `skipped` row carries no reason |
| `undecidable` | `## Undecidable`, bare heading, demanded when stage 1 is `ran`; when non-empty, each entry names `- Kind:`, `- Rung:` (`probe` or `readers`), and, when the rung is `probe`, `- Probe: <move>` | The heading is absent while stage 1's row reads `ran`, or a `probe` rung names a move whose own `## Move outcomes` row is not `ran` |
| `user-drive` | `## User drive`, demanded when stage 2 is `ran`; the driver's `argv`, `argv[0]`'s resolved path, its `cwd`, the env names passed, any declared-but-absent env name (`envMissing`), the ignorance control gate's outcome, the box digest before and after -- `run_structure`'s own `ignorance` block, transcribed rather than narrated -- a `- Digest:` line agreeing with `## Frozen`'s, a non-empty `### Declared, not proven` subsection stating what the drive did not prove: training-data exposure, contact between drives, "genuinely ignorant" versus "was not shown the file", and that the comparison's resolution is bounded by the brief the operator wrote; and a non-empty `### Demanded, not scaffolded` subsection, per declaration the subject read from its target during the drive, naming the declaration, where it belongs, and the consequence of its absence -- `(none)` is the explicit way to say there was nothing to demand | Absent while stage 2's row reads `ran`; the `- Digest:` line is absent or disagrees with `## Frozen`; `### Declared, not proven` is absent or carries nothing, because a drive claiming to have proven everything has misread what it did; or `### Demanded, not scaffolded` is absent or carries nothing, left blank rather than stated `(none)` |
| `reading-diff` | `## Reading diff`, demanded when stage 3 is `ran` | Absent while stage 3's row reads `ran` |
| `drives` | `## Drives`, demanded when stage 4 is `ran`; no finding may attribute itself to the skill-less drive while naming the subject as its own target | Absent while stage 4's row reads `ran`, or a finding commits that category error |
| `not-adjudicable` | `## Not adjudicable`, bare heading; when non-empty, each entry names the absent half, its `- Evidence:`, and the `## Repair units` unit it belongs to; when at least one entry carries `- Move: 6`, the section opens with `- Delete:`, `- Update:`, `- Undecided:`, naming each in-scope finding by label, `(none)` for an empty bucket -- the same conditionally-required idiom `NO_CONFIRMED_DECLARATION` already uses for a line demanded only when a condition holds | The heading is absent, or a finding whose `- Adjudication:` reads `not adjudicable` sits under `## Ranked findings` instead; the three rosters are missing while a Move-6 not-adjudicable finding exists, present with no such finding, or a label is omitted, duplicated, or listed under the wrong bucket |
| `remedy` | Per finding with `- Move: 6` and `- Adjudication: not adjudicable`, `- Remedy:` one of `delete`, `update`, or `undecided: <reason>`, where an `undecided` reason names one of `obsolete guard`, `equivalent mutant`, `degenerate fixture`, or states `none determined` | The field is absent in that exact scope; carries a value outside the vocabulary; a bare `undecided` with no reason; an `undecided` reason naming none of the four; or is present on any finding outside that exact scope |
| `reachability` | Per finding with `- Move: 6`, `- Reachability: fires: <what this does not prove>` or `- Reachability: silent: <what this does not prove>` -- proves the guarded fact's lock fires (or stayed silent), never that every consumer of the fact was exercised | The field is absent on a Move-6 finding; carries a value outside `fires`/`silent`; or is present on any finding outside that exact scope |
| `computed-value-provenance` | `## Computed-value provenance`, bare heading, unconditional -- like `## Not adjudicable` and `## Disputed severity`, demanded whether or not Move 10 ran; when Move 10 ran, transcribes `sensitivity`'s own emitted payload: the producer, the control outcome, the inputs varied and the total declared, the range swept, and the full matrix -- published even when no cell crosses the finding threshold | The heading is absent |

Every `check-report` run additionally reports `"supersession"`, a closed
three-value roster: `not-claimed` when the report carries no `- Supersedes:`
line, `unverified` when a claim is present but has not been checked against a
named companion (including a claim that is itself malformed or
self-referential), or `verified` once `--supersedes-report <path>` recomputes
the named companion's own self-digest and it agrees with the declared value,
and the two reports' `- Subject:` values also agree. Never a boolean:
collapsing "nobody claimed a supersession" into "a claim exists that nobody
checked" is the exact defect this field exists to remove — an unsuperseded
report announces itself, unprompted, on every single run.

A report in which **no** finding is marked `CONFIRMED by execution` must say so
in its **first line**. A clean surface still gets the full report shape,
including a populated `## Clean, stated as results`: an empty clean section and
a surface nobody looked at must never look the same. `- Found by:` is the
independence axis and travels alongside `- Evidence:`'s obtained axis on every
finding; `## Disputed severity` demands nothing of an undisputed report, and
carries no vocabulary of its own beyond that one heading.
