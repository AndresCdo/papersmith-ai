## `defect` — declare a forge file broken

Records that some file this forge itself ships is currently wrong — a bug in
`implementation_cli.py`, a stale claim in `SKILL.md`, anything under
`skills/`. While it stays open, `step`, `gate`, `offer`, `close`,
`settle`, `apply`, `admit` and `materialize` all refuse `FORGE_DEFECT_OPEN` for
this exact `<target>/<name>`; `probe`, `verify`, `position`, `plan`, `compose`,
`handoff`, `discuss` and `propose` stay reachable throughout. Both rosters name
every verb: a verb missing from both reads as undecided, and the two that were
missing turned out to sit on opposite sides — `materialize` refuses, `propose`
does not. `main()` also appends this
same kind of event on its own, with no `defect` call at all, the moment any
OTHER exception reaches it while dispatching a command — see SKILL.md's
"When the forge itself crashes mid-flow".

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py defect \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --file skills/proposal-implementation/scripts/implementation_cli.py \
  --detail "cmd_step ignores STEP_MALFORMED for an entry missing 'function'"
```

```json
{ "command": "defect", "target": "<repo>", "name": "<Name>",
  "file": "skills/proposal-implementation/scripts/implementation_cli.py",
  "fileSha256": "<64-char hex>", "session": "<your-session-id>",
  "at": "2026-08-27T00:00:00Z",
  "detail": "cmd_step ignores STEP_MALFORMED for an entry missing 'function'" }
```

`--file` must resolve under `FORGE_ROOT/skills/`; a path outside that
tree refuses `DEFECT_FILE_NOT_FORGE_OWNED`, checked BEFORE existence, so this
command never reports on the existence of anything outside it. A path that
does not resolve to a regular file refuses `DEFECT_FILE_ABSENT` — declaring
against an already-absent path is refused rather than recorded, because the
honest reading of a `--file` nobody can find is a typo, not a forge bug; the
genuine case ("this module is missing") is declarable against the file that
fails to find it, which exists. `--detail` is optional free text and is
omitted from the ledger event entirely, never written as `null`, when not
given. Clearing happens the moment the named file's bytes change — editing
it, even to fix the exact thing declared, clears the defect; asserting the
fix in a fresh `--detail` on unchanged bytes does not. Deleting the file
after the declaration clears it too, on the same rule: an absent file can
never again match the recorded digest, so absence is treated as the
strongest possible change, not a bypass that needs closing.

## Probe — what stands between this repository and a benchmark

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py probe \
  --target implementations/<repo> --name <Name> --revision research-concept-r05.md
```

`--revision` is optional here for the same reason it is optional on `verify`:
omit it and the newest published revision of the family the bench declares is
discovered. Everything else is required.

```json
{ "status": "ok", "nextStep": "benchmark", "comparable": true,
  "backend": { "trainable": true },
  "results": { "status": "absent" },
  "remoteExecution": { "status": "absent", "jobs": [], "services": 0,
                       "smokeReady": {} },
  "kind": "read-only" }
```

`probe` runs nothing and changes nothing — `kind` says so in the output itself,
and the exit status is `0` whatever it finds. `nextStep` is the answer and there
is exactly one of them: the ladder is ordered, so the first thing standing in
the way is the only thing reported. The full set of values `probe` can return,
and which of them have their own `SKILL.md` section, is derived rather than
transcribed here — see
`NextStepSectionCoverageTests.test_every_value_the_cli_can_return_is_accounted_for`,
which scrapes both directly from the source rather than carrying a count that
can drift out of sync with it. Most values prescribe work and each has its own
section in `SKILL.md` — `convert`, `declare-first`, `env-first`, `wiring-first`,
`poll-first`, `pilot-first`, `pilot-decisions`, `search-first`, `report-first`,
`benchmark`, `validate` and `build-first`. A few have no section:
`nothing-to-compare` and `already-benchmarked` prescribe no work at all,
`piloted`'s own rule keeps its question open rather than handing over a list
of steps, and `declined` is this flow's own answer to "the person said no" —
twice.

**Prescribing no section is not the same as publishing nothing.** Most values
publish a `resolve` question or draft (below); only the terminal states that
name no work at all — `nothing-to-compare`, `already-benchmarked` and
`declined` — publish `null`, and they say so in `PROBE_NEXT_STEPS` rather than
by omission.

Never read past the answer for a reason to skip it. A rung fires because
everything above it is already settled, so the next one down says nothing about
whether the campaign is a good idea yet.

## The remote-execution seam

The commands that send work to a worker belong to the forge's
`remote-execution` skill, not to this one: `probe` and `verify` read the ledger
and the job folders, and never submit, poll or repair anything. But a reader
told to wait, or told a ledger has drifted, needs a name to type. Three
invocations, in the shape this flow reaches them:

```bash
# a submission is out and its answer has not come back — `nextStep: "poll-first"`
python3 skills/remote-execution/scripts/remote_cli.py poll \
  --submission-id <id> --backend <backend>

# the ledger and the service disagree — `remoteExecution` reporting drift or unreliable
python3 skills/remote-execution/scripts/remote_cli.py reconcile \
  --target implementations/<repo> --entrypoint <Name>/Notebooks/<notebook>.ipynb \
  --worker <worker> --backend <backend>

# there is no job folder for the campaign about to be offered
python3 skills/remote-execution/scripts/remote_cli.py generate-job \
  --target implementations/<repo> --service <service> --job-name <job> \
  --product <Name> --commit <sha> --repo-url <url> --repo-ref <ref> \
  --clone-path src --run-module <module> --run-function <function>
```

`generate-job` is what places `tools/<service>/<job-name>/`; nothing in this
skill scaffolds that directory, and there is no template for it here.

**The flags above are the shape, not the list.** Every one of these subcommands
takes more than is shown — overrides, rehearsal flags, resolution switches — and
they are documented once, in the `remote-execution` skill that owns them. A
second copy here would be a second thing to keep in step, which is the same
defect the tables in `SKILL.md` exist to prevent. `SKILL.md`'s own subcommand
table says which reported state routes to which command; this says how the three
a reader of this flow actually reaches are typed.

## Reading `probe`

`probe` looks and reports: it runs nothing, submits nothing, and never changes
the exit status. `nextStep` is the answer; everything else is what a human needs
in order to decide what to do about the answer.

Two facts about remote execution are reported beside that answer and gate
nothing, which is exactly what makes them easy to walk past:

- **`smokeReady`** — per job folder, whether a rehearsal has already passed on
  the commit that job is pinned to. `false` does not mean the job is broken; it
  means either that nothing has been rehearsed yet, or that the rehearsal on
  record was against a different commit. Read it before offering a long run: a
  rehearsal finds cheaply what the long run would find expensively. Recording one
  belongs to the `remote-execution` skill's own CLI — `probe` never submits.
- **`staleness`** — per job folder, inside `remoteExecution.jobs`. `fresh` means
  the pinned commit still matches the declared clone paths; `drift` means the
  repository has moved and the job would clone older code than the one on disk;
  `unknown` means the question could not be answered at all, because there is no
  git history or the pinned commit is not in it. `unreadable` is a fourth verdict
  and a different problem: that job's own `run-config.json` could not be parsed,
  so staleness was never attempted and a blank cell would have read as "nothing
  wrong".

A third fact rides inside `search.costForecast` (and the benchmark's
`projectedCost`): **`contention`**. A forecast scales one recorded duration,
and concurrent runs on one machine compete for it. With `parallelism` (a
positive integer) in the record's `reduction`, the forecast echoes it and reads
`contention: "included"`: it is that run's own duration and holds at that
parallelism only. Without it, `parallelism` is `null`, `contention` is
`"unmeasured"` and `basis` says the projection is single-process; no
contention factor is supplied. A `parallelism` of another shape comes back as
`parallelismMalformed`. Before planning eight concurrent runs from a
single-process forecast, pilot at eight and record `parallelism: 8`.

The first two are not rungs on the ladder, and that is a position rather than an
oversight: the fact as computed cannot tell a repository that is not ready apart
from one that never sends work anywhere. `SKILL.md`'s Output Contract carries the
argument and states what would change it.

**A reported state that names work publishes the way out of it.** Two of them
do, beside the fact itself, in the same `{kind, question, command}` shape a
refusal's own `resolve` carries:

- **`remoteExecution.resolve`** — non-`null` exactly when the ledger reports
  `drift` or `unreliable`, on `verify` and on `probe` alike, because both read
  one function. It publishes the QUESTION rather than the command, and the
  question says why: `remote_cli reconcile` is the act, and two of its four
  required flags are values this section may not print — a worker id is a
  service account's username, which is why `workers` beside it is a count, and
  a backend name is a service name. The `discuss` command it carries does run
  unedited; paste it, answer it, and the answer lands in the record.
- **`structure.unparsableTests`** — the test files under `tests/` whose source
  could not be parsed, so nothing could be read out of them. A gap key names a
  file that is MISSING; this one names a file that is there and unreadable, and
  the difference matters because a suite that cannot be parsed is not a suite
  that passes. `[]` when every test file parses.
- **`structure.resolve`** — a list, one entry per gap key (`scaffoldGaps`,
  `objectGaps`, `harnessGaps`) that names anything, `[]` when the repository is
  fully materialized. Each entry names the exact `materialize --stage` that
  writes those files and the exact files it would write. A question again, and
  again the reason is in it: `--plan` is an approval a human gives, and a
  published command that generated its own approval would answer the gate
  rather than pass it; `--seed` is the number the scaffolded experiment draws
  from, which no skill may pick for a repository.

**`notebookPilot` is the third, and it is a join rather than a fact.**
`remoteExecution.notebookPilot` asks, per generated job, whether the notebook
that job would run is one the pilot actually walked. It reads no disk of its
own: the job's `run.notebook` comes out of the same `run-config.json` its
`staleness` came from, and the walked set is `pilotCompleteness`'s own. Three
answers and one shape — `piloted`, `unpiloted`, `not-applicable` — with every
row carrying `job`, `notebook`, `pilotRelative` and `status` whichever answer it
got. `unpiloted` means the pilot never opened that file, or that the job's path
is not one the pilot's vocabulary can express; `not-applicable` means the job
declares the callable shape and names no notebook, which is a different fact
from a comparison that came out wrong and is reported as one. `status` is `"ok"`
or `"unpiloted"` for the whole set, `unpiloted` names the jobs, and `walked`
names every notebook the pilot opened, so a mismatch can be read without
re-deriving either side. It gates nothing: read it before offering a campaign,
and say plainly which notebook is about to be run untested.

**`pilotCompleteness` is a rung, and two of them.** It answers whether the flow
the target declared has actually finished at pilot: `status: "undeclared"` when
no `__steps__` entry carries an `advances` ordinal at all (the rule does not
apply, and the ladder answers what it always did), `"incomplete"` while any step
is short, `"complete"` once none is. `incomplete` names the steps still short —
read that, not a count. Each row says why: `ran` is the step's own ledger verdict
(`null` is unmeasured, which includes a run recorded against a suite that has
since moved), `notebooks` are the files it owes, and `notebooksCurrent` is
whether all of them are executed against these sources. Existence is not
evidence — a template copied into place and an executed report look identical
until the execution counts are read.

**Every declared step counts, not the ordered subset.** A row exists for every
`__steps__` entry: the ones carrying an ordinal first and in that order, then the
rest in name order with `advances: null`. The ordinal says where a step goes, and
it never said whether the step has to run. Measured, and the reason this changed:
a repository declaring ten steps carried no ordinal on four of them, none of the
four had ever run, two of their notebooks held zero executed cells — and `probe`
answered `pilot-decisions`, which offers the remote worker. The gate was reading
six tenths of the flow and reporting on all of it.

**The notebooks a step owes come from two links the target already writes.** Its
own `produces` roots, where a root under `Notebooks/` names a notebook it renders
— the half that needs no ordinal, and therefore the half that works for the
entries above; and, when the step carries an ordinal, the operand of the sequence
item at it whenever that item's witness is a notebook. The union, never one or
the other: dropping the second would lose a check today's targets already have.

**Whether the pilot opened a notebook at all is said per step, zero included.**
A pilot is the declared flow walked with the declared notebooks, at whatever
reduced scale the target declares, so that the artefacts that will later be sent
have been executed and read first — and a step the flow ran without opening one has
not had that done for it. Every row carries `notebookCount`, and
`withoutNotebook` names the steps whose set came back empty, beside its own
`withoutNotebookNote`. It gates nothing and refuses nothing: a target may
legitimately keep its computation in a library and render nothing of its own, so
the step's verdict and the ladder's answer are exactly what they were. It is
reported because it was invisible — measured, at four declared steps in ten whose
notebooks the flow never executed, one of them the file a remote worker would have
been sent — and the count is on every row rather than only on the zeroes, so a
reader learns what the check watches before the run where it decides something.

**`unmeasurable` sits beside `incomplete`, and it is not a softer version of
it.** It names the steps that declare no `produces` roots, so nobody could look
at what they rendered. Such a step has not failed the pilot — its own run still
decides its row — and the top-level `note` says exactly what the missing
declaration costs. `incomplete` asks a reader for a run; `unmeasurable` asks for
a declaration.

While it is `"incomplete"` the answer is `pilot-first` and the offer of the
declared scale is withheld: the outputs are what anybody reads to know the agreed
thing is there, and there are none yet. Once it is `"complete"` the answer is
`pilot-decisions` until every step has been decided — one `discuss` bucket per
step, asking how the full run carries it. Both rungs fire with nothing to
compare as well: a target with no prior-work package under `src/` answers
`pilot-first` and then `pilot-decisions` while either condition holds, and
`nothing-to-compare` only after both are settled. Read `remoteExecution.necessity`
alongside those questions; it classifies job folders rather than steps, so it
informs the decisions and never makes them.

Two more fields are reported beside `nextStep`, and they are the answer to
"what do I do about it" — published by the engine rather than composed by
whoever reads the output:

- **`resolve`** — what this answer's work actually is. `{kind: "command",
  command}` where the flow can name the whole exit (`env-first` resolves to
  `implementation_cli.py env --target <t>`; run it unedited). `{kind:
  "question", question, command}` where the next act is a decision, in which
  case `command` is the runnable `discuss` invocation that opens it. `null`
  only at `nothing-to-compare`, `already-benchmarked` and `declined`, the
  three answers `PROBE_NEXT_STEPS` declares terminal. `declined` is a
  comparison the person said no to; the offer stays remembered and does not
  re-fire unless the situation it was declined against genuinely changes.

  **Wherever the flow reaches the point of running experiments, the question
  is the same one**: continue the flow toward the declared scale, or complement
  the experiments first. Four answers reach that point — `benchmark` (the
  offer to run), `validate` **reached from an absent benchmark package** (the
  acid test: the method alone, against its own declared prediction, once the
  comparison has been declined), `piloted` (a run already made below the
  scale it declared) and `search-first` (a declared search that has chosen
  nothing yet, and a search is an experiment with a scale of its own).
  `search-first` used to publish nothing at all.

  **`validate` reached from `already-benchmarked` (Unit 6b, design D23a-c) is
  the one exception**: a REPORTING state, not an offer to run, so it asks the
  repair choice instead — do the transition now, or record why it is
  deliberately deferred — never the experiment choice above. A comparison
  that has already completed already measures the method alone on the same
  data an acid test would use, so accepting never spends machine time; it
  hand-edits the benchmark declaration's own `arms` block to undeclare the
  rival, re-sealed with `materialize --authored`, and touches nothing else —
  not `Results/…`, not an executed notebook or its stamp, not a ledger event.
  See `SKILL.md`'s own `### nextStep: "validate"` section, "Two transitions,
  and they are not symmetric", for the full account of both directions
  (test → comparison reuses `build-first`'s own token with no new machinery
  at all; comparison → test is the one described here).

- **`toDiscuss`** — the question-shaped half of `resolve`, as a list, so a
  reader can treat every open question the same way whichever command reported
  it. Each entry is one directly runnable, `shlex.quote`-escaped `discuss`
  command. For `piloted` and `search-first` the question names the target/name
  pair and the DECLARED scale the protocol asks for — never the currently-
  achieved count, which climbs on every poll while the decision has not changed.
  Run it verbatim, or run `discuss` by hand. It **never gates** — the same
  non-goal as `verify`'s own `toDiscuss` above.

`wiring` and `validation` are the two draft payloads `PROBE_DRAFTS` can
publish (design D12, replacing a single `wiring: bool` flag). `wiring` is
reported at three answers: `benchmark`, where the draft is the raw material
the run offer is built from; `wiring-first`, where an arm declares
mathematics it never calls and the draft is the very thing that state is
missing; and `build-first` (design D21), when it is the comparison's own
decision that was reopened or freshly accepted. It was guarded on
`benchmark` alone, and because the `wiring-first` override runs before that
guard, the one answer naming missing wiring came back with `wiring: null`.
`validation` is reported at two answers: `validate` **reached from an absent
benchmark package** — the acid test's own draft: the method's modules with
no rival, the target's own `__levels__`, a `placement` section naming
`local`/`remote` and deciding neither, and a proposed record entry — and
`build-first`, when it is the acid test's own decision that was reopened or
freshly accepted. `build-first` never publishes both at once: exactly one of
`wiring`/`validation` is non-`null` there, by which decision routed to it
(`decisions.comparison.decision` or `decisions.validation.decision`), the
same discipline every other rung's `null`-elsewhere shape already keeps.
`validate` **reached from `already-benchmarked`** (Unit 6b, D23b) reports
`validation: null` — a REPORTING state never proposes a run, so no draft of
how to wire and run one rides beside it.

- **`walk`** — where this repository stands in its own declared flow. Read it
  when you are opening a clean repository to run the flow from the top: it
  answers *where am I*, not *what is broken*, and nothing in it is a finding.
  Each declared step reads `notWalked`, `unfinished` (a `started` ledger event
  with no terminal partner — a run that was killed, whose product is partial)
  or `walked`, beside the `rung` its position item grades at, so a step walked
  at the floor and one walked at the top are not the same answer. Each
  result-rendering artefact in the product tree inherits the state of the step
  that renders it, through that step's own `produces` roots; one claimed by
  several steps is only as walked as the least walked of them. An artefact no
  declared step renders reads `outsideTheWalk` — that is a description of the
  artefact, not an accusation: a repository legitimately carries a whole side
  axis of work its agreement does not adjudicate. `witnessed` says whether some
  position item names that artefact, as a fact and never as a verdict. No
  reason is offered for an artefact being outside the walk, because nothing a
  target declares today can state one and this skill never invents a
  declaration to fill a field.
