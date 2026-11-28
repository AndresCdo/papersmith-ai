## Output Contract

Report: the bound revision, the target path, the migration commit hash (if
any), the object → module map, the test result, and every verification status
`verify` returns, separately. There are twenty-four of them, and a list written
inline is a list that loses one — two of these were computed, returned and named
in no doctrine at all, so a reader met them first in the JSON:

| Status | What it reports | Gates? |
| --- | --- | --- |
| `structure` | Missing directories, stray modules, unparsable tests, stale references and scaffold gaps, plus `resolve` — one published exit per gap key that names anything, `[]` when nothing is owed | Yes — `drift` is a layout that no longer matches |
| `priorWork` | That prior work is untouched | Reported whatever it says |
| `agreements` | The state of `AGREED.md`, item by item, plus a nested `witness` dimension: `unwitnessed`/`unmeasured`/`disagrees` texts and a `summary` field ("N of M witnessed") printed on every run, including "0 of 0 witnessed"; `decided` (witness-less lines closed by `settle --done --unwitnessed`, with reason and session) and `handTicked` (witness-less lines ticked with no recorded act) appear only when non-empty and never count as witnessed | `open` items: yes — never report work done while one is `open`. `witness.disagrees`: **never here** — reported only; `close` is the sole place that refuses `AGREEMENT_DISAGREES` |
| `position` | The execution sequence's derived state, read from `<Name>/AGREED.md`'s own position section: which steps are measured done, which disagree with their disk mark, which this invocation could not measure at all | **Never** — a derived fact, reported so a human can decide about it |
| `prose` | Historical revision mentions and symbol-shaped configuration keys | Reported whatever it says; these are facts, not verdicts |
| `search` | Whether a declared search says enough about itself for its chosen value to mean anything | Yes |
| `distribution` | What a run split across shards declares, and whether the shards that arrived agree | Yes |
| `remoteExecution` | The state of the remote-execution ledger and its job folders, plus `resolve` — the published exit for `drift` and `unreliable`, `null` for every state that names no work | Yes |
| `coupling` | Which notebook cells reach into the target's internals instead of its declared surface | **Never** — a static fact, reported so somebody can decide about it |
| `fidelity` | The revision each module is bound to, provenance, untested invariants, and how the revision was resolved | Yes |
| `lfs` | Which large files are real content and which are unfetched pointers | Reported whatever it says |
| `report` | Whether the document a human reads obeys the rules the numbers already do | Yes |
| `audit` | Findings, their evidence, their remedies, admissibility and compatibility | Yes |
| `validation` | Smoke test, invariant tests, trivial assertions and every notebook of the product | Yes |
| `toDiscuss` | One directly runnable, `shlex.quote`-escaped `discuss` command per `audit.localRemediesNotWritten` finding id, asking whether its local remedy is written now or deliberately deferred (and why) | **Never** — a published action naming an already-computed undecided thing, not a verdict; publishing it lowers the friction to ask, and does not prove whoever answers is the operator (see "Neither half proves who answered," below) |
| `undeclaredOptional` | Every optional key a DECLARED `search`/`distribution` block left unanswered (`SEARCH_OPTIONAL`/`DISTRIBUTION_OPTIONAL` — `search.record`, `search.currentWhen`, `distribution.currentWhen`, `distribution.shardsRoot`), each entry naming its `section`, `field` and the exact `consequence` its absence carries — MINUS every field `undeclaredBlocking` reports, which is not optional in any sense this word carries and is named there with the steps it stops. Reported, never demanded — a target with no search, or no split run, is asked nothing here either | **Never** — an optional field left unanswered is a legitimate resting state, not a defect; this only makes the option visible and names what it costs |
| `undeclaredBlocking` | The other half of `undeclaredOptional`, and the half that key cannot honestly hold: every undeclared optional field a witness in the target's OWN declared sequence cannot be measured without, so its absence stops a declared step rather than narrowing a reading. Each entry names its `section`, `field`, the `evidence` key the field produces, `blockedBy` (each sequence item whose `measuredBy` head is that key, with its witness), `blockedSteps` (every `__steps__` entry whose `advances` ordinal sits above the earliest of them, and which `step` therefore refuses `STEP_SEQUENCE_NOT_REACHED` on every call), the `consequence` — which composes in the field's own — and an `exit`. The set is DERIVED from the sequence, never listed: a roster of load-bearing fields would go stale the first time a witness kind changed what it reads. Matching on the `measuredBy` head and never the whole string is what keeps a corroborator out — `search.currentWhen` and `distribution.currentWhen` narrow a reading and stay in `undeclaredOptional` — and what sorts the record kinds for free, since a named `@record:level <name>` is measured through its own `__records__` entry. `[]` when the target declares no ordered flow, when no unanswered field's key is named by any item, and when every such item sits at or above the furthest ordinal any step advances | **Never** — the refusal it reports ahead of is unchanged; it only says before the first step runs what `step` would otherwise say four ordinals in. Its `exit` is a **question**, never a command: the one act that clears it is an edit to the target's own benchmark declaration, and the forge authors no target declaration — so what is published is the question and the directly runnable `discuss` command that opens it |
| `undeclaredLadder` | The ordered rung ladder `__levels__` names, when it names none: the declaration, the file that would carry it, and the exact `consequence` its absence carries — `POSITION_RUNG_SKIPPED` can never fire, `position.attainedLevel` stays `null` forever, every item stays two-state because a `:level` witness is refused, and a header's `--target-level` is compared against nothing. `null` when a ladder is declared, and when the target has no benchmark package to declare one in | **Never** — a repository whose steps are all two-state needs no ladder and is not defective for having none; this only makes the option visible and names what it costs |
| `unreachableLadder` | A declared ladder the sequence beside it can never climb to the launch floor of: `levels`, `requiredLevel`, `highestAttainable`, `cappedBy`, and the consequence. Fires from four rungs up with a leveled `@rehearsal` item, which `smokeReady` bounds at the floor plus one | Never — reported so a `RUNG_NOT_ATTAINED` nothing can answer is legible before it is met |
| `undeclaredRecords` | The named records `__records__` names, when it names none: the declaration, the file that would carry it, and the exact `consequence` its absence carries — a leveled `@record:level <name>` witness can only ever derive `None` (unmeasured), and `position` refuses `POSITION_RECORD_UNKNOWN` outright before that state is ever written to a mark. `null` when at least one record is declared, and when the target has no benchmark package to declare one in | **Never** — a repository whose only leveled `@record` witness is the bare, operand-less one needs no named record and is not defective for having none; this only makes the option visible and names what it costs |
| `unfinishableFlow` | An ordered flow the target's own declared scale makes unwalkable: `requiredScale` (the scale that decides), `blockedBy` (each sequence item a run below that scale can never tick — a two-state `@record` witness, which `impl_position._derive_record` grades against `search.scaleSatisfied`), `blockedSteps` (every `__steps__` entry whose `advances` ordinal sits above the earliest of them, and which `step` therefore refuses `STEP_SEQUENCE_NOT_REACHED` on every call) and the consequence, which names the exit: a leveled `@record:level <name>` witness backed by one `__records__` entry per record the flow produces, each with its own `requiredScale`. `null` when no scale is declared, when no item is graded against one, and when no step waits behind such an item | Never — the refusal it reports ahead of is unchanged; this only says before the first step runs what `step` would otherwise say several steps in |
| `undeclaredProduces` | One entry per declared `__steps__` step that names no `produces`: the `step`, the exact `declaration` key that would carry it, the file that would carry it, and the `consequence` its absence carries — `step` snapshots the product folder before and after every run, so with no declared root it can tell neither a run that returned having written nothing from one that produced its whole output, nor a run that stayed in its own tree from one that wrote into a neighbour's. `[]` when every declared step names its roots, when the target declares no steps at all, and when it has no benchmark package to declare them in | **Never** — an absent declaration switches a reading off; it does not make the step defective, and a refusal here would grade an act whose subprocess has already run. The kit ships the key in its own `__steps__` example so a repository built from zero meets the question rather than defaulting past it |
| `undeclaredPlacement` | One entry per declared `__steps__` step that names no `placement`: the `step`, the exact `declaration` key that would carry it, and the `consequence` its absence carries — the walk cannot route that step once the flow leaves rehearsal scale. It knows the step exists, what it produces and where it sits in the order, and not whether it runs here or on a worker, so `probe`'s `flowActs` reports it `blocked` rather than choosing. A **declaration** and never a ledger read: routing gets decided in conversation, a conversation lands in `.implementation/` as free prose, and `.gitignore` excludes that directory — so a decision left there can be neither consumed nor travelled with, while the walk that acts on it runs from a clone. The ledger keeps the reason; this key carries the fact. `[]` when every declared step names one, when the target declares no steps at all, and when it has no benchmark package to declare them in | **Never** — a repository that never leaves rehearsal scale needs no placement on anything and is not defective for saying nothing. What it must not do is DEFAULT: routing an unrouted step by convention is how a run measured in days lands somewhere nobody chose. The from-zero demand is the kit's own `__steps__` example, which ships `placement` on both steps, and the `job` and `service` a remote one names |
| `undeclaredStepNotebooks` | One entry per declared `__steps__` step that names no notebook among its `produces` roots: the `step`, the exact `declaration` key that would carry it, the file that would carry it, and the `consequence` its absence carries — a pilot is the declared flow walked with the declared notebooks, `_pilot_notebooks` reads a step's notebooks off those roots and nothing else, so a step naming none is walked by calling the target's library while the notebook that would carry the same work elsewhere is never executed by the run meant to validate it. **One declaration and never the position sequence:** `_pilot_notebooks` also reaches a notebook through the item at a step's `advances` ordinal, and a step reached only that way is named here anyway — a sequence witness is a mark in `AGREED.md`, which the repository this exists for has not written yet, so consulting it would go quiet on exactly that repository. Every step that owns no notebook, INCLUDING one that declares no `produces` at all, and deliberately not subtracted from `undeclaredProduces`: `[]` here has to mean *every declared step owns a notebook*, and subtracting would let a repository whose steps all declare nothing read empty. `[]` when every declared step names one, when the target declares no steps at all, and when it has no benchmark package to declare them in | **Never** — a repository may legitimately compute in its own library and render elsewhere, and a refusal would corner an operator whose layout is exactly what they meant. It is a new key and not a widening of `pilotCompleteness.withoutNotebook` because the two answer different questions: that one is computed from a pilot's own evidence and says *this repository opened no notebook here*, this one is read off the declaration alone and says *nobody ever asked it to have one*, which is the question a repository built from zero has to meet before any run exists. The kit ships both kinds of step in its own `__steps__` example — one that computes and one that draws, each naming its own notebook |

Column one is read by the suite against `verify`'s own return, so a status added
to the command fails the tests until it has a row here. Columns two and three are
prose and are not asserted: that a row says a status never gates is a claim a
human makes, and `coupling`'s is carried by the tests that already exercise it.

One more key is not in the table because it is not always there:
`launchLadder` appears only when the position ladder still owes a launch
something — a job (a job folder, or a `placement: "remote"` step's `job`)
whose ladder names no `@rehearsal <job>` item (`rehearsalWitnessMissing`,
with the ordinal it belongs before), or ticked items nothing measured
(`unbackedOrdinals`) — so a target that never reaches a remote step reads
byte-identically. It never gates; `references/usage.md`'s *Reading `verify`*
says how to clear it, and `launch-plan` reports the same key per job.

`priorWork`, `agreements` and `prose` are reported whatever they
say: that prior work is untouched, and that nothing was left open, are facts the
reader is owed, and a check that only speaks up when something is wrong teaches
nobody what it was watching. Never report the work done while `agreements` is
`open` — name the items and say why they are still open. For each finding give
its kind, the equations it touches, its status with the measured rate, and the
remedy with the equations the remedy would change. State scope left out. Never
claim verification passed without the `verify` output and a green suite, and
never report a finding whose remedy validation did not run.

**Neither half proves who answered.** `close`'s `DISCUSSION_UNANSWERED` gate,
and the `discuss` commands `toDiscuss` above and `settle`'s
`SETTLE_COLLIDES_UNNAMED` refusal now publish, prove only that a decision
reached the record — never that the operator authored it. An agent can open
a question and answer it itself, and nothing downstream can tell. That
happened in this very session. Publishing a runnable command lowers the
friction to ask; it does not raise the bar on who is allowed to answer.

### What `probe` reports, and why none of the job facts is a gate

`probe` answers `nextStep` and reports sixteen facts around it. The ladder
that chooses `nextStep` reads most of them; the rest are read by a human
before deciding what to do with the answer, and a fact nobody was told about
is a fact nobody reads:

| Fact | What it reports | Gates? |
| --- | --- | --- |
| `objective` | Why this skill was invoked and where it has to arrive: the declared `purpose`, the ordered `stages` with what each establishes and how a reader knows it is behind them, the `arrival`, and the `humanStops` that are a person's decision rather than a defect to repair. Reported **above** every measurement beside it, and carried by every refusal this engine raises. Invariant and independent of anything on disk — every other fact here answers *where am I* by reading products; this answers *what is this for*, which no product implies. See the section **The objective flow** and `OBJECTIVE_FLOW` | **Never**, and it is never derived either: a stage computed from products would make the purpose depend on the products, which is the one dependency it exists without. It has to read the same on a repository with nothing in it as on one mid-campaign |
| `backend` | Whether the implementation can be trained at all, and what it computes with: `__backend__` in `src/<Package>/__init__.py` when stated (`source: "declared"`), import inference otherwise (`source: "imports"`) | Yes — `convert` is the answer when it cannot |
| `baselines` | The prior implementations there are to compare against | Yes — nothing to compare against outranks everything else on the ladder |
| `comparable` | Whether that list is non-empty, stated once so nobody re-derives it | Reported whatever it says |
| `coupling` | Which notebook cells reach into the target's internals instead of its declared surface | **Never** — a static fact, reported so somebody can decide about it |
| `decisions` | Two standing decisions, always both present: `comparison` (the offer to compare) and `validation` (the acid-test offer to run one arm), each `{state, at, asked, decision}` — `state` is `"answered"` once that offer's own question has been answered, `null` while it stands open; `at` and `asked` are read verbatim off that ledger event and are display-only, never a tiebreak. `decision` (D19) is `"yes"`/`"no"` once answered, read through the closed `discuss --decision` token — an answered bucket with no token reads `"no"` (D20's migration rule) — and `null` while unanswered. The engine still parses no free text: `decision` is the one closed token it reads, never the prose in `answered` | **Yes** — read to publish `validate`, `declined` and `build-first` (below); the ladder's own guard is each offer's exact question text plus this `decision` token |
| `harnessStatus` | Where the target's own declaration says its harness module is: `undeclared`, present at `path`, or `declaredMissing` naming `declaredModule` and `searchedPath`. `declaredFunction` echoes `entry.function` beside it, and `note` names what a blank one costs: nothing in this skill reads that field, but a job generated in the callable shape needs `generate-job --run-function`, and this declaration is where its value comes from | Reported whatever it says |
| `nextStep` | The one thing to do next | This is the answer, not a fact feeding it |
| `notebook` | Where the pilot notebook is, or `null` | Reported whatever it says |
| `position` | The execution sequence's derived state, read from `<Name>/AGREED.md`'s own position section. `probe` takes no `--shards`, so every `@shard` witness reports `unmeasured` here, never a false "did not arrive" | **Never** — a derived fact, reported so a human can decide about it |
| `pilotCompleteness` | Whether the flow the target declared has actually finished at pilot, step by step: `status` (`undeclared` when no `__steps__` entry carries an `advances` ordinal at all), one row per **declared** step — ordinal-carrying ones first and in that order, the rest after in name order — naming its `advances` (`null` where it declares none), whether it `ran` and returned, the `notebooks` it owes and whether all of them are executed against these sources (`notebooksCurrent`), how many the pilot opens for it (`notebookCount`, on every row and zero included), and `producesDeclared`; plus `incomplete` — the steps still short — `unmeasurable` beside it, the steps whose output nobody could look at because they declare no `produces` roots, and `withoutNotebook`, the steps the pilot walked without opening a notebook at all, each list with its own note | Yes — an unfinished flow is `pilot-first`, and a finished one whose steps have not each been decided is `pilot-decisions` |
| `walk` | Where this repository stands in its own declared flow, step by step: `status` (`undeclared`/`notStarted`/`walking`/`walked`), the declared `levels` and `topRung`, one row per declared step (`walk` — `notWalked`, `unfinished` (a `started` ledger event with no terminal partner, a run that was killed) or `walked` — plus `lastOutcome`, `lastAt`, the `rung` its position item grades at, `atTopRung`, and the output roots it `renders`), and one row per result-rendering artefact in the product tree, each inheriting the state of the step that renders it (`renderedBy`, `walk`, `rung`, `witnessed`). An artefact no declared step renders reads `outsideTheWalk` — a description of that artefact, not an accusation about it. Every input is already held: the ledger's step events, the position sequence and its rungs, and each step's own `produces` roots; **no target declaration is introduced** | **Never** — a walk report answers *where am I*, not *what is broken*. Nothing in it is a finding: a step nobody has walked is a state, a flow that has not started is where every repository begins, and reporting either as a defect would greet an operator with noise on their first clean run |
| `flowDestination` | Where this flow is GOING and every act still standing between the repository and there: the `rung` at the top of the ladder the target itself declared, the `remaining` acts to reach it in flow order, and a `note`. Reported **always**, whatever the position header aims at, because `flowActs` answers what is owed toward the rung AIMED at and a repository resting at the floor with every step reaching the floor owes nothing there — so a session reading only that concludes the work is done when the destination has not been reached. Which rung the top IS stays the target's word: a ladder whose top is a local rung has a local destination and this says so, because a forge that assumed the top meant a worker would be deciding somebody's flow for them. `rung: null` with the cost named when no ladder is declared | **Never**, and it is never acted on either — acting happens against `flowActs`, one rung at a time, because the ladder refuses a skipped rung and this would otherwise read as permission to jump. What it guarantees is narrower and is the whole point: the flow cannot look finished while it is not |
| `flowActs` | The half `walk` could not answer: what the next act is for every declared step still owed, in the flow's own order, one entry each — `run-local`, `generate-job`, `rehearse`, `launch`, or `blocked` with what is missing named. Routed by each step's own `placement` (`local`/`remote`) and, for a remote one, the `job` and `service` it declares. A step is dropped only once its own rung reaches the one the position header aims at (`position --target-level`), never once it has been walked: the ledger's step events carry no scale, so on a real repository all ten declared steps read `walked` at the floor rung and skipping on that answered *nothing is owed* for a full run that had not started. **`blocked` is a first-class answer, never a blank**: a step nobody routed is not a step with nothing to do, and routing by default is how a run measured in days lands somewhere nobody chose | **Never** — it reports what WOULD be done and issues none of it. Running any act is the caller's, and every guard each one carries stays exactly where it is; a fact that both decided and dispatched would be a launch path with no `gate` in front of it |
| `remoteExecution` | The ledger's fold, plus the job folders that exist on disk right now, plus its own `resolve` — the published exit for `drift` and `unreliable`, `null` otherwise. Distinct from the top-level `resolve`, which answers `nextStep` | Yes — a submission already out is `poll-first` |
| `report` | Whether the document a human reads agrees with the run | Yes — a document in drift is `report-first` |
| `resolve` | What to do about `nextStep`, published by the engine rather than composed by whoever reads it: `{kind: "command", command}` for a step this flow can name completely, `{kind: "question", question, command}` for a step whose next act is a decision, and `null` only for the two steps the roster declares terminal | **Never** — a published action, not a verdict; publishing it proves the decision reached the record, never that the operator took it |
| `results` | What the last pilot measured, and at what scale | Yes — below scale is `piloted`, at scale is `already-benchmarked` |
| `search` | Whether a declared search chose anything, and what a full run would cost | Yes — a record absent from disk, or its `scaleSatisfied` short of `true`, is `search-first` |
| `toDiscuss` | The question-shaped half of `resolve`, as a list: one directly runnable, `shlex.quote`-escaped `discuss` command for every `nextStep` whose next act is a decision, naming the target/name pair and — for `piloted` and `search-first` — the DECLARED (never the achieved) scale. Empty for the two terminal steps and for `env-first`, whose exit is a command nobody has to decide about | **Never** — a published action naming an already-computed undecided thing, not a verdict (see "Neither half proves who answered," above) |
| `unreachedModules` | Arms declaring mathematics they never call | Yes — that is `wiring-first` |
| `validation` | The acid-test draft, present at the one answer `PROBE_NEXT_STEPS` marks as carrying it: `validate`, the offer to run the method alone against its own declared prediction. `null` at every other answer, the identical shape `wiring` keeps. See [`nextStep: "validate"`](next-step-validate.md#nextstep-validate--run-the-acid-test-the-method-alone-against-its-own-claim) | Reported whatever it says |
| `wiring` | The proposed wiring, present at the two answers `PROBE_NEXT_STEPS` marks as carrying it: `benchmark`, the offer to run, and `wiring-first`, where an arm declares mathematics it never calls. It used to be guarded on `benchmark` alone, so the one answer that named missing wiring withheld the draft of how to wire it | Reported whatever it says |

Column one is read by the suite against `probe`'s own return, exactly as the
table above is read against `verify`'s: a fact added to the command fails the
tests until it has a row here. Columns two and three are prose and are not
asserted.

**`remoteExecution` folds two sources under one key**, and a reader has to know
which one they are looking at. The ledger's own fields say what went out to a
worker and what came back. These three say what exists on disk right now:

| Job fact | What it reports | Gates? |
| --- | --- | --- |
| `jobs` | Every generated job folder found under `tools/`, each with its product, its own `staleness` verdict, and the `notebook` its run block declares (`null` for the callable shape, and for a config that could not be read at all) | **Never** — reported beside the answer, read before a campaign |
| `services` | How many services those folders are spread across, as a count | **Never** — a count, so that no service is ever named here |
| `smokeReady` | Per job, whether a rehearsal has already passed on the commit that job is pinned to | **Never** — for the reason below |

**Why neither of the two is a gate, and what would change that.** `smokeReady`
and a job's `staleness` are exactly the two facts somebody wants before paying
for a long run, and neither one can become a rung. The function computing them
answers `{"jobs": [], "services": 0, "smokeReady": {}}` for a repository with no
remote-execution CLI on disk at all — byte-identical to what it answers for a
repository that has one and has generated no job yet. "Nothing is ready" and
"none of this applies" are the same three keys, and a rung needs to tell them
apart. Branching anyway would withhold the benchmark offer from every repository
that never sends work anywhere, which is most of them.

So both are reported, and the Decision Gates table is what sends a reader to
them. If the fact ever grew a per-job link to the campaign about to be offered —
tying an unrehearsed job to *this* run rather than to the repository in general —
the difference becomes expressible and this position should be revisited.

### Is the notebook this job would run one the pilot walked?

`remoteExecution.notebookPilot` answers exactly that, and until it existed
nothing did. Both halves were already on the page: a job's run block can name a
notebook, and the worker runs that exact file out of the sparse clone at the
pinned commit; `pilotCompleteness` already knows which notebooks the declared
flow opened. Nobody compared them, so a repository could show a complete pilot
beside a job pointing at a notebook that pilot never touched, and every key read
clean.

Three answers, one shape:

| `status` | What it means |
| --- | --- |
| `piloted` | The pilot walked this exact notebook. The file about to cost machine time has been executed and read here first |
| `unpiloted` | It did not — or the job's path is not one the pilot's vocabulary can express at all, which is the same answer for the same reason: nothing here has run that file |
| `not-applicable` | This job declares the callable shape and names no notebook, so there is nothing to compare. A first-class answer, never a blank |

Every row carries `job`, `notebook`, `pilotRelative` and `status` in all three
states. A payload whose shape changes with its answer makes each reader test for
a key before reading it, and the one that forgets reads `null` and calls it
"not applicable".

**It reports and it refuses nothing.** This sits in front of the expensive
door, and a refusal there an operator cannot clear corners them at the one point
where every alternative costs money. A repository may generate a job before it
pilots, or pilot through one notebook and send another deliberately. What must
never happen is that nobody is told — so the Decision Gates row above sends a
reader to `unpiloted` before a campaign is offered, and the answer is computed on
every run rather than only on the run where it turns out to matter.

**The two vocabularies are joined, never assumed equal.** A job's
`run.notebook` is repository-relative, because the remote-execution skill
resolves it against the clone; the pilot's notebooks are product-relative. The
job's path is restated in the pilot's vocabulary segment-wise, and `pilotRelative`
reports the result so a reader can see what was actually compared. `null` there
is not a match: a path the pilot's vocabulary cannot express is not a notebook
the pilot walked.

**Nothing in `remote-execution` is read differently or changed for this.** The
notebook comes out of the same open `run-config.json` this command already reads
each job's staleness from — `run.notebook` alone, never that skill's own
`declared_notebooks()`, whose union with `run.smoke` answers a different
question and would report a rehearsal's artefact as the thing a campaign sends.

### The rehearsal is the agent's to run

The `submit` row above says this flow offers a campaign to a human and never
sends one itself. That sentence is about the campaign, and it is right about
it: a full run costs hours and real quota, and what it costs is the reason a
person authorizes it rather than reads about it afterwards.

A rehearsal is not that. It is the smallest slice that still exercises the whole wire — minutes — and
it exists precisely to find cheaply what the long run would find expensively.
Nothing here ever forbade running one. Nothing told the agent to either, so on
reaching a job that had never rehearsed the only thing left to do was ask, and
asking made the cheap check cost the same conversation as the expensive one.

**So the rehearsal is run, not offered.** When the Decision Gates row for a job
with `smokeReady: false` sends you here, on the worker the campaign would use:

| Step | Command | What it establishes |
| --- | --- | --- |
| Check it locally first | `remote_cli preflight` | everything a first remote rehearsal used to fail on is fixed: diagrams validated, the driver's interpreter, code reachability, declared inputs, the smoke run locally under runner conditions leaving a complete `shard.json`, each account, the accelerator, the session fit; every `fail` row is fixed before the rehearsal is run or offered |
| Rehearse | `remote_cli submit --smoke` | the wire carries current on this worker, at this pinned commit |
| Bring it back | `remote_cli fetch` | the shard the rehearsal wrote is on disk to be read |
| Write the verdict down | `remote_cli smoke record` | the verdict is evidence-derived, never a human's assertion |
| Read it | `remote_cli readiness` | whether that worker is ready, and when it is not, why |

Report what comes back either way. A rehearsal that fails is the cheapest
result this flow can produce, and it is worth more than a campaign that failed
for the same reason six hours later.

**Per worker, and it does not carry over.** A rehearsal binds to the worker and
the commit it ran on. A pass on one account says nothing about another, so a
campaign spread across several needs one on each. `gate --unit` holds you to it:
it refuses `NOT_READY`, naming each worker the campaign's `propose` record
lists without a passing rehearsal of its own at the job's pin.

**None of this makes `smokeReady` a gate.** It still cannot be one, for the
reason given above — the fact answers identically for a repository with no
remote-execution CLI at all — and permitting the rehearsal is not the same as
branching on the fact. What routes a reader here is the Decision Gates row,
which is prose a reader follows, not a rung the ladder computes.

### The smoke proves the pipe, the pilot proves the science

**The smoke proves the pipe. The pilot proves the science.** A rehearsal's
readiness measurement — the service accepted the submission, the kernel ran,
the shard came down carrying the agreed fields — is a different fact from a
pilot's production: the whole flow ran, and what it produced satisfies what
was agreed. Passing one MUST NOT be read as passing the other. This is why
`@step:level <name>` refuses `POSITION_WITNESS_NOT_LEVELABLE` rather than
reporting a rung: `_derive_step` reads `run_step`'s `raised`/`returned`
outcome, which is identical whether the callable ran at pilot scale or full
scale — it measures completion, never production. A step earns no rung this
way, on purpose: a witness that cannot see what its own prose claims to
describe would be worse than one that refuses to claim it at all.
