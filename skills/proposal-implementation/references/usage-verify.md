## 5. Verify

```bash
implementations/<repo>/.venv/bin/python -m pytest -q
python3 skills/proposal-implementation/scripts/implementation_cli.py verify \
  --target implementations/<repo> --name Example-Method --revision research-concept-r05.md
```

```json
{
  "command": "verify",
  "target": "…/implementations/<repo>",
  "name": "Example-Method",
  "structure": { "status": "ok", "missingDirs": [], "strayModules": [],
                 "staleReferences": [], "scaffoldGaps": [],
                 "unparsableTests": [] },
  "fidelity": {
    "status": "drift",
    "latestRevision": "research-concept-r05.md",
    "staleModules": ["src/Example_Method/kernel.py"],
    "missingProvenance": [],
    "invariantsWithoutTest": ["entropy_non_negative"],
    "modules": [
      { "module": "src/Example_Method/kernel.py", "revision": "research-concept-r03.md",
        "sections": ["3"], "invariants": ["kernel_is_psd"], "stale": true }
    ]
  },
  "validation": {
    "status": "ok",
    "smokeTest": true, "invariantTests": ["test_kernel_is_psd"],
    "notebook": { "status": "executed", "codeCells": 3, "unexecuted": [], "errors": [] }
  }
}
```

`fidelity.drift` lists, per stale module, the `changedSections` between the
revision it declares and the current one and the `touchedSections` it declares
among them. Section labels follow `skills/_core/conventions/sections.json`: the
first token of a heading, a number (`3`), a dotted number (`3.1`) or an
identifier (`O1`), with an optional `.`, `)` or `:` after it. A nested
labelled heading also counts for its parent (`3.1` moving reports `3` and
`3.1`). Before 0.14.0 only a leading bare number followed by a space counted,
so identifier, dotted and label-only headings produced no sections.

`missingProvenance` never lists the kit's own seal,
`src/<Package>/report_digest.py`, while it is still the kit's file: its path
is a scaffold destination with a kit source and its bytes equal either today's
kit source or the `writtenSha256` of the scaffold receipt's `materialized`
entry for it (so a seal written by an earlier release still counts). An
`adopted` or `authored` entry does not count, and any other bytes are reported
like any other module. A freshly scaffolded target therefore reports no
provenance gap until it has modules of its own.

### `--shards` — the refusal a split campaign needs

A campaign divided across machines comes back as a directory of shards, one
subdirectory each, every one holding its own `shard.json` stamp. Hand `verify`
that directory and it checks what the declaration said had to be identical:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py verify \
  --target implementations/<repo> --name <Name> --shards <Name>/Results/shards
```

```json
{ "distribution": { "status": "incomplete",
                    "shardsDisagree": ["epochs"],
                    "shardsArrived": ["shard-00", "shard-01"] } }
```

`shardsDisagree` names the fields, not the shards, because the field is what
the declaration promised and the shards are where the promise broke.
`shardsArrived` is read off the disk every time, so three shards planned and two
returned reports two — a smaller campaign, not a failed one.

Omit the flag and both are empty. That means nothing was checked, not that
nothing was wrong, and the difference is the whole reason the flag exists. A
shard directory that is not there yet reports nothing arrived; a `shard.json`
that is not JSON raises, because an unreadable shard is not a shard that never
came back and must not be quietly counted as one.

`verify` never averages or pools what it read. Merging what may legitimately be
merged is the target's own work, in its own harness — see `SKILL.md` for why
that division is deliberate.

### The notebook is read, not counted

`notebook.status` answers whether the report was produced, not whether the file
is on disk — a template copied into place is indistinguishable from an executed
report by existence alone, and that is exactly the mistake `pyproject.toml`
already taught. The `.ipynb` records its own state, so the question is
answerable without running anything:

| status | meaning |
| --- | --- |
| `executed` | every non-empty code cell has an `execution_count` and none raised |
| `stale` | the file is there but some cells never ran — `unexecuted` lists them |
| `errored` | a cell raised; `errors` names the cell and the exception |
| `missing` / `unreadable` / `empty` | no file, not a notebook document (not UTF-8, not JSON, or JSON whose top level is not an object), or no code cells |

An `unreadable` file is a finding, never a traceback: `verify` and `probe` report
it with `sealed: false` and `sourcesMatch: null`, list it under `unsealed`, and
the notebooks verdict reads `drift`, so it never passes for a sealed or current
report.

`errored` is caught even when the notebook was executed with `--allow-errors`,
which otherwise writes a red cell and exits zero.

### A green result needs a reachable red

Two independent ways a check proves nothing while looking like coverage.

`validation.trivialAssertions` catches the syntactic one. `audit.remediesWithoutControl`
catches the structural one: a remedy test that measures its own proposed
replacement and never exercises the declared formulation it corrects. With one
pole only, nothing in the measurement distinguishes a real improvement from a
number that would have passed whatever it was handed.

Every remedy test must show both poles on the same sweep:

```python
declared_survives += global_loss(losses) > 0.1        # Eq. (37) still penalizes
vanishes          += remedy_global_loss(losses, means) < 1e-5   # the remedy does not
```

Measured on this repository, one of the four remedy tests had no control: it
only ever called its own proposal. `audit.status` is `incomplete` while any
remains.

What counts as exercising the declared formulation is read statically from
`tests/test_remedies*.py`: a `test_remedy_<id>` must call something bound to
the target's own package, spelled any of three ways —

- a name imported from it, called bare: `from <Package>.kernel import f` then
  `f(...)`;
- an attribute call rooted at a name bound to it: `from <Package> import
  kernel` then `kernel.f(...)`, `import <Package>.kernel as k` then `k.f(...)`,
  or `import <Package>` then `<Package>.kernel.f(...)`;
- a call to a function defined in the same file that does either, followed
  through any number of such helpers.

Importing the package without calling into it, handing a function along
without calling it, or calling a method of an unrelated import is still no
control.

### Assertions that cannot fail

`validation.trivialAssertions` lists two shapes: asserting a truthy constant,
and comparing an expression with itself. The scan covers the whole test module,
not only `assert` statements — the one that got through this repository fed a
counter,

```python
frozen_unchanged += adaptation(w) == adaptation(w)   # always true
assert frozen_unchanged == SWEEP_SIZE                # perfectly legitimate
```

and stayed green through three full rounds of the scenario battery. Looking only
inside assertions finds the comfortable case, not the dangerous one. `!=` is
exempt: `x != x` is the standard NaN test.

`validation.status` is `ok` only when the smoke test exists, the notebook is
`executed`, and no trivial assertion is present. Never report the ladder as run
on anything else.

## The audit bridge

`verify` also reads `tests/findings.py` statically and reports an `audit`
section. The contract mirrors the invariant bridge: every declared finding needs
a `test_finding_<id>` proving the defect is real and a `test_remedy_<id>`
proving the proposed correction resolves it without breaking anything already
established.
A finding whose remedy the bound revision has adopted is the one exception to
the second half: its remedy test is retired by design (see
[After adoption](#after-adoption-the-remedy-becomes-an-invariant)), so it is
listed under `audit.adopted` (present only when some finding is adopted)
instead of `remediesWithoutValidation`.

```json
{
  "audit": {
    "status": "ok",
    "findings": [
      { "id": "local_penalty_guarantee_is_vacuous", "kind": "overstated-claim",
        "status": "theorem", "rate": "200/200",
        "equations": ["38"], "remedyEquations": ["38"] }
    ],
    "findingsWithoutEvidence": [], "findingsWithoutRemedy": [],
    "remediesWithoutValidation": []
  }
}
```

`kind` is one of `ill-formed`, `underspecified`, `missing-complement`,
`overstated-claim`, `ill-posed-objective`, `loose-constant`. `status` is
`theorem` (holds across the whole sweep) or `tendency` (holds at the declared
rate and must not be asserted as a law).

Both halves matter. Validating the remedy is what caught the second finding in
this repository: the first proposed fix mirrored the shape of Eq. (38), and the
sweep showed that shape cannot damp anything — which turned out to be a defect
in Eq. (38) itself, not in the fix.

### `admit` — admissibility is ruled on first

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py admit \
  --target implementations/<repo> --name <Name> --revision research-concept-r05.md
```

```json
{ "status": "admitted",
  "admitted": ["local_penalty_guarantee_is_vacuous", "..."],
  "inadmissible": {},
  "introducesNotation": { "confidence_is_an_unconstrained_decision_variable":
                          ["\\operatorname{sg}", "\\lambda_{\\mathrm{conf}}"] },
  "record": "tests/admissibility.json" }
```

The ruling is written into the target and the remedy suite reads it before
measuring anything: without it every `test_remedy_<id>` fails immediately, and a
finding ruled inadmissible is never measured while the others still run. Only
the verdict travels — the revision's text stays in the forge.

Ruled against a successor that already took a remedy in, the finding is not
inadmissible for its adoption marker being gone — that absence is the adoption.
Its verdict is admissible, introduces nothing, and carries
`"adopted": {"revision": "<successor>", "matched": [<expected forms found>]}`;
the command's output lists it under `adopted` (a key present only when some
finding is adopted). The key is optional: a ruling
without it reads exactly as before. A marker gone with no expected form in its
place (`changed-unrecognized`) is still ruled inadmissible.

An audit that found nothing is ruled on explicitly, never by default:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py admit \
  --target implementations/<repo> --name <Name> --revision research-concept-r05.md \
  --no-findings
```

With `tests/findings.py` declaring `FINDINGS = []`, plain `admit` still
refuses `NO_FINDINGS` (its detail names `--no-findings`): a list nobody has
filled in yet reads exactly like an audit that found nothing, so only the flag
records the second. It writes an empty ruling (`"findings": {}`,
`"noFindings": true`) bound to the revision's bytes, and answers
`"status": "no-findings"`. `verify` then reads `audit.status` as `ok` and adds
`"noFindings": true` to `audit`. The ruling voids itself like any other: a new
revision makes it `stale` (`audit` back to `incomplete` until it is ruled
again), and a finding declared afterwards is unruled. With findings declared,
`--no-findings` refuses `FINDINGS_DECLARED` and writes nothing.

Refuses `REVISION_UNREADABLE` when the pinned document 0 revision cannot be
read, and, under a profile declaring more than one document,
`DOCUMENT_REVISION_UNREADABLE` when a declared document beyond it has no
readable revision of its own (no family found, ambiguous families, or a
discovered name that does not read) — the same code and cause every other
binding-write command shares.

Order is the whole point. A remedy that cites a missing equation or leans on
undefined notation would otherwise be swept over 200 configurations, and those
numbers would read as evidence for something that should not have reached the
bench. `verify` requires the ruling to exist, to cover every declared finding,
and to have been issued against the same revision bytes; anything else leaves
`audit` at `incomplete`.

### Sound is not the same as complete

`audit.compatibility` answers a different question from the sweep: can the
remedy be written inside the proposal as it stands? Each finding declares `uses`
— notation the remedy leans on, which must appear verbatim in the bound
revision — and `introduces`, notation it would add.

| status | meaning |
| --- | --- |
| `ok` | every cited equation exists, all notation is already defined, nothing new |
| `needs-deliberation` | sound and validated, but it would add notation |
| `incompatible` | cites an equation the revision does not have, or leans on undefined notation |
| `unknown` | the revision could not be read; nothing is concluded |

`needs-deliberation` propagates to `audit.status`, so a remedy that would extend
the notation can never be reported as settled. On this repository three remedies
are expressible as they stand, and the fourth — freezing the confidence with
`sg[·]` and adding `L_conf` with its own coefficient — introduces three symbols
the revision does not define. That is a decision for the deliberation, not a
verdict this skill may issue.

### `compose` — the remedy takes the entry's place

A deliberation replaces a whole entry, and an entry is almost always more than
the equation at issue. `compose` substitutes the remedy inside the resolved
entry's own text rather than handing back the bare block, so every neighbouring
line the entry carries survives:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py compose \
  --target implementations/<repo> --finding <finding-id> --entry-text -
```

`--entry-text -` reads the entry from stdin, which is what you want for anything
longer than a line. The finding's own `remedy_block` supplies the replacement,
and the equation's `\tag{n}` is the identity used to find what it replaces — so
the substitution lands on the equation the finding names and not on whatever
happens to look similar.

Refusals are named rather than silent: `NO_SUCH_FINDING`, `NO_REMEDY_BLOCK` for a
finding whose correction was never written, and `EMPTY_ENTRY`.

## Reading `verify`

Two independent findings, reported separately:

- **structure drift** — the layout no longer matches, or `staleReferences` lists
  a file addressing `<folder>/<Category>` that does not resolve. Both the
  textual form and the chained quoted form (`root / "Alpha" / "Results"`) are
  detected, and an **empty** directory counts as unresolved: the content it
  named is gone. A lone quoted segment (`root / "data"`) is never flagged,
  because fallback probes for optional dataset roots are legitimately absent
  and burying the real finding is worse. Fix with `plan` → `apply`.
- **fidelity drift** — `staleModules` implement an older revision than the one
  in `--revision` (a module bound to another document label's lineage under a
  keyed `revision` is listed in `otherLineageModules` instead); `invariantsWithoutTest` are claims declared in code with no
  test enforcing them. Both need the user's decision before you touch anything.

Twelve more are reported and none of them is a finding, which is exactly why
they were easy to leave undocumented:

- **`coupling`** — which notebook cells reach into the target's internals instead
  of going through its declared surface. It **never gates**: it is a static
  reading, and a cell that reaches inside is sometimes the right thing to have
  written. Read it before deciding a notebook is portable, and do not treat a
  non-empty result as a defect to fix on sight.
- **`lfs`** — which large files under the target are real content and which are
  still unfetched pointers. A pointer is not a missing file and not a broken
  one; it is a file nobody has paid to download yet. Read it when a run reports
  data it cannot open, because that is what it usually is.
- **`position`** — the execution sequence's derived state, read from
  `<Name>/AGREED.md`'s own position section. Every mark is measured, never
  asserted: `sequence` lists each step's disk mark beside what the evidence
  actually says, `disagreements` names a mark contradicted by measurement,
  `unbacked` names a mark that is ticked with nothing measured behind it (an
  assertion, not a reading), and
  `unmeasured` names a witness this invocation could not check at all (most
  commonly `@shard` without `--shards`). It **never gates** — read it before
  telling a human a step is done. A `disagreements` entry is cleared by a
  `position` refresh, which rewrites a contradicted mark on the spot; an
  `unbacked` one is not, because that same refresh deliberately never rewrites
  a mark it could not measure. Run `position` there and read the `resolve` it
  prints — see "`unbacked`, and the `resolve` that clears it" below.
- **`agreements.witness`** — a nested reading of every checklist item's
  optional trailing `` `test_<id>` `` token (`settle --witness` is the only
  command that ever writes one). Three states, never collapsed into one
  another: `unwitnessed` (the line carries no token — a state, not a
  failure), `unmeasured` (a token is declared but this run could not, or
  would not, call it a contradiction — this CLI never executes a suite, so
  even a token whose function name *is* found among `test_<id>` functions
  stays `unmeasured`, never "proven"), and `disagrees` (declared, `tests/`
  is readable and fully parsed, the item is ticked, and the declared
  function is absent). Two more keys appear only when non-empty: `decided`
  (ticked witness-less lines closed by `settle --done --unwitnessed`, each
  `{text, reason, session, at}`) and `handTicked` (ticked witness-less lines
  with no such recorded act); neither counts as witnessed, and both lines
  stay listed under `unwitnessed`. `summary` prints `"N of M witnessed"` on every run,
  including a target with zero declared tokens (`"0 of 0 witnessed"`) —
  silence never stands in for "nothing is declared". It **never gates
  here** — `close` is the one place `disagrees` refuses
  (`AGREEMENT_DISAGREES`); `verify` and `probe` only ever report it.
- **`toDiscuss`** — one directly runnable, `shlex.quote`-escaped `discuss`
  command per `audit.localRemediesNotWritten` finding id, asking whether
  that finding's local remedy is written now or deliberately deferred (and
  why). Question text derives from the finding id alone, never a count or
  anything else that could vary between calls while the same finding stays
  unwritten — run it verbatim, or run `discuss` by hand. Never published
  for `prose.staleRevisions`/`unresolvedSymbols` (unbounded per call, and
  the engine already declines to judge them) or `agreements.witness.
  unwitnessed` (a legitimate resting state, not an open question). It
  **never gates** — publishing the command lowers the friction to ask; it
  does not prove whoever answers it is the operator.
- **`undeclaredOptional`** — every optional key a DECLARED `search` or
  `distribution` block left unanswered: `search.record`,
  `search.currentWhen`, `distribution.currentWhen`,
  `distribution.shardsRoot`. Each entry names
  its `section`, `field` and the exact `consequence` its absence carries —
  e.g. without `search.record` nothing was ever told which artefact the
  search writes, so `recordFound` answers `null` on every run and `probe`
  keeps answering `search-first`; without `search.currentWhen`, a found
  record is trusted on the
  strength of being present, never checked against the code that produced
  it. **Reported, never demanded**: a target with no search, or no split
  run, is asked nothing here either — the same restraint every other
  optional field in this file already keeps. It **never gates** — an
  unanswered optional field is a legitimate resting state, not a defect;
  this only makes the option visible. It carries every unanswered optional
  field MINUS the ones `undeclaredBlocking` reports below: a field the
  target's own sequence is waiting on is not optional in any sense this
  word carries, and leaving it in a list called `undeclaredOptional` is
  what let one be read as "unanswered, fine" four ordinals before the flow
  died on it.
- **`undeclaredBlocking`** — the other half of that absence, and the half
  `undeclaredOptional` cannot honestly hold: an undeclared optional field a
  witness in the target's OWN declared sequence cannot be measured without,
  so what its absence costs is a declared step rather than a reading. Each
  entry carries `section`, `field`, `evidence` (the key that field produces),
  `blockedBy` (every sequence item measured through it, with its witness),
  `blockedSteps` (every declared step whose `advances` ordinal sits above the
  earliest of them), the `consequence` — the field's own composed into a
  sentence naming the ordinals and the steps — and an `exit`. **The set is
  derived, never listed.** Each roster entry states only what it feeds, and
  blocking is the join against the sequence: an item whose `measuredBy` head
  is that key. The head and never the whole string is what keeps the two
  halves of a section apart — `search.currentWhen` and
  `distribution.currentWhen` are corroborators, never a head, so they narrow
  a reading and stay above — and it sorts the record kinds for free, since a
  named `@record:level <name>` is measured through its own `__records__`
  entry while the two-state `@record` beside it is measured through
  `search.recordFound`. `[]` when the target declares no ordered flow, when
  no unanswered field's key is named by any item, and when every such item
  sits at or above the furthest ordinal any step advances — the same rule
  `unfinishableFlow` keeps, read off `cmd_step`, which refuses only on items
  strictly below the ordinal a step advances. It **never gates**: the
  refusal it reports ahead of is unchanged. Its `exit` is a **question and
  never a command**, because the one act that clears it is an edit to the
  target's own benchmark declaration and the forge authors no target
  declaration — so what you get is the question and the directly runnable
  `discuss` command that opens it, exactly as the `POSITION_SHARDS_
  UNDECLARED` refusal already publishes one.
- **`undeclaredLadder`** — the ordered rung ladder `__levels__` names, in
  the case where it names none: `declaration`, the `path` of the file that
  would carry it, and the exact `consequence` of leaving it empty. That
  consequence is the point, so it is spelled out rather than named:
  `POSITION_RUNG_SKIPPED` — the refusal that stops a pass sealing at a rung
  whose predecessor the evidence has not reached — can never fire against an
  empty ladder; `position.attainedLevel` stays `null` on every run, because
  there is no rung name to answer with; every sequence item stays two-state,
  since a `:level`-marked witness is refused outright
  (`POSITION_LEVELS_UNDECLARED`), so a step that got part of the way has no
  rung to be recorded at; and `--target-level` accepts any word, because
  `POSITION_TARGET_LEVEL_UNKNOWN` compares against a declared vocabulary and
  there is none. `null` when a ladder is declared, and `null` for a target
  with no benchmark package to declare one in — `structure.scaffoldGaps`
  already names that missing file. **Reported, never demanded**: a
  repository whose steps are all two-state legitimately has no ladder, and
  the forge never invents a rung name on its behalf. It **never gates**.
- **`unreachableLadder`** — the other half of the same declaration, and the
  one `undeclaredLadder` cannot reach: a ladder that WAS named, long enough
  that the sequence beside it can never climb to the launch floor. It carries
  `levels` (the ladder as declared), `requiredLevel` (the rung
  `launch_available` floors a launch at, `levels[-2]`), `highestAttainable`
  (the highest rung every leveled item in the sequence could EVER grade
  satisfied at), `cappedBy` (the ordinals and witnesses holding it there) and
  the `consequence`. It fires only when the second sits strictly below the
  first — from four declared rungs up, with one leveled `@rehearsal` item
  anywhere in the sequence: `smokeReady` is two-valued, so that item can never
  prove more than the floor plus one rung, and `position.attainedLevel` is the
  highest rung at which *every* leveled item grades satisfied. `gate` then
  answers `RUNG_NOT_ATTAINED` on every call, naming a rung nothing that can
  run will reach. Two exits, both the target's own: declare at most three
  rungs, or drop the `:level` marker from that item and record it two-state
  (the grammar's default). A sequence with no leveled item attains the rung
  its position aims at, so after the second exit the position must aim at
  the launch rung (`position --target-level <requiredLevel>`) before `gate`
  passes. The forge takes neither on its own — a launch floor
  that moved with whatever the sequence happens to hold would let *adding* a
  leveled item quietly *lower* the threshold for every item beside it. `null`
  when the ladder and the sequence can meet, and `null` below two rungs, where
  the rung threshold does not apply at all. It **never gates**.
- **`unfinishableFlow`** — an ordered flow the target cannot walk to the end
  of below its own declared scale, said before the first step runs. It carries
  `requiredScale` (the scale the search declares for itself, which is what
  decides), `blockedBy` (every sequence item a run below that scale can never
  tick), `blockedSteps` (every declared step that must wait behind the earliest
  of them) and the `consequence`. The pair that makes an item unsatisfiable is
  two-state **and** graded against a declared scale, never two-state alone: a
  two-state `@notebook` item is satisfied by a notebook executed against these
  sources and ticks fine at pilot, while a two-state `@record` item is graded on
  `search.scaleSatisfied` and derives `false` until the full scale is reached —
  with no rung for a smaller run to earn partial credit at. `step` then refuses
  `STEP_SEQUENCE_NOT_REACHED` for every step above it, on every call, while
  `pilotCompleteness` asks for that same flow to finish at pilot. The exit is
  the target's own and is already built: mark that item leveled and give it a
  named witness, `@record:level <name>`, backed by one `__records__` entry per
  record the flow actually produces, each with its own `path` and its own
  `requiredScale` — a named entry is graded against ITS own scale, so the
  record a smaller run leaves behind reaches a rung a smaller pass can be
  sealed at while the entry declaring the full scale still reaches the top.
  `null` when the search declares no scale, when no item is graded against one,
  and when no step waits behind such an item. It **never gates** — the refusal
  it reports ahead of is unchanged, and nobody is let through any earlier.
- **`undeclaredProduces`** — one entry per declared `__steps__` step that names
  no `produces`, the list of path roots (relative to the product folder) that
  step and only that step writes into. Not a defect and never a gate: it names
  what the absence costs. `step` snapshots the product folder before and after
  every run and reports `wrote`; with no declared root it can tell neither a
  run that returned having written nothing from one that produced its whole
  output, nor a run that stayed in its own tree from one that wrote into a
  neighbour's — the second of which was measured twice in one day on one
  repository, each time reported as `returned` and caught only by a digest
  compared by hand. Declare the roots, or leave the reading switched off
  knowingly. The kit ships the key in its own `__steps__` example, so a
  repository built from zero is asked rather than defaulted past.
- **`undeclaredStepNotebooks`** — the same declaration one reading deeper, and
  the half `undeclaredProduces` cannot answer: one entry per declared
  `__steps__` step that names no notebook among its `produces` roots. A pilot
  is the declared flow walked with the declared notebooks, and a step's
  notebooks are read off those roots and off nothing else, so a step naming
  none is walked by calling the target's own library while the notebook that
  would carry the same work to a worker elsewhere goes untouched by the very
  run meant to validate it. It reads that one declaration and **never the
  position sequence**: a notebook is also reachable through the item at a
  step's `advances` ordinal, and a step reached only that way is named here
  anyway, because a sequence witness is a mark in `AGREED.md` that a repository
  built from zero has not written — consulting it would go quiet on exactly the
  repository this exists for. The exit for that false positive is the cheap
  one: name the notebook in `produces` too. The shape it asks for is two steps rather than one,
  each naming its own root under `Notebooks/`: one that **computes** —
  orchestrating the library, writing data, drawing nothing — and one that
  **draws**, reading what the first left behind and rendering tables, figures
  and conclusions. Collapsing them is a legitimate design and this never
  refuses it; what it costs is that a figure cannot be redrawn without paying
  for the computation again, and that whichever half sits outside a notebook is
  the half the pilot never exercised in the shape it will be sent in. It names
  every step that owns no notebook, **including one that declares no
  `produces` at all** — deliberately not subtracted from `undeclaredProduces`,
  because `[]` here has to mean *every declared step owns a notebook* and
  subtracting would let a repository whose steps all declare nothing read
  empty. A new key and not a widening of `pilotCompleteness.withoutNotebook`:
  that one is computed from a pilot's own evidence and says *this repository
  opened no notebook here*, after a run; this one is read off the declaration
  alone and says *nobody ever asked it to have one*, which is the question a
  repository built from zero has to meet before any run exists. `[]` when every
  declared step names one, when no step is declared, and when there is no
  benchmark package to declare one in — `structure.scaffoldGaps` already names
  that missing file. It **never gates**. The kit ships both kinds of step in
  its own `__steps__` example, so a repository built from zero meets the
  pattern rather than discovering it after a pilot has run.
One key sits outside that tally because it is not always there.
`launchLadder` is what the ladder still owes a launch, read before any job
is generated instead of refused one act at a time at the launch.
`rehearsalWitnessMissing` lists each job (a discovered job folder, or the
`job` a `placement: "remote"` step declares) whose ladder names no
`@rehearsal <job>` item, as `{job, step, beforeOrdinal}`: `step` and
`beforeOrdinal` name the item that runs the job remotely, which is exactly
where `position --reconcile` inserts the missing rehearsal (`null` when no
item runs it, and reconcile then appends). Without that item `offer`
publishes no `launch` and `gate` refuses `SEQUENCE_NOT_REACHED`.
`unbackedOrdinals` lists the ticked items nothing measured, which `gate`
refuses as `POSITION_UNBACKED`; `resolve` is the `position` command that
clears them (`--reconcile` when a rehearsal is missing). Present only when
it owes something, so a target that never reaches a remote step reads
unchanged. It **never gates**; `launch-plan` reports the same key per job.

Omit `--revision` and `fidelity.status` is `unknown`: the modules' declared
revisions are still listed, but nothing is compared. Never report an
implementation as up to date from an `unknown` run.

`fidelity.status` carries four values, and the headline never reads better than
the block underneath it:

| value | meaning |
| --- | --- |
| `unknown` | no revision could be established at all — none was given and none discovered — so nothing was compared |
| `drift` | something that exists is defective: a stale module, missing provenance, an untested invariant, or an arm that never calls what it declares |
| `undeclared` | the Benchmark package exists and every block of `__benchmark__` is still at its scaffolded empty value; `fidelity.benchmark.status` reports the same word |
| `ok` | a declared benchmark, and none of the above |

`drift` outranks `undeclared` on purpose, the way `unfaithful` already outranks
`stale` inside `fidelity.benchmark`: a stale module is a defect in something that
exists, and an undeclared benchmark is the absence of a declaration. An
**absent** Benchmark package is deliberately not folded in — there is nothing to
be unfaithful to, and `structure.scaffoldGaps` already names the missing file.

### Which revision counts as the newest

Without `--revision`, `verify` derives a family from the name the bench itself
declares and discovers the newest member. Only **published** revisions are
eligible: a revision is published when the deliberation skill writes the artifact
marker as the file's first bytes, and a draft, an export or a copy dropped into
the same directory carries no marker. Before that rule existed, such a file
became "the newest" and every module was reported stale against a document nobody
had published.

The discriminator is the marker, never a filename shape — the resolver knows no
naming convention, by design, so a forge whose revisions are `draft-4.md` is
served by the identical code. Three additive fields say what discovery saw:

| field | meaning |
| --- | --- |
| `fidelity.markerOwned` | `true` when at least one candidate of the family carries the marker, so only marked candidates were eligible; `false` when none does and resolution is exactly what it always was |
| `fidelity.nonManagedCandidates` | the unmarked candidates that were passed over, named rather than silently filtered |
| `fidelity.revisionTie` | candidates tying on the digit tuple (`draft-1.md` and `draft-01.md` are one family and one key); the deterministic pick is preserved and the ambiguity is reported |

All three are reported and none of them refuses: `verify` reads, and a stray file
in a directory must not stop the whole check. The filter applies to discovery
only — an explicit `--revision` is read verbatim, whether or not it is marked.
