---
name: proposal-implementation
description: "Trigger: turn the latest managed mathematical proposal into working Python, scaffold or reorganize a target repository, or verify an existing implementation's layout and revision fidelity. Isolated venv, keyless, fail-closed."
---

# Proposal Implementation

Turn the current managed revision (`research-concept-rNN.md`) into Python that
runs, in a target repository, and then prove it: smoke, invariants, synthetic
data. Text is not the deliverable — code with a traceable link back to the
mathematics is.

## What this skill has not written down

**The ledger is ignored whole, and that is the decision.** `.implementation/` is a
required `.gitignore` entry, so nothing under it reaches a clone. It holds two
different things: a `gate` event is a launch authorization, and since `discuss`
and `settle` landed the same file also carries the deliberation -- what was
asked, what was answered, and what was placed into the record because of it.

An earlier version of this section argued that the second half deserved to
travel and that a future version should split the ledger in two. **Settled by
the operator on 2026-09-14: it does not travel, and the ledger is not split.**
`.implementation/` is what the forge needs to do its own work; somebody reading
this repository wants the implementation, not the transcript of how it was
agreed. The reasoning behind the agreements already travels, in the paper.

This is recorded here rather than left silent because the previous wording
argued the opposite convincingly enough that a reader with no memory of that
decision would have implemented the split. Do not re-raise it as an open gap.

## Non-negotiable isolation

Every run works inside `implementations/<repo>/` and uses **that repository's own
`.venv`**. Never the forge's virtualenv, never system Python for target code.
`implementations/` is gitignored; the CLI refuses any target outside it, and refuses to
create a venv from a forge interpreter.

### Executing a notebook needs `PATH`, not just the right `python`

```bash
cd implementations/<repo>
PATH="$PWD/.venv/bin:$PATH" .venv/bin/python -m jupyter nbconvert \
  --to notebook --execute --inplace <Name>/Notebooks/<notebook>.ipynb
```

The `PATH` prefix is the whole point of that line, and dropping it is the
obvious mistake. A notebook does not name an interpreter; it names a
**kernelspec**, and a kernelspec is resolved when the kernel starts. The
ordinary `python3` kernelspec's `argv` begins with a bare `"python"` — no
absolute path — so the kernel launches whatever `python` is first on `PATH` at
that moment. Which interpreter launched `jupyter` has nothing to do with it.
So `.venv/bin/python -m jupyter nbconvert --execute` reads as isolated and is
not: the cells run under whatever the shell would have run, commonly a system
Python several minor versions back.

It fails as badly as it can: measured on a real target, a suite passing 297/297
standalone produced fifteen failures inside the notebook, and **not one line of
the failure text named an interpreter**. The reader is handed fifteen defects
that do not exist.

`verify` reports the fact rather than leaving it to prose: `validation.notebooks`
carries `interpreterVersion` (the target venv's own, read from `pyvenv.cfg`) and
per notebook `executedBy` with `interpreterMatch`, plus `foreignInterpreter`
naming every executed notebook that ran under something else. `interpreterMatch:
null` means unmeasured — no venv to compare against, or a notebook whose
metadata records no version — never a pass. It reports and never gates: a
foreign interpreter is not a wrong number, it is a reason to distrust the
numbers, and folding the two into one status destroys the distinction.

## The objective flow

**Why this skill was invoked, and where it has to arrive.** Declared here and in
`OBJECTIVE_FLOW`, held equal by a test, and deliberately independent of anything
on disk. Every other reading answers *where am I* by measuring products; this
answers *what is this for*, which no product implies.

It exists for the moment something breaks. A session that hits an error, an
interruption or a gap consults it, locates itself, resolves what blocks, and
rejoins — rather than improvising forward, which is what an agent does when a
blocker detaches it from the purpose. Every refusal this engine raises carries
it, at the single place they all reach a reader, so it is never further away
than the thing that stopped you.

**It is not the agreements and does not replace them.** What the mathematics
says lives in the managed revision; what was settled about a repository lives in
its own declared holder, `AGREED.md` (`PROFILE["holder"]["filename"]` in this
skill's own `impl_profile.py` -- a name this skill declares for itself, not an
engine default). A sibling skill sharing the engine declares its own holder
(`Experimental_AGREED.md`); each skill sets the other's declared holder aside
instead of reading it as an undeclared checklist, so both coexist under one
`<Name>/`. This says only what the skill is for.

**Purpose:** carry the agreed formulation as far as complete runs that can be
reported — not a green verification, not a passing rehearsal.

| Stage | Establishes | Behind you when |
| --- | --- | --- |
| `standing` | A repository to write the mathematics into: isolated under `implementations/` with an interpreter of its own, laid out the way this skill expects, the kit's destinations materialized, and the map from mathematical object to module approved | `structure` reports no scaffold gaps and `__implementation__` carries the revision and premises the map was approved with — which is what `materialize --stage objects` refuses without |
| `fidelity` | The code says what the bound revision says, and every claim carries an invariant with a test | `fidelity` is clean and the target's own suite is green under its own interpreter |
| `audit` | What the formulation gets wrong, established over the declared sweep, each remedy ruled admissible before it is measured and validated after | `audit` is no longer `incomplete` |
| `declaration` | What the experiment compares, over which statistical unit, by which metric, and what it produces | the benchmark declaration is answered rather than sitting at its scaffolded empty value |
| `rehearsal` | The declared flow runs end to end with its own notebooks, and the document a person reads agrees with the run | the pilot is complete and `report` is `ok` |
| `full-scale` | Every step routed to where it was decided to run, and executed there at the scale the protocol declares | this is the arrival; it is behind nobody |

**Arrival:** complete runs at the declared scale, local or remote as each step declares, with the record they leave.

**Four stops are a person's, not defects to repair.** Two of them stand in the
first stage and a session that starts from nothing meets them before anything
else: **authorizing that code be written at all**, which nothing below that gate
may start without, and **approving the map** from mathematical object to module
with the revision and premises recorded beside it. The other two stand at the
end: **publishing the commit** a worker would clone, and **authorizing a
launch**. An agent that reads any of them as a blocker will stall on it or take
it, and the last is how quota gets spent by somebody who was not asked.

That the first two exist is what makes this north cover a repository with
nothing in it. Its stages used to begin at `fidelity` — "the code says what the
revision says" — which presumes code, so a session invoked on a bare repository
read a north whose first stage assumed something that did not exist yet. A north
has to read the same on an empty repository as on one mid-campaign.

The conditions above are written to be READ, not computed. A stage derived from
products would make the purpose depend on the products, which is the one
dependency this exists without: it has to read the same on a repository with
nothing in it as on one mid-campaign.


## What this skill delegates, and to whom

Three stretches of this flow are mechanical from end to end — they carry out
decisions already taken and take none of their own — and each runs in an agent
of its own rather than in the conversation. What moves is EXECUTION, never
doctrine: every rule stays here, and each agent's first instruction is to load
this file.

A stretch begins after one of the operator's gates and ends before the next.
That boundary is the whole design: an agent that started mid-decision would
take it, which is the failure this shape exists to prevent.

| Stretch | Delegated to | Begins after | Ends before | Measure this before delegating |
| --- | --- | --- | --- | --- |
| Build | this skill delegates to the `implementation-build` agent | the object-to-module map is approved | the operator decides what to do with the findings | `verify` — `__implementation__` carries `revision` and `premises`, which is what `materialize --stage objects` refuses without |
| Walk | this skill delegates to the `implementation-walk` agent | each step's placement is decided | the launch the operator must authorize | `verify` — `undeclaredPlacement` is empty, so every step says where it runs |
| Replicate | this skill delegates to the `paper-replicator` agent | code was authorized, the repository is standing, and the referenced comparison or baseline paper is ingested under `guidance/` | the operator decides whether the adopted or replicated method is faithful enough to serve | `guidance/` holds the paper's Markdown with its equations as LaTeX; the agent searches for published code itself and records the search |

**The last column is what stops a wasted delegation.** Each agent also refuses
from inside when it finds itself before its own start — that is the backstop,
not the rule. Discovering it there costs a whole round trip to learn something
measurable before leaving, and the orchestrator that delegated has to be able to
tell "it could not start" from "it started and failed".

**On a harness with no Task-tool delegation** (no sub-agent mechanism is
documented today for pi, OpenCode, or Antigravity — see the workspace's own
`.pi/APPEND_SYSTEM.md`, `OPENCODE.md` and `.agents/AGENTS.md`):
run whichever stretch, Build, Walk or Replicate, in-process, as one step, in the same
order, holding to the same measure-before-delegating gate before starting.
The tool boundary each agent would have enforced differs by row —
`implementation-build`'s grant (`Read, Write, Edit, Bash, Glob, Grep`),
`paper-replicator`'s (the same plus `WebSearch, WebFetch` for its code search) versus `implementation-walk`'s (`Read, Bash, Glob, Grep`, with no
`Write`/`Edit`) — and either becomes the orchestrator's own discipline to
hold for whichever stretch is running, not a structural guarantee: treat
any action that would have needed a scoped-out tool as a stop, not a
workaround.

### Bringing in a comparison method: published code first, replication second

Every method the proposal compares against or builds on goes through the
Replicate row above, and the agent's first act is a recorded search for the
paper's published code. When code exists and its license allows reuse, the
agent adopts it pinned to a commit and audits it: each equation and stated
hyperparameter is matched to the line that implements it (`match`,
`deviation`, `unspecified`), the repository's own tests run, and the same
invariant tests and toy-set smoke run as a replication follow. Only when no
usable code exists does it reimplement the method from the paper, because every
choice the paper leaves unstated becomes a choice somebody made here.

For a replication, ingest first. The agent reads the paper as `paper-ingestion` leaves it under
`guidance/` (equations as LaTeX), plus the two or three cited papers the method
depends on when they are ingested too, and refuses on a bare PDF. It then plans
(modules, data shapes, configuration), analyses each equation into a function
with its shapes and assumptions, writes the code into the target's existing
layout, and verifies it with invariant tests (shapes, gradients, known cases)
and a short smoke run on the proof of concept's toy set before any GPU run.

Its product is code plus `REPLICATION.md`: the code search and the route
taken, then a correspondence table where every hyperparameter and architecture
choice cites the paper's section or equation or is marked `unspecified` with the
default chosen and why, and, for adopted code, what the code does and its
verdict. Read the `unspecified`
rows before trusting the replication: they are where it can differ from the
paper without anything failing. The agent reports no number it did not produce
and launches nothing remote.

It runs as a subagent of the active session (Claude Code, OpenCode or Pi) on
that session's own model: no API key, no external LLM service.

Section reference: `references/remote-execution-driven.md`. Read it only to learn why the remote acts are driven from the walk stretch and not delegated to an agent of their own.

## When a delegated agent cannot be spawned

Each stretch this skill delegates is defined in full by its own agent file:
`.claude/agents/implementation-build.md`,
`.claude/agents/implementation-walk.md`,
`.claude/agents/paper-replicator.md`. When an agent cannot be spawned — the
harness has no sub-agent mechanism, the agent is not registered in this
session, or the spawn itself fails — perform the stretch inline: read that
agent's definition file and follow it as written, from the beginning it states
to the end it states, holding any gate this skill sets before the stretch, and
returning the report shape it specifies. Its `tools:` line still bounds the
stretch: an act that would need a tool outside that list is a stop, not a
workaround. Say in the reply that the stretch ran inline and why the agent
could not be spawned.

## Where each section lives, and who reads it

This file is the core: what every call needs. Every other range of the skill
moved verbatim into one file under `references/`, named by a
`Section reference:` line where it stood, and the worked invocations are split
across the `usage*.md` files listed under [References](#references), in order.
Each delegated agent reads the core and only these slices:

| Agent | Reads these slices |
| --- | --- |
| `implementation-build` | `references/hard-rules.md`, `references/layout.md`, `references/flow-a.md`, `references/conversion-benchmark.md`, `references/output-contract.md`, `references/command-roster.md`, `references/command-surface.md`, `references/refusals.md`, `references/usage.md`, `references/usage-verify.md` |
| `implementation-walk` | `references/hard-rules.md`, `references/flow-b.md`, `references/remote-seam.md`, `references/comparison.md`, `references/output-contract.md`, `references/command-roster.md`, `references/command-surface.md`, `references/refusals.md`, `references/usage-position.md`, `references/usage-probe.md`, `references/usage-launch.md` |
| `paper-replicator` | `references/hard-rules.md`, `references/layout.md`, `references/refusals.md` |

A stretch run inline reads the same slices its agent would.

## Activation Contract

Activate when the user asks to implement, code, scaffold, reorganize or verify
the implementation of the managed proposal. Do not activate for edits to the
proposal itself — that is `proposal-deliberation`.

Section reference: `references/hard-rules.md`. Read it before writing, moving, verifying or running anything in a target: every hard rule of this skill.

Section reference: `references/layout.md`. Read it before creating, moving or checking any file of a target: the layout every target follows.

## Decision Gates

| Situation | Action |
| --- | --- |
| No repository yet | Ask: create new, or clone an existing URL |
| Repository empty | Scaffold the layout directly; no migration commit |
| Layout already compliant, code present | Verification mode only |
| Layout drift | `plan` → present the map → user approves → `apply` |
| Product folder right shape, wrong name | `plan` proposes one rename; subtrees stay intact |
| Plan reports `referenceUpdates` | Show them; `apply` rewrites them in the same commit |
| `verify` reports `staleReferences` | A path points nowhere: report before writing any code |
| Plan reports `unclassified` or `conflicts` | Ask where those files belong; never guess |
| `verify` reports structure drift | Report it as its own finding, ask before fixing |
| `verify` reports stale modules | Report revision drift separately; ask before rewriting |
| `verify` reports `unreachedModules` | An arm declares mathematics it never calls: report before any run |
| `verify` reports a non-empty `structure.scaffoldGaps`/`objectGaps`/`harnessGaps` | Kit destinations this skill ships are absent from the repository. `structure.resolve` publishes one entry per gap key that names anything, each naming the exact `materialize --stage` that writes them and the exact files it would write, with a `discuss` command that runs unedited. It is a question and not the command on purpose: `--plan` is an approval a human gives, and a published command that generated its own approval would answer the gate instead of passing it; `--seed` is the number the scaffolded experiment draws from, which no skill may choose for a repository |
| `verify` reports `fidelity: "undeclared"` | The Benchmark package exists and every block of `__benchmark__` is still at its scaffolded empty value: fill the declaration before quoting any fidelity result, because nothing measured against it has been checked yet |
| `probe` reports `nextStep: "declare-first"` | The benchmark package exists (a comparison was already accepted) but every block of `__benchmark__` is still at its scaffolded empty value: report before offering a run built on a declaration that has not happened. A target with no benchmark package at all does not reach this row — see `nextStep: "benchmark"`/`"validate"`/`"declined"` below |
| `probe` reports `nextStep: "poll-first"` | A submission is already out to a remote worker with no result back yet: report before offering another run |
| `probe` reports `nextStep: "search-first"` | A declared search's record is absent from disk: the run has no chosen configuration yet, report before offering it |
| `probe` reports `nextStep: "pilot-first"` | The flow the target declared has steps that have not finished at pilot — `pilotCompleteness.incomplete` names them, ordinal-carrying and ordinal-less alike: report those, and never the declared scale, because nothing has been produced yet for anybody to read |
| `probe` reports `nextStep: "pilot-decisions"` | The flow finished at pilot and each of its steps now owes its own decision about how the full run carries it: publish the per-step questions, read `remoteExecution.necessity` beside them, and decide one step at a time. Show `report.liveFindings` first when it names anything — those decisions are taken over artefacts that carry live findings, and the acknowledgement holds this rung until it is answered |
| `probe` reports a job with `smokeReady: false` | A job folder exists that no rehearsal has ever passed on its pinned commit: read it before offering a campaign, because a rehearsal finds cheaply what the long run would find expensively |
| `probe` reports a job whose `staleness` is `drift` | The repository moved past the commit that job is pinned to: regenerate the job, or say plainly that the run measures the older code, before offering a campaign |
| `probe` reports a job in `remoteExecution.notebookPilot.unpiloted` | That job would run a notebook this pilot never opened, so the artefact about to cost machine time has not been executed and read here first: name the notebook and say so before offering a campaign. Nothing refuses it — a repository may generate a job before it pilots, or send a different notebook on purpose — but a campaign offered without saying it is a campaign offered on an untested file |
| `probe`/`verify` report `remoteExecution: "drift"` | The ledger and the service no longer agree, or a stale result arrived: run `remote_cli reconcile` before reading anything else out of that ledger. Waiting fixes nothing. The state publishes its own exit now — `remoteExecution.resolve` carries the question and a `discuss` command that runs unedited. It is a question and not the command because `reconcile` requires `--worker` and `--backend`, and this section may print neither: a worker id is a service account's username (which is why `workers` is a count) and a backend name is a service name |
| `probe`/`verify` report `remoteExecution: "unreliable"` | A line of the ledger could not be read, so nothing about what is out there is trustworthy: run `remote_cli reconcile` and report what it finds before offering a run. `remoteExecution.resolve` publishes that question with a runnable `discuss` command, for the same reason and with the same limit as the row above |
| `verify`/`probe` report `position: "stale"` | The section's header is bound to a revision whose bytes no longer match: run `position` again to rebind it before trusting any tick on it |
| `verify`/`probe` report `position.disagreements` | A recorded mark contradicts its own measured evidence: report before gating or closing anything on it, and run `position` to correct it |
| `verify`/`probe`/`position` report `position.unbacked` | A mark is ticked and nothing measured it: an assertion, not a reading, and `gate`/`close` refuse on it. **A refresh does not clear it** — `position` deliberately never rewrites a mark it could not measure, which is what makes a derived mark worth reading. The exit is a reinstall of the same sequence (`--sequence - --replace`), which installs every item blank and re-derives it in the same call, so measured marks come straight back and only the assertions go. Run `position` and paste the `resolve.command` it prints: the array that command consumes is already inside it, so it runs unedited. `verify` and `probe` report the finding and publish no command for it — a `position` write is stamped with the caller's own `--session`, and neither of those commands carries one to stamp |
| `gate` refuses `POSITION_DISAGREES` | A ticked sequence item disagrees with its own witness's measurement — the same fact the `position.disagreements` row above reports, refused here specifically because the tick is a launch's own premise. Remedy is identical: run `position` to correct it, then gate again. Never a blank, unreconciled item — that direction is honest, not a false claim, and does not refuse |
| `position` refuses `POSITION_HOLDER_MOVED` | The holder document changed between the read that located its section and this write: re-run the command that measures the section fresh, never retry blind against offsets that were computed against bytes no longer on disk |
| `gate` refuses `NOT_READY` | No passing rehearsal is on file for this job at its current pin — or, for a campaign (`--unit`), for one of the workers its `propose` record names, each of which the refusal names: rehearse it first, on every worker named — readiness cannot be asserted, only measured |
| `gate` or `launch-plan` refuses `JOB_SERVICE_AMBIGUOUS` | Folders of this job name sit under more than one service, so the job alone does not say which one: pass `--service <service>`, the `service` the step declares — never pick one by default |
| `offer` refuses `OFFER_UNANSWERED` | No `--answer` was supplied on this call — required every call, never read back from a prior one: pass `--answer yes` or `--answer no` before an action set can be published |
| `gate` refuses `GATE_AUTHORIZATION_REQUIRED`/`_UNKNOWN`/`_MISMATCH`/`_STALE`/`_CONSUMED` | `--authorization <token>` is missing, names nothing on the ledger, was minted for a different job or unit list, was minted against a pin/entrypoint/rung/revision/position status that has since moved, or already authorized one successful `gate` call: publish (or re-publish) with `offer` first, then gate with the token its `launch` action names. A stale token means a bound fact moved, never that time passed |
| `priorWork` reports `modified` | Say what changed and that correcting prior work belongs to a session of its own |
| `priorWork` reports `reaching` | The change moves what an arm computes: the record is stale, report before any run |
| `search` reports `incomplete` | A value is chosen by outcome and the search does not say enough about itself to be an experiment: report before quoting anything it chose |
| `distribution` reports `incomplete` | A run is split and does not say enough about the split to still be one run: report before merging anything |
| Target outside `implementations/`, or dirty tree | Refuse and report the guard |

## Estimating the processing time before the pilot and before the full run

Report the processing-time estimate to the operator before asking for a
pilot, and again before asking for a launch of the full run. It comes from
`remote-parallelism`'s `estimate` verb
(`skills/remote-parallelism/SKILL.md`, **Estimate before you scale**), read
over the timing probe's record.

- **The timing record.** A short timing probe — one epoch of one fold per
  arm, on the target's own interpreter, with the device recorded — writes
  `Results/timing.json` in the product folder `<Name>/`. `Results/` is
  declared among the step's `produces` roots, so the record is committed with
  the step's product like any other output. `scales` is copied from the
  approved protocol (the experiments revision, once one exists) and the
  declared pilot; nothing guesses it.
- **The estimate.** `estimate --timing <Name>/Results/timing.json --record
  <Name>` gives each stage (`poc`, `full`) a range per host, from the one
  formula that verb defines. A remote host reads `unmeasured` until a
  measured rehearsal on that host adds its own timing; local timings never
  stand in for it.
- **Where it runs, and how long a proof of concept may take.** The same
  output carries `placement` per stage, read on each range's upper bound. A
  stage whose local estimate exceeds 20 minutes runs on a cloud host — the
  fastest one measured, or one timed first — never locally. A proof of
  concept is sized to run in at most 5 hours on the host it is placed on;
  when `placement.pocBudget` reads `exceeds`, the design is reduced (subjects,
  epochs, folds, seeds or arms) and estimated again before the pilot is asked
  for.
- **Placement by measurement, never by default.** Before the proof of
  concept or the full run is placed, run `remote-parallelism`'s timing probe
  (`skills/remote-parallelism/scripts/timing_probe.py`, under the target's own
  interpreter against its epoch function) over the candidates: the local CPU
  with one process and with several processes, any local accelerator, each
  account's machine once its own rehearsal adds the row (a CPU-only session
  included), and the batch, loader and thread settings. Then run `plan
  --timing <Name>/Results/timing.json --record <Name>` with the team's
  accounts. `plan` compares CPU against GPU and local against cloud, counts
  local processes and the parallelism of several accounts, and recommends an
  accelerator only when it was measured faster or cheaper: a GPU is never by
  default. A candidate that reads `unmeasured` is measured before it is
  chosen, never assumed. A remote CPU-only session is generated with
  `generate-job --accelerator-kind cpu`. When loading dominates an epoch, the
  plan's representation advice (a cached preprocessed form of the data) goes
  to the operator. The plan, like the estimate, is never authorization.
- **What it is.** A measurement-derived range (±20%, single-probe
  extrapolation), never a promise, and never authorization: the pilot and the
  launch stay the operator's to approve after reading it.

## Every remote unit fits one session, or resumes

A service stops a session after its continuous run limit, and whatever was not
written out by then is lost with the hours it cost. The chain rule, for every
remote run:

1. **Estimate against the session margin.** Compare the stage's upper-bound
   estimate (`estimate` and `plan` over `Results/timing.json`) with 80% of the
   account's session limit, per unit and for the whole session. A unit that
   fits is one session. One that does not is split along the declared axis —
   fold, seed, subject block, never by arm — or declared resumable and planned
   as a chain of sessions on the same account, each paying the setup again
   (`"resumable": true` with `"checkpointMinutes"` in a `schedule` plan,
   `plan --resumable --checkpoint-minutes`); `schedule` and `assess` refuse
   `unit-over-session-margin` otherwise.
2. **Checkpoint every epoch or trial** into a path the job declares with
   `generate-job --carry-path` (relative to the product folder; under the
   runner it lives at `clone/<product>/<path>` below `FORGE_CLONE_ROOT`).
3. **Stop at the deadline.** Before each unit, epoch or trial the target reads
   `FORGE_SESSION_DEADLINE` (epoch seconds). When the next one may not finish,
   it writes its checkpoint, writes `partial.json` into its working directory
   as `{"remaining": [<unit ids>]}` and exits 0. The ids are strings equal to
   the units it was sent, read from `FORGE_RUN_UNITS`; an id that is not one of
   them is never sent again. It writes the marker whatever `FORGE_RUN_MODE`
   says: that variable is set only for a smoke.
4. **Send a chain as a campaign**, `submit --unit <id>` per unit: a plain
   `submit` records no share, so `remaining` would never list the units of a
   session cut at its limit (`submit` reports `carry: no-share`).
5. **Rehearse the deadline before the first remote rehearsal.** `preflight
   --unit <id> ...` adds the `deadline-rehearsal` row: the job, run locally
   under a deadline that has already arrived, must stop with a valid
   `partial.json` and its carry paths, and a second local session handed only
   the remaining ids must finish them. `session-fit` fails when that rehearsal
   fails and warns when it was skipped; declared carry paths alone never pass.
6. **Continue.** After a cut session, run `fetch` (it keeps the partial
   result), then `remaining`, and send again only the units it lists.
   papersmith attaches it automatically for the declared carry paths: `submit`
   places the continuation on the account that produced the checkpoint,
   mounts the earlier output where the service can (`carry: attached`) or
   uploads it from the fetched result where the service takes files into a
   session (`carry: uploaded`), and the runner restores those paths before the
   entrypoint and exports `FORGE_CARRY_IN`, so the target code is unchanged.
   `carry: unsupported` means the service can do neither: upload the
   checkpoint into the new session yourself. `--no-carry` starts fresh.
7. **Count quota weeks.** An account whose assigned hours exceed its weekly
   quota waits for the reset: `schedule` and `plan` put the wait in the
   makespan and report `quotaWeeks`, and a chain waits on its own account
   rather than moving.

The details live in `skills/remote-execution/SKILL.md`, **The
session-chain rule**, in
`skills/remote-execution/references/sessions.md`, **Sessions,
checkpoints and resume**, and `skills/remote-parallelism/SKILL.md`.

A job that reads a public dataset declares it with `generate-job
--input-dataset <owner>/<slug>` (repeatable). A pushed kernel is a
non-interactive session and cannot attach a dataset at run time, so on a
kernel service `submit` names the declared datasets in the push and reports
`inputs: attached`; a service that attaches none reports `inputs:
unsupported`. Either way the runner exports `FORGE_INPUT_DATASETS` before the
entrypoint, a JSON object mapping each ref to its mounted directory or to
null: the target reads the mounted directory when there is one and downloads
the dataset only when the value is null. The details live in
`skills/remote-execution/references/job-inputs.md`, **Job inputs**.

## Where to start: the repository is the memory

**Every invocation begins the same way — look at `src/` before asking anything.**
Nothing about a previous session is stored anywhere; the repository itself is the
record. An implementation sitting in `src/` is the evidence that this skill already
ran here, which means the layout question was already put to the user and answered.
Whether they accepted or declined it is not worth recovering: either way it is
settled, and asking again treats a decision as if it had never been made.

That state is *read*, never *remembered*. Nothing is carried forward except facts
about the repository as it is now, so nothing can drift out of date and nothing a
past session concluded can bias this one.

Route on **existence, not on fidelity**. Whether the implementation still matches the
latest revision is a measurement, and `verify` is what makes it — asking it here
would send a repository whose code is bound to `r14` while `latest` is `r16` through a
full first pass, re-implementing from scratch something that only needs bringing up to
date. Drift is Flow B's fourth step, not a reason to start over.

- **`src/` holds no implementation at all** → first pass. Run
  [Flow A](#flow-a--first-pass).
- **`src/` holds one, whatever revision it is bound to** → run
  [Flow B](#flow-b--every-later-pass), which measures the drift and handles it.

Section reference: `references/flow-a.md`. Read it on a first pass over a target, before cloning, landing, scaffolding or materializing anything.

Section reference: `references/gate-asking.md`. Read it before asking the operator for any gate: what a gate question carries and how it is put.

### What happens to an agreement after it is made

A gate produces agreements, and agreements are the thing this flow loses. They are
reached in conversation, they live in nobody's file, and by the time the code is
being written the only record of them is a memory that re-decides freely.

**Write them down as the checklist.** Not the steps of the build — those are the
agent's own plan, and it can finish every one of them while an agreed thing quietly
never happens. The items are what was settled: this figure, that instrument, this
proportion, that ordering. Then an agreement that never reached the code shows up as
an unticked item instead of as nothing at all.

**The checklist is a file, and `verify` reads it.** `<Name>/AGREED.md`, one
markdown item per agreement, unticked when made and ticked when the code carries it:

```markdown
- [x] the free scalar stays at its neutral and identical across arms
- [ ] the figure shows the picture inline, not the path it wrote
```

It lives inside the product folder so it travels with the work, and it is read
rather than remembered — the same rule as everything else here. `verify` reports
`agreements` beside the other statuses: `open` with the items still outstanding,
`settled`, or `absent` when the file does not exist. Absence is a state and not a
failure, because a flow that never reached a gate has nothing to record; it is
reported either way, since a check that speaks only on failure teaches nobody what
it was watching. A bullet written without a checkbox comes back as `unparsed`,
because an agreement in the wrong format is one nobody counts — the same failure
the file exists to prevent, one level down. A sibling skill's own declared
holder (`Experimental_AGREED.md`) is that skill's checklist, never this one's:
`agreements` and the position section never read it, and `agreements` lists it
under `siblingHolders` (present only when such a file exists).

**Once the proof of concept's approval in `<Name>/AGREED.md` is settled, run
`/experiment-diagrams poc`** so the operator verifies the PoC diagram beside the
product in the dashboard's Experimentos panel and validates it there, or
approves it explicitly in the conversation (then run `experiment-diagrams
validate` with the operator's words); nothing of the product is launched
remotely (`DIAGRAM_NOT_VALIDATED`) until then.

Append to it at every gate, before writing any code the gate authorized. And never
report the work done while an item is open: say which, and why it is still open.

**The append is a command, not a hand edit.** `discuss` records the question and,
once answered, the conversation itself as a fact with a ledger line; `settle` then
places exactly one `- [ ] <text>` line under a named heading — the write, performed
by the skill rather than narrated by the agent, is what "the skill binds you so
that it is placed in the contract" means in practice. `settle` refuses unless an
answered `discuss` event already names the identical thing, and refuses again on
an unnamed collision with what is already there. It never authors the sentence and
never ticks the box: both are still the agent's, or the human's, to decide — see
[Flow B step 8](#flow-b--every-later-pass) for the exact invocation.

**And when implementation collides with one, that is a gate, not a detail.** The
collision is real and worth reporting — a package missing, a rendering that is far
easier as text than as a picture, an interface that will not take the shape agreed.
What is not allowed is resolving it alone and mentioning it on the way past. Name the
agreement, name what blocks it, name the replacement and what it gives up, and wait
for a yes.

The substitution is usually the more defensible engineering choice, and that is
exactly why it slips through: it looks like tidiness rather than a decision. It was
still the user's to make.

Section reference: `references/decisions-design.md`. Read it before offering the operator a decision or opening a design conversation.

Section reference: `references/flow-b.md`. Read it on every later pass over a target that already stands.

Section reference: `references/conversion-benchmark.md`. Read it before converting a notebook, declaring the implementation (`revision`, `premises`) or declaring the benchmark.

Stage reference: `nextStep: "convert"` is in `references/next-step-convert.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "declare-first"` is in `references/next-step-declare-first.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "env-first"` is in `references/next-step-env-first.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "wiring-first"` is in `references/next-step-wiring-first.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "poll-first"` is in `references/next-step-poll-first.md`. Read it when `probe` reports this `nextStep`.

Section reference: `references/remote-seam.md`. Read it when `probe` or `verify` reports a remote-execution state, to find the `remote-execution` subcommand that answers it.

Stage reference: `nextStep: "pilot-first"` is in `references/next-step-pilot-first.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "pilot-decisions"` is in `references/next-step-pilot-decisions.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "search-first"` is in `references/next-step-search-first.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "report-first"` is in `references/next-step-report-first.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "benchmark"` is in `references/next-step-benchmark.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "validate"` is in `references/next-step-validate.md`. Read it when `probe` reports this `nextStep`.

Stage reference: `nextStep: "build-first"` is in `references/next-step-build-first.md`. Read it when `probe` reports this `nextStep`.

Section reference: `references/report.md`. Read it before writing, checking or reading the report, the record a later session reads, or what has to survive the session.

Section reference: `references/comparison.md`. Read it before designing the comparison ladder, its null checks, the pilot, the partition or the results table.

## After the pilot: the results discussion

The proof of concept (sub-phase 5.8 of the dashboard) closes like the full run does: once its results are on disk, the product holds one `Results/discussion.json` with the hypothesis verdicts, the novelty justification, the qualitative or interpretability analysis and a summarized discussion. The dashboard shows it per stage and gates 5.8 on a **complete** discussion, so a pilot with results and no checked discussion has not closed. A pilot is a small, descriptive run, and the discussion says so; it still has to state whether each hypothesis and the novelty *look* supported so far, which is the reason to run a pilot at all.

```bash
python skills/_core/results/discussion_cli.py scaffold --product implementations/<repo>/<Name>
python skills/_core/results/discussion_cli.py check    --product implementations/<repo>/<Name>
python skills/_core/results/discussion_cli.py status   --product implementations/<repo>/<Name>
```

- **`scaffold`** takes the stage from the holder (`AGREED.md` alone is `poc`), binds the latest experiments revision, copies each experiment's declared hypothesis and success criterion verbatim, leaves every verdict `pending` and lists the figures, tables and significance comparisons that exist under `available_evidence`. It refuses `DISCUSSION_EXISTS` rather than overwrite.
- **Fill it from the results on disk, never inventing a number.** Each `observed` is read from `Results/` (the verdict table above, `summary.json`, a significance row), and each verdict follows from the declared criterion and its test. Verdicts: `supported`, `partially_supported`, `not_supported`, `inconclusive`; a pilot whose test cannot decide at its scale is `inconclusive`, and says why. The criterion, the test and the metric are not moved to fit the pilot: that is a change to the protocol and goes back through `experimental-deliberation`.
- **Descriptive evidence is allowed at this stage.** A verdict may cite figures, tables or the verdict table's own rows instead of a `significance:<comparison>` row; at the proof of concept the missing significance citation is a **warning**, not an error. At the full stage it is an error (`experimental-implementation`, *After the runs*).
- **Qualitative figures** go under `Results/qualitative/` (`png`, `svg`, `jpg`, `pdf`) with their method and reading, or `qualitative_not_applicable` states why none applies. Significance rows may carry `hypothesis` and `experiment` keys linking them to the hypothesis matrix.
- **Repeat `check` until the status is `complete`**: `invalid` lists errors to fix, `draft` means a hypothesis or the novelty is still `pending`. Declare `Results/discussion.json` and `Results/qualitative` in the benchmark's `records`, or `verify` reports them under `undeclaredRecords`.
- **Classify the findings** with the paper-reviewer's **`contribution_type`** (the judge-reviewer; the G-EXP-POC approval refuses `JUDGE_REVIEW_OWED` without it): once `check` reports `complete`, hand the product's `Results/discussion.json` to the `paper-reviewer` agent in its findings mode (or run that stretch inline from `.claude/agents/paper-reviewer.md` when it cannot be spawned), copy the `contribution_type` object it returns (`{"type": <General | Theory | Use-Inspired | Concept & Feasibility | Negative Results>, "why": <at most 600 characters>, "affinity": {<each of the five types>: {"score": <integer 0-100>, "why": <at most 300 characters>}}}`) verbatim into the discussion's top level, record beside it `"contribution_type_protocol"` set to the discussion's `protocol` (the board flags a type judged on an older protocol as stale), and run `check` again; an unknown type, an empty `why`, or an affinity that misses a type, leaves 0-100 or does not put the chosen type on top is `invalid`. The Novelty & Findings tab shows it right after the hypotheses matrix. Never pick the type yourself.

Section reference: `references/output-contract.md`. Read it before reading what `verify` or `probe` reports, or before running the rehearsal or the smoke.

Section reference: `references/command-roster.md`. Read it before running any write verb: the write-verb half of the Command Roster, with every refusal code.

Section reference: `references/command-surface.md`. Read it before running a command outside the write-verb half: the rest of the surface, closed at twenty-one.

Section reference: `references/refusals.md`. Read it when a command refuses, to learn how that refusal is cleared, or when the forge itself crashes mid-flow.

## References

- `references/usage.md` — worked invocations of every command.
- `references/usage-verify.md` — worked invocations, continued: *5. Verify*, *The audit bridge* (`admit`, `compose`) and *Reading `verify`*.
- `references/usage-position.md` — worked invocations, continued: *`position` — refresh and install the execution sequence*.
- `references/usage-discuss-settle.md` — worked invocations, continued: *`discuss` — a question with a return value* and *`settle` — place what `discuss` answered*.
- `references/usage-probe.md` — worked invocations, continued: *`defect`*, *Probe — what stands between this repository and a benchmark*, *The remote-execution seam* and *Reading `probe`*.
- `references/usage-launch.md` — worked invocations, continued: *`propose`*, *`offer`*, *`gate`*, *`launch-plan`*, *`close`*, *`step`* and *`walk`*.
- `references/usage-handoff-guards.md` — worked invocations, continued: *`handoff` — back to the deliberation, sized by reach* and *Guard codes*.
- The worked invocations are one text split by section, in the order above; a pointer to a section of `references/usage.md` finds it in whichever of these files the list names. Sections *0* to *4*, *Adopt an external folder* and the three *Materialize* sections stay in `references/usage.md`.
- `references/next-step-<nextStep>.md` — one file per prescriptive `nextStep` `probe` reports, each the section that stood where its `Stage reference:` line now stands, moved verbatim. Read the one for the `nextStep` `probe` reports.
- `scripts/implementation_cli.py` — every command in [Command Roster](#command-roster), and nothing outside it. Stdlib only.
- `assets/` — pyproject, module, test and notebook templates.
