## `position` — refresh and install the execution sequence

`verify`/`probe` only ever *read* the position section (above). `position` is
the one command that writes it — `settle` (below) is the other writer into
`<Name>/AGREED.md`, and the two never touch the same lines: `position` only
ever rewrites the marks of its own delimited block, `settle` only ever inserts
one plain checklist line outside it. No flag: re-derive the marks of whatever
block is already there, touching nothing else about it — not the item text,
not the order, not which witness each one names.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py position \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --session <your-session-id>
```

```json
{ "command": "position", "target": "…/implementations/<repo>",
  "name": "Example-Method",
  "status": "written", "holder": "Method/AGREED.md",
  "wrote": [2], "left": [1], "unmeasured": [3], "unbacked": [],
  "revision": "research-concept-r05.md",
  "revisionSha256": "9251935…",
  "sequence": [ "..." ] }
```

`revisionSha256` is the hash of the revision the header is bound to, and it is
what makes a clean `verify` mean something: a revision can be rewritten in place
under the same filename, and only the hash catches that. `revision` names the
file; `revisionSha256` says which bytes.

`status` is `"written"` only when something actually moved — a mark flipped, or
the header rebound to a different revision. Nothing to flip and nothing to
rebind reports `"unchanged"` and touches neither the file nor the ledger:
writing a fresh timestamp over marks nobody re-measured would claim work that
did not happen. `"absent"` means there is no block yet — install one first.

`--shards <dir>` measures every `@shard` witness against that directory,
whichever write mode this call uses — a bare refresh included. Without it,
`@shard` reads `unmeasured` (never `False`): the shard may well have
arrived, this invocation simply was not told where to look.

### `unbacked`, and the `resolve` that clears it

`unbacked` lists every ordinal whose box is ticked and whose witness this run
could not measure — an assertion, not a reading, and the one thing a refresh
leaves exactly where it found it. That restraint is deliberate: a mark rewritten
from evidence nobody could read would be a guess, and a derived mark that
sometimes guesses is not worth reading. So the refresh reports the tick and
changes nothing.

Which leaves the question of how to get out, and the answer is a **reinstall**:
`--sequence - --replace` installs every item blank and re-derives the whole
sequence inside that same call, so every mark anything can measure comes
straight back and only the assertions go. The array that command reads from
stdin is the sequence the report just printed — so `position` builds it and
publishes the whole thing:

```json
{ "status": "written", "unbacked": [3],
  "resolve": { "kind": "command",
               "command": "printf '%s' '[{\"text\": \"...\", \"witness\": {...}}]' | ... position ... --sequence - --replace" } }
```

`resolve` is on every branch and is `null` when nothing is unbacked. The
command runs unedited: the payload is inside it, and the `--shards` this
invocation was given is carried into it, so the reinstall measures exactly what
the report measured rather than blanking a tick this run had just earned.

`verify` and `probe` report `position.unbacked` and publish no command for it.
A `position` write is stamped with the caller's own `--session`, neither of
those two commands carries one, and an identity the engine made up is worse in
the ledger than an extra step here: run `position` and read its `resolve`.

### `--target-level` — the rung this pass is aiming at

Every write mode also takes `--target-level <level>`, the header field a
mark is now measured against: a witness's mark means "reached the level
this pass asks for", not a bare pass/fail, unless the witness is two-state
(see below). `<level>` must be one of the target's own `__levels__`, a
second top-level literal declared next to `__benchmark__` in the benchmark
package's `__init__.py` (or `config.py`) — an ordered list, entirely in the
target's own words, e.g. `__levels__ = ["local", "cluster"]`. Required only
for a fresh header with nothing to inherit one from; a bare refresh reuses
whatever the existing block already recorded when `--target-level` is
omitted, the same way it never asks a caller to retype item text nobody
changed. Refuses `POSITION_TARGET_LEVEL_REQUIRED` (fresh header, nothing
given or to inherit), `POSITION_TARGET_LEVEL_UNKNOWN` (the value named is
not one of `__levels__`'s own entries), and `POSITION_LEVELS_UNDECLARED` (a
leveled witness exists in the sequence but `__levels__` declares no
ladder).

#### A rung is never skipped going forward

Naming a declared rung is not the same as being allowed to reach it. **To
seal at rung N, every leveled item in the sequence must already grade as
satisfied at rung N-1** — otherwise `POSITION_RUNG_SKIPPED`, a work state
whose published `resolve` names the rung this target *can* seal next and
asks what has to run before the one above it can be claimed. The rung whose
whole purpose is proving the flow runs before anything is spent further up
is exactly the rung a jump would skip.

The check reads the **evidence**, never the ledger. "Was there a prior pass
at the rung below" would be the obvious rule and is deliberately not the
one: a target that has never run this command has no `position.jsonl` at
all, so a history check would pass vacuously on precisely the repositories
it exists to stop. Instead the sequence is re-graded by
`impl_position.derive` itself at the previous rung, so "satisfied at rung
N-1" means here exactly what it means when a mark is written.

**The header states an aim, not an attainment.** `target=` is the rung a
pass is *aiming at*, and an aim legitimately sits one rung above what has
been reached — otherwise no pass could ever climb. So the rule is put to
the evidence and never to that field: `attained_level` answers *which rung
the evidence currently reaches* (the highest rung at which every leveled
item grades satisfied), and an aim may reach at most one rung above it.
Where a pass came from is not consulted at all — a retreat and a re-seal
land on rung N and assert that N-1 is reached exactly as a climb to N
does.

That separation is also published: `position`'s state carries
`attainedLevel` beside `targetLevel`, so the gap between what a pass aims
at and what backs it can be read without tripping a refusal to find it.
`attainedLevel` never claims more than ran: with no leveled (`:level`)
witness in the sequence, nothing measured a scale, and it reports the aim
(`targetLevel`), never a rung above it. Before 0.14.0 such a sequence
reported the ladder's top.

Three boundaries, each of them decided rather than fallen into:

- **The first rung has no predecessor.** Sealing at `__levels__[0]` is
  always possible, including on a repository with no evidence whatsoever —
  a ladder needs a bottom step or nothing can ever start. This is also what
  keeps an operator from ever being cornered: `position` is the instrument
  that measures, and an instrument that refuses to take a reading because
  the reading is bad hides the regression it exists to report. When
  evidence collapses, the floor is still sealable, demoting the header to
  it is the honest reading, and the refusal that sends an operator there
  names every item that came up short.
- **Two-state items do not participate.** Their verdict is computed without
  the ladder and is identical at every rung, so they say nothing about
  which rung was reached. Folding them in would refuse a legitimate advance
  because some unrelated boolean step is still open. Their own ordering is
  already held, within a rung, by `SEQUENCE_NOT_REACHED`.
- **Unmeasured is not attained.** A leveled item nobody could measure does
  not satisfy the rung below, because "we did not look" is not "it has been
  reached". This is also what separates the rule from a cheaper one that
  merely counts ladder positions: even a single-step advance is refused
  when the step below it is not *shown* attained.

A target that declares no `__levels__` at all is entirely unaffected: no
ladder, no rungs, no progression to enforce. Unaffected is not the same as
unremarked — nothing here ever asks a target for a ladder, so `verify`
reports the absence and what it costs under `undeclaredLadder` above, and
leaves the decision where it belongs.

Each witness in the block's markdown may carry `:level` right after its
kind — `` `@rehearsal:level governing-search` `` — to opt into being
measured against the declared ladder instead of a plain pass/fail. Omitted
(the default, unchanged from before this mechanism existed), a witness is
**two-state**: satisfied or not, with no rung ever assigned to it — a step
that only ever holds or does not (a local check with nothing in between)
declares itself this way and is never assigned a level string, no matter
how the evidence underneath it reads.

`--sequence -` installs a fresh section instead of refreshing one, reading an
ordered JSON array of `{text, witness: {kind, operand, twostate}}` from
stdin — `witness.twostate` defaults to `true` when omitted, the same
default the markdown grammar itself keeps:

```bash
echo '[{"text": "Search for the governing value.",
        "witness": {"kind": "record"}},
       {"text": "Rehearse the campaign job.",
        "witness": {"kind": "rehearsal", "operand": "governing-search",
                    "twostate": false}}]' \
  | python3 skills/proposal-implementation/scripts/implementation_cli.py position \
      --target implementations/<repo> --name <Name> \
      --revision research-concept-r05.md --session <your-session-id> \
      --target-level local --sequence -
```

Every declared item is validated by the same grammar that reads a hand-authored
block — a malformed witness is refused here, not left to surface at the next
`verify`. Installing over a block that already exists refuses
`POSITION_BLOCK_EXISTS` unless `--replace` is also given.

The holder is found by shape, never by a fixed filename — the same rule
`agreements_state` already applies — except that a sibling skill's own
declared holder (`Experimental_AGREED.md`) is never a candidate, for reading
or for writing. Refuses `POSITION_HOLDER_ABSENT` when no
markdown file in the product folder holds anything to append into, and
`POSITION_HOLDER_AMBIGUOUS` when more than one candidate exists and none is
decidable without a human choosing. A malformed existing block —  no witness,
an unknown witness kind, or more than one `<!-- position -->` opener — refuses
with `POSITION_ITEM_WITHOUT_WITNESS`, `POSITION_WITNESS_UNKNOWN_KIND`,
`POSITION_ITEM_MALFORMED`, `POSITION_BLOCK_MALFORMED` or
`POSITION_BLOCK_NOT_UNIQUE`: the same class `MALFORMED_FINDINGS` already is
for `read_findings`, a broken artifact rather than a not-yet-ready target.

### `--reconcile` — reconstruction from what the target already has

For a target that already has notebooks, job folders and a declared search
but no position section yet:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py position \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --session <your-session-id> \
  --target-level local --reconcile
```

Builds one `@record` from the benchmark's declared search, one `@rehearsal`
per discovered job folder, one `@notebook` per `Notebooks/*.ipynb` in name
order, and — with `--shards` also given — one `@shard` per arrived shard,
each measured `True` against that same directory in the same call, not left
`unmeasured` until some later invocation happens to pass `--shards` too.
Every discovered witness is two-state — reconciliation discovers that a
step exists, never what a human means by it, and only a human editing
`AGREED.md` to add `:level` afterward can say a step has rungs at all.
Existing items are matched by witness identity (kind and operand) and keep
their text and their order exactly; only a witness with no match is
added, its text a placeholder for a human to write over. A missing
`@rehearsal <job>` is inserted immediately before the item that runs that
job remotely — an `@step` whose operand is the job's own name, or a step
`__steps__` declares with `placement: "remote"` and `job: <job>` — because a
launch is refused while any item before the rehearsal is open, so a
rehearsal appended after its own run step could never be reached; only when
no such item exists is it appended at the end. Every other witness is
appended. Safe to run
again: an unchanged target appends nothing and reports `"unchanged"`.
`--sequence` and `--reconcile` together refuse `POSITION_SEQUENCE_AND_RECONCILE`
— only one of the two may name this call's sequence. `--target-level` is
required here too only for a fresh header; a `--reconcile` that merges into
an existing block reuses its recorded target when omitted.
