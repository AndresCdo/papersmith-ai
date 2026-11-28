## `discuss` — a question with a return value

Replaces telling the agent, in prose, to name a collision with an existing
agreement and wait: `discuss` makes "I asked" a fact with a ledger line
instead. It never gates — an unanswered question is a reported `status`,
not a refusal.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py discuss \
  --target implementations/<repo> --name <Name> \
  --about "rehearsal governing-search" \
  --question "Should this job rehearse before the campaign?"
```

```json
{ "status": "open", "about": {"ordinal": null, "kind": "rehearsal",
                              "operand": "governing-search"},
  "measured": null, "collides": [], "collisionSearch": "performed",
  "asked": "Should this job rehearse...", "answered": null }
```

`--about` names the step either by its ordinal in the current position
sequence, or by a bare witness spec (`"kind"` or `"kind operand"`) when
there is no sequence item yet to number — for `notebook`/`rehearsal`/`shard`
the operand is required (`DISCUSS_ABOUT_OPERAND_REQUIRED` refuses a bare
`--about notebook` with none); `record` is the one witness kind that keeps
accepting none. `--answer` (optionally `-` to read stdin, like `--question`)
moves `status` from `"open"` to `"answered"`; at most one of
`--question`/`--answer` may read stdin in the same call. `collides` is
computed fresh against every checklist item in the product folder's
markdown that names the same operand — never remembered from an earlier
call, and never against the position section's own item lines, which are
excluded from the search along with the rest of the block. `collisionSearch`
distinguishes the two ways `collides` can read `[]`: `"performed"` when the
witness carried an operand to search with, `"unperformed"` for the one kind
(`record`) that never does — an empty list alone cannot tell "searched, found
nothing" apart from "could not search at all".

## `settle` — place what `discuss` answered

Once a `discuss` question is answered, `settle` performs the actual write —
the agent drafts the question and the proposed sentence, `settle` validates,
refuses, and writes. It never authors the text and never ticks the box: the
mark placed is always `[ ]`, and the text placed is `--text`, verbatim.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --about "notebook Notebooks/verification.ipynb" \
  --text "the free scalar stays at its neutral and identical across arms" \
  --under "## Ladder"
```

```json
{ "status": "written", "holder": "Method/AGREED.md",
  "about": {"ordinal": null, "kind": "notebook",
           "operand": "Notebooks/verification.ipynb", "twostate": true},
  "text": "the free scalar stays at its neutral and identical across arms",
  "under": "## Ladder", "supersedes": null, "collides": [] }
```

`--about` takes the identical shape `discuss`'s own `--about` does (an ordinal
or a bare witness spec), matched against the ledger by witness identity
`(kind, operand)` — ANY answered `discuss` event for that identity satisfies
this, never newest-wins, so a later open clarifying question never erases an
earlier answer. Refuses `SETTLE_NOT_DISCUSSED` when no `discuss` event names
it at all, `SETTLE_DISCUSSION_UNANSWERED` when one does but none is answered.

`--under` is matched by exact equality against a heading line, hash marks
included — `## Figures` never matches `## Figures — phase 2`. The item is
appended after the section's last checklist item, so a section reads in the
order its items were settled (oldest first). The section runs to the next
heading of any level. The position block's own lines are never the section's
items: on the holder `position` creates (block directly under `## Ladder`),
the first item lands directly after `<!-- /position -->`. A section with no
item and no block receives the item at its first non-blank line. Nothing
already in the holder moves: a holder written by 0.13.0 or earlier, whose
section reads newest first, keeps those lines in place and gains the new item
after them. Refuses
`SETTLE_HEADING_ABSENT` or `SETTLE_HEADING_AMBIGUOUS` when it occurs zero, or
more than one, times across every markdown file `agreements_state` already
knows holds checklist items; `SETTLE_HOLDER_ABSENT` when none does at all.

On a collision — the same collision search `discuss` already reports — name
the existing item this placement supersedes with `--supersedes "<exact
text>"`, or `settle` refuses `SETTLE_COLLIDES_UNNAMED`. The refusal names
every colliding text verbatim, never a bare count ("2 existing
agreement(s)"), and also prints one directly runnable, `shlex.quote`-escaped
`discuss` command asking which one, if any, this placement supersedes — the
same identity-derived, `discuss --answer` retirement discipline
`DISCUSSION_UNANSWERED` uses. `--supersedes` must exact-match a member of the
computed collision list (`SETTLE_SUPERSEDES_UNKNOWN` otherwise) and is
recorded in the ledger event only: the document itself still needs a
human-written `Reversed` paragraph to show a supersession actually happened.
`--text -` and `--supersedes -` cannot both read stdin in one call
(`SETTLE_STDIN_CONFLICT`).

### `--witness` — binding this agreement to a test, at write time

Optional `--witness test_<id>` names this agreement's own function in the
declared-invariants suite — a separate identity from `--about`, which names
the *position* witness this placement discussed. Given, it is persisted
verbatim into the written line as a trailing `` `test_<id>` `` token;
omitted, the line is byte-identical to the pre-witness grammar, exactly as
it always was. Refused `SETTLE_WITNESS_MALFORMED` if given and it does not
match `test_[A-Za-z0-9_]+` — a malformed value would otherwise round-trip
as inert trailing text, never as a witness `agreements_state` could read
back.

**`settle` is the only command that ever writes this token.** There is no
`patch` or `edit` subcommand, by design (spec Group 5): a witness token is
bound either at the moment an agreement is placed (`--witness`, above),
with `--attach` (below) afterward, or re-pointed onto a different test
with `--attach --replace` (further below) — all three routes stay inside
this one command; there is still no fourth way in. Hand-typing one into `AGREED.md`
is unsupported doctrine, not a technical prevention — the parser cannot,
and does not try to, distinguish a skill-written token from a hand-typed
one, so `verify` and `close` evaluate either exactly the same way.

### `--attach` — binding a witness to a line already settled

`--text` only ever CREATES with the shape above; there was no way to bind
`--witness` onto an agreement a prior `settle` call already placed, ticked
or not, without either hand-editing `AGREED.md` (unsupported) or
re-`settle`ing it (which would write a second, fresh `[ ]` line beside one
that may already be ticked). `--attach` closes that gap:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --attach \
  --text "the free scalar stays at its neutral and identical across arms" \
  --witness test_the_free_scalar_stays_neutral
```

```json
{ "status": "written", "holder": "Method/AGREED.md", "attach": true,
  "about": null, "text": "the free scalar stays at its neutral and identical across arms",
  "under": null, "witness": "test_the_free_scalar_stays_neutral",
  "supersedes": null, "collides": [] }
```

`--text` is matched by EXACT equality against an existing line's own
`AGREEMENT_LINE` text group — the identical "found by shape, matched
exactly" discipline `--under` already uses for a heading. Refuses
`SETTLE_TEXT_ABSENT` when it matches no existing line, `SETTLE_TEXT_AMBIGUOUS`
when it matches more than one — which one receives the witness is not
decidable without a human choosing, the same reasoning
`SETTLE_HEADING_AMBIGUOUS` already states one level up. `--witness` is
required in this mode (`SETTLE_WITNESS_REQUIRED` if omitted — binding one
is the entire point) and refused `SETTLE_ALREADY_WITNESSED` if the located
line already carries a token and `--replace` is not also given: `--attach`
adds a witness, it never replaces one on its own — the refusal's detail
names `--replace` as the exit. See below for what `--replace` does.

**The mark is never touched.** A ticked item stays ticked, an open one
stays open — only the witness token is appended, and everything else in
the holder file is byte-identical afterward. `--under` and `--supersedes`
name nothing in this mode and are refused `SETTLE_ATTACH_CONFLICT` if
given together with `--attach`.

**The discussion precondition is skipped, on purpose.** `SETTLE_NOT_DISCUSSED`
/ `SETTLE_DISCUSSION_UNANSWERED` exist so nothing is PLACED without having
been discussed first. A line `--attach` matches was, by construction,
already placed by an earlier `settle` call — it already passed that gate
once. Binding a witness onto it afterward is not placing a new agreement;
requiring a fresh `discuss` per already-settled line would be ceremony
with nothing behind it. `--about` is not even resolved in this mode, since
there is no discussion gate left to check it against.

**This is the mechanism, not the retrofit.** Running `--attach` over every
already-settled line in a target is a separate, bounded, operator-directed
pass — never something a flow does incrementally as it happens to
encounter an unwired agreement.

**`--replace` — re-pointing a witness onto a different test.** Re-pointing
a proof is not retracting a claim: the agreement's truth did
not change, only the artefact that demonstrates it. The only path that
reached this end state before `--replace` existed — `--reverse` followed
by a fresh placement — de-ticks and un-witnesses a line that was already
measured and closed, forcing re-discussion and re-measurement to reach the
state it already had. `--replace` closes that gap by modifying `--attach`
itself, rather than adding a sixth mode: the mark is never touched, and
the behaviour is mark-blind between a ticked and an open line, exactly as
plain `--attach` already is.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --attach --replace \
  --text "the free scalar stays at its neutral and identical across arms" \
  --witness test_the_free_scalar_stays_neutral_across_arms
```

```json
{ "status": "written", "holder": "Method/AGREED.md", "attach": true,
  "replace": true, "replacedWitness": "test_the_free_scalar_stays_neutral",
  "about": null, "text": "the free scalar stays at its neutral and identical across arms",
  "under": null, "witness": "test_the_free_scalar_stays_neutral_across_arms",
  "supersedes": null, "collides": [] }
```

**The operator-facing surprise, shown explicitly.** `--text` is matched
against `AGREEMENT_LINE`'s own `text` group, and that group stops before
the trailing `` `test_<id>` `` token — the witness is never part of
`--text`, in this mode or in plain `--attach`. Re-pointing a line that
reads `` - [x] the free scalar stays at its neutral and identical across
arms `test_the_free_scalar_stays_neutral` `` is `--text "the free scalar
stays at its neutral and identical across arms"`, never `--text "the free
scalar stays at its neutral and identical across arms
\`test_the_free_scalar_stays_neutral\`"` — the latter matches zero lines
and refuses `SETTLE_TEXT_ABSENT`, because no line's own text group ever
contains its trailing token.

Three refusals guard this path, each an `INVOCATION_DEFECT` — a fact about
this call's argv, not about the state of the work:

- **`SETTLE_REPLACE_CONFLICT`** — `--replace` given without `--attach`.
  `--replace` modifies `--attach`'s own write; it names nothing on its own.
- **`SETTLE_NOTHING_TO_REPLACE`** — the located line carries no witness at
  all. The caller asked to replace a binding, and none existed; plain
  `--attach` (without `--replace`) is the create path for a first witness.
- **`SETTLE_WITNESS_UNCHANGED`** — the incoming `--witness` equals the one
  already on the located line. Refusing rather than writing keeps every
  `replacedWitness` ledger event honest evidence of an actual change,
  instead of a no-op splice that claims one.

**No test-suite measurement leaks in.** `--replace` never reads `tests/`
and never checks whether either witness — the displaced one or the
incoming one — names a real, existing test. Gating on that fact is
`verify`'s and `close`'s job, reached only through `agreements_state()`;
`settle` writing a second, independent check of the same fact would be a
second gate on the witness axis, which is the doctrine this modifier is
written not to disturb.

**The mark is never touched, inherited rather than restated.** This is
exactly `--attach`'s own rule, one caller further in — a ticked item stays
ticked and an open one stays open, and every other byte of the holder file
is identical before and after the call. The previous token is recorded as
`replacedWitness` in both the appended `settle` ledger event and this
call's own response, alongside an always-present `replace` boolean that
mirrors the other four mode flags on every `settle` call, whether or not
that call ever exercises `--replace`.

### `--remove` — the eraser, guarded by the record itself

`--text` only ever CREATES, and `--attach` only ever binds a witness onto
a line that stays exactly where it was. Neither ever deletes one. Moving
an agreement between sections, or dropping one the target has genuinely
outgrown, had no supported path at all — either a hand edit
(unsupported) or leaving a retired line sitting under a heading it no
longer belongs to. `--remove` closes that gap by deleting the located
line's own bytes outright, including its trailing newline, and touching
no other byte in the document:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --remove \
  --text "the free scalar stays at its neutral and identical across arms"
```

```json
{ "status": "written", "holder": "Method/AGREED.md", "remove": true,
  "about": null, "text": "the free scalar stays at its neutral and identical across arms",
  "under": null, "witness": null,
  "supersedes": null, "collides": [] }
```

`--text` is matched by the identical exact-equality discipline `--attach`
already uses. Refuses `SETTLE_TEXT_ABSENT` / `SETTLE_TEXT_AMBIGUOUS` the
same way.

**The guard: nothing is deleted before it is explained.** This is the
single most destructive write this command can make — unlike `--attach`
(adds a token) or the create path (adds a line), nothing `--remove`
deletes is recoverable from anything `settle` itself ever wrote. The
guard is inherited from the document's own stated convention: the `##
Reversed` section's own preamble already says, in prose, "Written rather
than deleted: an agreement that was turned over is part of the record,
and removing it would lose exactly what this file exists to keep."
`--remove` therefore refuses `SETTLE_NOT_REVERSED` unless the EXACT text
it would delete is already quoted, bold, under a `## Reversed` heading
somewhere in the same holder file the line itself lives in — a full quote
or one truncated with a trailing ellipsis (`...`/`…`) whose visible
prefix exactly matches `--text`'s own opening words. This forces the
write that explains WHY an agreement was turned over to exist BEFORE the
write that erases it can happen. `--remove` never authors that
explanation itself — write it by hand, or with `--reverse` (below), which
writes both in one call.

**Conflicts.** `--under`, `--supersedes` and `--witness` name nothing in
this mode (there is no new item to place, and no witness to bind onto a
line being deleted) and are refused `SETTLE_REMOVE_CONFLICT` if given
together with `--remove`, so a flag the caller bothered to type is never
silently ignored.

### `--reverse` — writing the explanation and the deletion in one call

`--remove` shipped guarded by `SETTLE_NOT_REVERSED`, correctly — but
measured after shipping it, nothing could ever satisfy that guard except
a hand edit: `settle` places `- [ ] {text}` checklist bullets, and a `##
Reversed` entry is bold-quoted prose in a different shape, so no existing
command could write one. `--reverse` closes that gap by writing the `##
Reversed` entry and performing the deletion in the SAME call:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --reverse \
  --text "the free scalar stays at its neutral and identical across arms" \
  --paragraph "Reversed because the underlying measurement changed."
```

```json
{ "status": "written", "holder": "Method/AGREED.md", "reverse": true,
  "about": null, "text": "the free scalar stays at its neutral and identical across arms",
  "under": null, "witness": null,
  "paragraph": "Reversed because the underlying measurement changed.",
  "supersedes": null, "collides": [] }
```

**The guard that makes it safe: it refuses without an explanation.** The
engine never authors the reasoning behind a reversal — that is a human's
call, not a computed fact. `--paragraph` is therefore required
(`SETTLE_PARAGRAPH_REQUIRED` if blank or omitted): an `--reverse` call
carrying no paragraph has nothing to explain with, and this mode's entire
point is writing that explanation down.

**One transaction, never two separate writes.** Both the new `##
Reversed` entry and the deleted checklist line are folded into ONE
spliced buffer, computed from the same pre-image bytes, before the single
shared compare-and-swap write at the bottom of this command ever runs.
There is no intermediate state where one edit has landed and the other
has not — both land in the one written file, or the write itself refuses
(`POSITION_HOLDER_MOVED`, the holder changed underneath it) and NEITHER
does. The entry is appended last, immediately before the section's own
position block when one exists, or at the section's own end otherwise —
never first, since a reversal explains something that just happened.

Refuses `SETTLE_ALREADY_REVERSED` if the exact text is already quoted
under `## Reversed` — this mode writes a NEW explanation together with
the deletion, and would duplicate one the document already has. In that
state the explanation already exists and only the deletion is still
pending; plain `--remove` (above) is the reachable command for exactly
that case. When the holder has no `## Reversed` heading yet, the first
reversal opens one at the end of the file (a blank line, `## Reversed`, a
blank line, then the entry); nothing above it moves. Refuses
`SETTLE_HEADING_AMBIGUOUS` when more than one `## Reversed` heading occurs in
the same holder.

**Conflicts.** `--under`, `--supersedes` and `--witness` name nothing in
this mode (the identical reasoning `--remove`'s own conflict already
gives) and are refused `SETTLE_REVERSE_CONFLICT` if given together with
`--reverse`; giving `--paragraph` in any OTHER mode is refused the same
way, since that flag feeds an entry only `--reverse` ever writes.

### `--done` — the tick this class closes

`--remove` and `--reverse` are *compositions* of verbs this file already
had: editing an agreement's text is `--reverse` (which explains why)
followed by a fresh placement; moving one between sections is `--remove`
(once explained) followed by placement under the new heading.
Ticking one had no composition at all — nothing either of those two could
do, alone or chained, ever changed a mark from `[ ]` to `[x]`. Every ticked
agreement a real target carries was typed by hand. `--done` closes that
gap:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --done \
  --text "the free scalar stays at its neutral and identical across arms"
```

```json
{ "status": "written", "holder": "Method/AGREED.md", "done": true,
  "about": null, "text": "the free scalar stays at its neutral and identical across arms",
  "under": null, "witness": "test_the_free_scalar_stays_neutral",
  "supersedes": null, "collides": [] }
```

`--text` is matched by the identical exact-equality discipline `--attach`
already uses. Refuses `SETTLE_TEXT_ABSENT` / `SETTLE_TEXT_AMBIGUOUS` the
same way.

**The guard: a tick must rest on a witness.** Refused `SETTLE_NOT_WITNESSED`
unless the located line already carries a `` `test_<id>` `` token — bind
one first with `--attach`. A tick asserts the work is done; a line nobody
can point a test at cannot assert that through this command. Refused
`SETTLE_ALREADY_DONE` if the located mark is already `x`/`X` — `--done`
never re-ticks an already-ticked line.

**An agreement no test could ever witness closes by a recorded decision.**
A scoping decision, a premise, a deferral, a design tradeoff: nothing about
them is executable, so no witness can be bound and plain `--done` refuses
them. Ask the operator whether the item is closed and why, then pass their
answer:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --done --unwitnessed --reason "<the operator's reason>" \
  --text "<the exact line text>"
```

The same one byte flips. The `settle` ledger event and the response carry
`unwitnessed: true` and `reason` beside the session; both keys are absent
from every other `settle` call. The act is never counted as witnessed:
`agreements.witness` keeps the line under `unwitnessed`, out of the
`summary` count, and names it under `witness.decided` as `{text, reason,
session, at}`. A ticked witness-less line with no such recorded act (a hand
tick) reads exactly as it always has and is named under
`witness.handTicked`; both keys appear only when non-empty, so a holder
carrying neither reads as before. Refused `SETTLE_REASON_REQUIRED` when
`--reason` is missing or blank (the reason is the operator's, never the
agent's), `SETTLE_WITNESS_PRESENT` when the located line names a witness
(that line closes through plain `--done`, which its test answers for), and
`SETTLE_UNWITNESSED_CONFLICT` when `--unwitnessed` is given with neither
`--done` nor `--under`, or `--reason` without `--unwitnessed`.
`SETTLE_ALREADY_DONE` is checked first.

**When the line does not exist yet, place it the same way.** A witness-less
agreement often has no position sequence and no discussion to bind it to, and
placing a line otherwise needs `--about`. Pass `--unwitnessed --reason` with
`--under` instead:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py settle \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --under "## Ladder" --unwitnessed --reason "<the operator's reason>" \
  --text "<the agreement>"
```

It places one unticked `- [ ] <text>` line, creating the declared holder if it
is missing, with no discussion gate (the line names no witness to discuss).
The ledger event carries `about: null`, `unwitnessed: true`, `done: false`
and the reason. It closes nothing: the line stays open until the `--done
--unwitnessed` act above, and only that act is named under
`witness.decided`. Refused `SETTLE_UNWITNESSED_CONFLICT` with `--about`,
`--witness` or `--supersedes`, `SETTLE_REASON_REQUIRED` without a reason,
and `SETTLE_UNDER_REQUIRED` / `SETTLE_HEADING_ABSENT` as any placement is.
Before 0.14.0 this line had to be written by hand.

**Only the mark moves.** `--text`, any witness token the line already
carries, and every other byte in the holder file are byte-identical
afterward — the single byte inside the checklist mark's own brackets is
the only thing this writes. `--under`, `--supersedes`, `--witness` and
`--paragraph` do not apply with `--done` and are refused
`SETTLE_DONE_CONFLICT` if given, and so are `--attach`, `--remove` and
`--reverse` themselves. The discussion precondition is skipped for the
identical reason `--attach` skips it: a line `--done` matches was already
discussed and placed by a prior `settle` call.

**A tick cannot be undone, only corrected on the record.** No mode turns
`[x]` back into `[ ]`: a tick asserts that something came true, and taking it
back is a different assertion (the earlier claim was wrong), which the holder
keeps in writing, never by editing a mark. To correct a mistaken tick, run
`settle --reverse --text "<the ticked text>" --paragraph "<why it was
wrong>"` (it works on a ticked line exactly as on an open one: the line is
removed, the explanation lands under `## Reversed`, and the ledger records the
`reverse` event), then place the corrected agreement again with `discuss` and
`settle --under`, which writes it as a fresh `[ ]` line.
