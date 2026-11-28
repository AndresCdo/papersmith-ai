## `propose` — the campaign proposal

Appends one `proposal` event to `.implementation/position.jsonl`, scoped to
a whole CAMPAIGN — matching `gate --unit`'s own campaign scope — never to a
single job. Names every job it covers, its intended workers, its dependency
edges (if any) and a human-authored rationale: the four facts the spec's
"One Proposal Per Campaign" requirement names.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py propose \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --job governing-search --job ablation-a \
  --worker worker-1 --worker worker-2 \
  --depends-on ablation-a:governing-search \
  --rationale "Full-scale campaign for the accepted research concept."
```

`--job` (repeatable, at least one) is the human-declared subset of currently
discovered job folders THIS proposal authorizes — checked later, at `gate`
time, for job membership. `--worker` (repeatable, at least one) is a
declared list of intended accounts, recorded as write-only history — read by
no code path in this file. `--depends-on <job>:<dependency>` (repeatable,
optional) names one ordering edge per flag. `--rationale` is required and
non-blank, refused `EMPTY_RATIONALE` otherwise — the same discipline `gate`'s
own `--justification` already keeps.

`campaign: {commit, jobSet}` is never argv: it is a live-disk snapshot —
every job folder `_discovered_job_folders()` currently finds, and the single
commit they all currently agree on (`null` when they disagree) — re-derived
identically at `gate` time to detect drift. This is deliberately a
DIFFERENT fact from `--job`'s declared subset: `jobSet` moves the moment ANY
job folder is added or removed, regardless of which jobs this particular
proposal named.

Multi-use by design — there is no consumed marker and no
`GATE_PROPOSAL_CONSUMED`. Calling `propose` again appends a fresh event
rather than editing or replacing the last one; a bound proposal survives a
same-campaign retry (a failed job's retry re-verifies against the same
proposal, no re-propose needed) because its own staleness keys (`commit`,
`jobSet`) are structurally distinct from the authorization's own seven
(never `entrypoint`, never `positionStatus`).

## `offer` — the state-derived action menu

The fifth ledger-appending command, named after its own event kind the same
way `position`/`discuss`/`gate`/`close`/`step` already are. Records the
flow-continuation answer as a closed token (never free text) and publishes a
closed action set: one `launch` per job the identical shared rule `gate`
itself reads (`impl_availability.launch_available`) already says is
available, plus `run-step` when the recorded answer is `yes` or
`expand-contract` when it is `no`. An unavailable action is omitted
entirely — never disabled with a reason attached — and the standing
explanation is still the position sequence and the Decision Gates table, not
a per-action string.

`expand-contract`'s published `command` is a `discuss --about record
--question <text>` invocation, not a write: it carries no `--session`
(`discuss` is the one write-adjacent command that registers none), and
running it verbatim only appends a `discuss` event to
`.implementation/position.jsonl` — `AGREED.md` is never touched. This
repoints what used to publish `position --reconcile` on the same branch, a
write an agent could run believing itself still inside the "what should the
contract still add" conversation this branch is meant to open.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py offer \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --session <your-session-id> \
  --answer yes
```

`--answer` is required on EVERY call — never read back from a prior `offer`
event, no matter how many exist or what they contain. `OFFER_UNANSWERED`
refuses whenever `--answer` is omitted, checked first, before the revision
is even read; the refusal is identical whether the target's ledger holds no
`offer` event, one, or many. A supplied answer is always honored and always
appends a new event — it is never compared against, or deduplicated against,
any prior `offer` event's answer. Refuses `OFFER_ANSWER_NOT_A_TOKEN` when
`--answer` is given something other than `yes`/`no`, and
`REVISION_UNREADABLE` when the pinned revision cannot be read, and
`DOCUMENT_REVISION_UNREADABLE` when a declared document beyond document 0
has no readable revision of its own — no family found in its own
directory, more than one family found there (ambiguous), or a discovered
name that does not read; the detail names the index, label, directory and
cause. It does not touch a token an earlier `offer` already minted; see
`gate`'s own closing paragraph for that gap, stated in full there.

Every published `launch` action's `binding` carries a minted `authorization`
token — a digest over the engine's own re-derived binding (job, commit,
entrypoint, units, rung, revision, position status, and now the digest of
whichever campaign `proposal` event currently names this job, or `null`
when none does), never over this call's argv alone — and its own
`binding.authorization` key names the same value already appended to the
action's `command` string as `--authorization <token>`, so the next step is
to run that command exactly as printed. A token minted while no proposal
covers this job (`proposalDigest: null`) still mints and still passes
`gate`'s own authorization check; `gate` then refuses `GATE_PROPOSAL_UNKNOWN`
on the SEPARATE proposal precondition — publish one with `propose` first.

## `gate` — the launch authorization record

The second, independent precondition a non-rehearsal `submit` reads before it
may run (design's launch-authorization domain). Binds an un-forgeable
readiness measurement — a rehearsal that actually ran and was recorded, read
back through `smokeReady` — to a human-legible justification, and appends
the pair, plus one `authorization-consumed` event naming the token spent.
Prints no token of its own: nothing here can be minted by computing a digest
over the caller's own argv. `--authorization <token>` is required and must
instead name a token an earlier `offer` publish already minted — copy it
from that `launch` action's own `command` string or `binding.authorization`.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py gate \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --session <your-session-id> \
  --job governing-search --worker <account> \
  --justification "Rehearsal passed at the pinned commit; launching the full grid." \
  --authorization '3f9c...e21a'
```

Repeatable `--unit`, in place of `--worker`, authorizes a CAMPAIGN launch
instead — one that will spread across every healthy account via `submit
--unit ...` rather than one named account. It binds the exact ordered unit
list that later `submit --unit ...` will carry, the same derivation
`campaign_consent_token()` already uses when minting the launch's consent
token, and records `worker: null`: a campaign names no single account.
`--worker` and `--unit` are mutually exclusive.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py gate \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --session <your-session-id> \
  --job governing-search --unit shard-0 --unit shard-1 --unit shard-2 \
  --justification "Rehearsal passed at the pinned commit; launching the campaign." \
  --authorization '9a10...5b3c'
```

Once the authorization token itself verifies, `gate` requires a bound
campaign proposal naming this job (published by `propose`) and, when this
job classifies `optional` (`classify_remote_necessity`'s own verdict — the
recorded facts do not decide), a matching human election:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py gate \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --session <your-session-id> \
  --job ablation-a --worker w1 \
  --justification "No declared accelerator or local budget; electing anyway." \
  --authorization '3f9c...e21a' --elect ablation-a
```

`--elect <job>` (repeatable) is argv, per invocation, never stored and
reused — the same "asked every time" discipline `--justification` already
keeps. A job with no declared `accelerator` and no `--local-budget-seconds`
classifies `optional` and needs `--elect` at every gate call; that is
intended, not a bug — it is the recorded facts saying "not decided", never
"skip it".

Refuses `EMPTY_JUSTIFICATION` on blank input, `POSITION_ABSENT`/`POSITION_STALE`
when there is nothing current to gate against, `POSITION_UNBACKED` when a step
is ticked and its witness was never measured — a blank box claims nothing and
is honest for it, a ticked one asserts a step was reached, and a launch is not
authorized against an assertion nobody checked — `POSITION_SHARDS_UNDECLARED`
when the ticked item's witness is `@shard` and nothing named where a returned
shard lands (no `distribution.shardsRoot` declared, `gate` itself carries no
`--shards` flag to override with) — a different fact from `POSITION_UNBACKED`:
this tick was never told where to look, rather than looked-at and found
silent — `NOT_READY` when no passing
rehearsal is on file for this job at its current pin (and, for a campaign
`--unit`, when any worker the bound `propose` record names has no passing
rehearsal of its own at that pin — the refusal names each one, because a
rehearsal binds to the worker it ran on and a campaign spreads over all of
them), `JOB_SERVICE_AMBIGUOUS` when folders of `--job`'s name sit under more
than one service and no `--service <service>` selects one, `SEQUENCE_NOT_REACHED`
when an earlier item in the sequence is still open — a launch that would skip
a rung is refused rather than authorized around it —
`GATE_WORKER_UNIT_CONFLICT`/`GATE_WORKER_REQUIRED` when `--worker` and
`--unit` are both given or neither is, `BARE_WORKER_ID` when `--worker` names a
bare team owner (`carlos`) on a backend whose worker id for it differs
(`colab:carlos`; `launch-plan` refuses it the same way), six authorization codes:
`GATE_AUTHORIZATION_REQUIRED` (`--authorization` omitted — there is no
default), `GATE_AUTHORIZATION_UNKNOWN` (no ledger record vouches for the
token, or it no longer re-digests to its own recorded fields),
`GATE_AUTHORIZATION_SUPERSEDED` (a legitimate token minted before
`proposalDigest` joined the binding, re-digesting correctly under the
7-key shape that predates it — diagnostic only, refused exactly as hard as
`UNKNOWN`), `GATE_AUTHORIZATION_MISMATCH` (the record names a different job
or unit list), `GATE_AUTHORIZATION_STALE` (a bound fact — pin, entrypoint,
rung, revision, position status — has moved since minting, never merely
elapsed time), and `GATE_AUTHORIZATION_CONSUMED` (the token already
authorized one successful `gate` call; single-use, never reusable); three
proposal codes: `GATE_PROPOSAL_UNKNOWN` (the token names no campaign
proposal this ledger still vouches for), `GATE_PROPOSAL_MISMATCH` (a
genuine, current proposal exists but does not name this job),
`GATE_PROPOSAL_STALE` (the proposal's own `commit`/`jobSet` no longer
matches live disk); and two election codes: `GATE_ELECTION_REQUIRED` (this
job classifies `optional` and no `--elect` names it),
`GATE_ELECTION_MISMATCH` (`--elect` names a different job, or names this
job while it does not classify `optional`). There is deliberately no
`GATE_PROPOSAL_REQUIRED` and no `--proposal` flag — the proposal
precondition is entirely engine-derived from the authorization token's own
`proposalDigest`, never argv. A `gate` record written before this mechanism
existed carries no token and is neither migrated nor invalidated — the
requirement binds the *command*, not the record.

A later `offer` call over a changed experiment contract does not revoke an
outstanding, unconsumed token, either — `offer` no longer recomputes or
compares any contract digest at all (see `offer`'s own docstring). This is
reasoned, not executed or measured: `_AUTHORIZATION_BINDING_KEYS` carries no
contract fact, and adding one would make every token minted before this
mechanism existed re-digest to a different value — refused as
`GATE_AUTHORIZATION_UNKNOWN`, whose own message says the event was edited
after minting. That would be a true refusal under a false explanation, and
this codebase does not ship one. Only the seven facts
`GATE_AUTHORIZATION_STALE` already names can invalidate a token; a change to
the underlying contract is not one of them, and no new `gate` refusal exists
to close that gap. It is left open on purpose. `GATE_PROPOSAL_STALE` is a
separate, later check over a separate fact (the proposal's own `commit`/
`jobSet`, never `_AUTHORIZATION_BINDING_KEYS`' seven) — it does not widen
what invalidates the token itself.

## `launch-plan` — what is still missing before a job launches

Read-only: appends no ledger event, mints no token and writes no file. Run it
before `generate-job` and again before `gate`, so the refusals a launch would
meet one at a time are read in one call instead.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py launch-plan \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --job <jobName> \
  --worker <account> --session <your-session-id>
```

Prints one object whose `acts` lists `propose`, `offer`, `gate` and `submit`
in that order. Each act carries `status` — `done`, `blocked` (it would refuse
now), `next` (it would succeed now) or `pending` (an earlier act owes first)
— the `code` it would raise now, and the exact `command` to run; `next`
repeats the first act that is `blocked` or `next`. Every verdict is the one
the act itself reaches, read through the same functions:

- `offer` is `blocked` with the shared launch rule's own code
  (`impl_availability.launch_available`, the rule `gate` and `offer` read):
  `POSITION_ABSENT`/`_STALE`/`_UNBACKED`/`_SHARDS_UNDECLARED`/`_DISAGREES`,
  `NOT_READY`, `SEQUENCE_NOT_REACHED` (with `facts.reason` `no_witness` when
  no item names `@rehearsal <job>` — its `command` is then `position
  --reconcile`, which inserts the item before the remote step) or
  `RUNG_NOT_ATTAINED`; `done` once an unconsumed authorization covers the
  launch's current binding (its `authorization` names the token).
- `propose` reports `GATE_PROPOSAL_UNKNOWN`, `_MISMATCH` or `_STALE` until a
  current proposal names the job. It is `pending`, not `next`, while `offer`
  is blocked: a proposal freezes the campaign's pin, and the work that clears
  `NOT_READY` (a regenerated job, a fresh rehearsal) is what moves it.
- `gate` is `next` once `offer` is done, with the token in its command and
  `--elect <job>` when the job classifies `optional` (`elect: true`); `done`
  once a `gate` record `submit` accepts for `--worker` exists at the pin.
- `submit` carries `DIAGRAM_NOT_VALIDATED` while an approved experiment
  diagram is not validated, either with the dashboard's "Validar diagrama"
  or by the operator's explicit approval in the conversation recorded with
  `diagram_cli.py validate`, and its command names the
  consent token for `--worker` and `--backend <service>` (this engine never
  prints a service name).

When the ladder still owes the launch something, the object also carries
`launchLadder`, the same key `verify` reports.

A job is identified by `(service, job)`. When folders of the same job name sit
under two services, pass `--service <service>` — the `service` the step
declares — and the plan reads that folder and its own rehearsal; without it the
call refuses `JOB_SERVICE_AMBIGUOUS` rather than letting the first folder
shadow the other. One folder per job name needs no `--service`, exactly as
before. The printed `gate` command then carries `--service <service>`, a
placeholder like `submit`'s `--backend`.

**Concurrent launches.** When more than one remote step can launch at once,
the object also carries `concurrentLaunches` — the same key `walk` returns:

- `launchable`: each `{step, job}` whose act is `launch` and whose `reads` are
  all produced by steps already done (or that reads nothing, `reads: []`).
  These are independent — in particular steps placed on different services —
  and may go out at the same time, **each through its own** `launch-plan
  --job <job>`, `propose`, `offer` and `gate`.
- `waiting`: each remote step whose `reads` come from a step not yet done,
  with the producing step(s) named in `waitsOn`. A step declaring no `reads`
  key at all waits on every owed step ahead of it — undeclared is read as
  dependent, never as independent.

With one launchable step the key is absent and the plan is the serial one.

## `close` — the finishing precondition

Writing the position becomes a precondition of finishing, not a courtesy:
`close` refuses while a transition has been made and not recorded, and names
which one, rather than always succeeding.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py close \
  --target implementations/<repo> --name <Name> \
  --revision research-concept-r05.md --session <your-session-id>
```

Checked against the position exactly as recorded, before the refresh that
follows — the identical ladder `gate` calls first
(`impl_availability.position_honest`, shared rather than reimplemented):
`POSITION_ABSENT` when no section was ever generated and the target
declares a flow, `POSITION_STALE` when
it is bound to a revision that has moved on, `POSITION_UNBACKED` when a
sequence item is ticked and its witness was never measured, `POSITION_
SHARDS_UNDECLARED` when the ticked item carries a `@shard` witness and
nothing named where a returned shard lands — neither an explicit `--shards
<dir>` at `position` nor this target's own declared `distribution.
shardsRoot` — so the tick cannot be checked at all, a different fact from
`POSITION_UNBACKED`'s "checked, and found silent", and `POSITION_DISAGREES`
when a recorded mark still contradicts its own measured evidence. Right
after that ladder, a second and independent axis: `AGREEMENT_DISAGREES`
when a ticked `AGREED.md` checklist item's own declared
`test_<id>` witness (`settle --witness`) is absent from a fully-parsed
`tests/` — the only place in the whole CLI this ever gates; `verify` and
`probe` only ever report it. Only once both checks are clean does `close`
refresh — picking up any position witness that has become measurable since
— and record the transition. A second `close` over the identical, unmoved
position reports `"not_open"` rather than appending a second event.

**A position is owed only where a flow is declared.** Every position
witness is an execution one (`@step`, `@notebook`, `@record`, `@rehearsal`,
`@shard`), so a target declaring none of `__levels__`, `__steps__`,
`__records__`, a shard root (`distribution.shardsRoot`) or a job folder
under `tools/` has nothing a sequence could honestly name — a proposal-only
target, before any experimental stage defines a ladder. There `close` does
not refuse `POSITION_ABSENT`: it checks `AGREEMENT_DISAGREES` and
`DISCUSSION_UNANSWERED` as always, skips the refresh, records the close
over an empty sequence, and its response carries `"positionOwed": false`
(the key is absent whenever a position was owed). Declare any part of a
flow and the position is owed again; an existing position block is always
held to the full ladder. `POSITION_ABSENT`'s detail names what the target
declares.

## `step` — run one declared local step, isolated

The executor for the isolation rule stated at the very top of `SKILL.md`
("Executing a notebook needs `PATH`, not just the right `python`"): a target
names one callable in its own `__steps__`, and this runs exactly that one,
as a subprocess under the target's own `.venv/bin/python`, `PATH` prefixed
by that interpreter's own directory so a notebook's kernelspec resolves it
rather than whatever `python` happens to be first on the inherited `PATH`.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py step \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --step verification
```

## `walk` — the flow walks itself, act by act

`step` runs exactly one. `walk` runs the ones the flow still owes, in the
order the flow declares, and stops at the first act a person has to take.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py walk \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --revision research-concept-r17.md
```

It asks `probe` what is owed, routes each step by its own declared
`placement`, and then **executes the published subcommands as subprocesses**
rather than calling their functions -- so every guard those carry applies
exactly as it does to somebody running them by hand. After each local step it
refreshes the position and records that step's product, because `step`
refuses on a dirty tree and every step dirties it with its own output; the
message names the step and narrates nothing, which is the half that stays
yours.

The subject defaults to `walk: <step>`. A target whose history is held to a
convention (a Conventional Commits hook, a CI lint) passes its own shape with
`--commit-template`, where `{step}` is the one placeholder:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py walk \
  --target implementations/<repo> --name <Name> --session <your-session-id> \
  --revision research-concept-r17.md --commit-template 'chore(walk): {step}'
```

A template with no `{step}`, any other brace, or more than one line is refused
`WALK_COMMIT_TEMPLATE_MALFORMED` before anything runs: a commit nobody can
trace back to its step is worse than the mechanical default. No receipt or
ledger records the message, so changing it between walks changes nothing on
disk but the history.

It stops, rather than refusing, and says where: at a `launch`, at a `blocked`
step nobody routed, or at the first act that refused -- returning `performed`
and `stoppedAt` so the answer is what it did and what is left. When more than
one remote step is ready to launch at that point it also returns
`concurrentLaunches` (`launchable`, `waiting` with `waitsOn`, and a `note`;
see `launch-plan` above): a step whose `reads` are produced by steps already
done, or by the local steps this walk just ran, does not wait for the launch
`stoppedAt` names, so independent remote steps — on different services in
particular — can be launched together, each through its own gate. The walk
still launches none of them. It stops
rather than skipping ahead because the flow is ordered: a step that cannot
run is one whose output every later step reads.

**It has no path to `submit`.** A launch is hours of somebody's quota and is
the one act whose plan a person asked to see first, so the walk hands it over
instead of taking it.

Omit `--revision` and no position refresh runs between steps, which means an
ordered next step will refuse -- the flag is what lets a walk be more than one
step long.

Runs exactly one step per call — no flag sequences or dispatches more than
one, and this never consults `probe`'s `nextStep`. A step that declares
`advances` is refused `STEP_SEQUENCE_NOT_REACHED` while an earlier sequence
item is still unticked — and the mark it reads is the literal one in the
target's own `AGREED.md`, which a step that just ran does not update.
`position` is the only writer into that section, so `step` never re-derives
it; the refusal publishes the exact `position` refresh instead, bound to the
revision the block already names, as a command run unedited. That pair —
**run the step, commit its product, re-derive `position`, run the next
step** — is the whole loop between two ordered steps.

Every successful call publishes that loop for itself, in `next`, so it is
read where it is needed rather than remembered from here. `next[0]` is the
`git status --porcelain` listing of what this step just left in the tree:
**a step's product must be committed before the next step runs**, because
every step dirties the target and the next one refuses `DIRTY_WORKTREE`
until it is clean. The commit message is the operator's; this skill never
writes one. `next[1]`, when the product carries a readable position block,
is the exact `position` refresh, bound to the block's own revision. A
six-step flow is therefore six `step` calls, five commits and five
refreshes — not one command repeated six times. Refuses `DIRTY_WORKTREE`
before any subprocess spawns (a step mutates the target, same guard
`plan`/`apply` already call). When the ledger's latest `step` event is a
bare `started`, that refusal's published question says so: it names the
step that was killed, when it started, that what it left behind is partial
product a re-run does not resume, and it publishes `git clean -nd` — a dry
run listing exactly which untracked paths a cleanup would remove, removing
none of them. Which of them are the dead run's leftovers stays the
operator's reading; the engine never authors the removal. Also refuses `STEPS_UNDECLARED` when the target's
`__steps__` names nothing at all, `STEP_UNKNOWN` when it names something and
`--step` is not one of them, `STEP_MALFORMED` when the named entry is
missing `module` or `function`; `INTERPRETER_ABSENT` when the target has no
`.venv` yet (`env` first); and, once the subprocess itself has run,
`STEP_MODULE_MISSING` / `STEP_FUNCTION_MISSING` / `STEP_NOT_CALLABLE` when
the declared callable does not resolve inside the venv, or
`STEP_RUNNER_SILENT` when the process exited without ever writing a verdict
— died before resolution even began, so nothing here can say whether the
step ran. Those four target-side refusals each leave a `refused` terminal
event in the ledger naming the code; the forge-side refusals above them
(`FORGE_DEFECT_OPEN` through `INTERPRETER_ABSENT`) leave nothing at all,
which is what keeps "no event" meaning exactly one thing.

Every run past `INTERPRETER_ABSENT` appends a **pair** of `kind: "step"`
events to `.implementation/position.jsonl`. The first, `outcome:
"started"`, is written the instant before the subprocess spawns and carries
the step's name, its dotted callable, the interpreter path and the session —
nothing else. So the ledger's *shape* answers the question an exit code
cannot: **no event at all means this command never started** (a mis-resolved
invocation, a wrong working directory — nothing here ever ran); **a
`started` with no partner after it means it started and was killed** (a
harness timeout, a `SIGKILL`) and its product is partial; **a terminal event
means it ran and reported**. Do not read a step's success off an exit status
or off stdout: read it off this pair.

Every successful call also publishes `wrote`: what this run changed inside the
product folder, split by whether this step owns it. A `__steps__` entry names
`produces`, the list of path roots -- relative to the product folder -- that
step and only that step writes into; `step` snapshots the folder before the
spawn and again after the child reports, and answers `own` (everything changed
lies under those roots), `nothing` (the run returned and changed nothing under
them), `foreign` (it changed paths outside them) or `undeclared` (the step named
no roots, so neither reading is available). `foreign` is the one nothing else
here can see: a step that writes into a neighbouring step's product still
reports `outcome: "returned"`, still passes every check, and may change only a
field inside a file nobody opens. Files are compared by `(size, mtime)` -- every
write a filesystem records moves it, and a file touched without its bytes
changing reads as written, which is the safe direction for a guard about who
wrote where. `.implementation/` is excluded, for the reason the dirty-tree guard
excuses it.

`wrote` also carries `ignored`: which of this run's own written products,
under its declared roots, the repository's own ignore rules exclude. Answers
the question `status`/`inside`/`outside` cannot -- a path can be entirely
`own`, exactly where the step was told to write, and still never enter the
repository's history, because a rule written for what existed some earlier
day also excludes what was written today. `ignored` is always present, `[]`
when nothing is excluded; it is computed over `inside` only, since a foreign
write already gets the strongest reading this skill can give it. When
`ignored` is non-empty, `ignoredNote` carries the same, singly-defined
consequence sentence every sibling note in this file carries -- it reports
what is excluded and never repairs it, exactly as this whole reading never
gates on what it finds. The same block, minus its constant note and its
ignoredNote, is written into the terminal ledger event, so both readings
survive the process that took them.

That same pair is also the only cost figure this skill has, and `step`
publishes it: `lastRun` on every successful call carries the elapsed seconds
of the LAST completed run of the step being run, folded from its own
`started` -> terminal stamps. It is a measurement of that run and never a
budget for this one — the same step over a larger scale costs what it now
costs — and it is deliberately not an `expectedMinutes` a target declares:
a field this skill reads is a field a repository built from zero would have
to be made to ship, and nobody chose that obligation. The limit is stated in
the payload rather than implied. `status: "unmeasured"` is what a step
nobody has run yet reports, which is exactly the run whose cost surprises
somebody; a run that started and never reported measured nothing and is
skipped, so the field says the same thing the ledger's own shape does.

The terminal event carries the step's name, its dotted callable,
the interpreter path, `outcome` (`returned`/`raised`/`unknown`), exit
status, `error` (the raised exception, formatted once inside the
subprocess itself, since the step's own stdout/stderr are inherited live
rather than captured), and `suiteDigest` — `suite_digest(target)`, every
`.py` under `src/` and `tests/` plus five fixed environment manifests
(`requirements.txt`, `pyproject.toml`, `setup.cfg`, `tox.ini`,
`pytest.ini`), computed fresh at write time, unconditionally regardless of
outcome. This reverses "no digest field" only for a bare runner step with
no self-stamping artifact of its own; a notebook still recomputes
`source_digest` fresh against its own `DIGEST_MARKER` output, so a
ledger-carried copy there would still be redundant. An `@step <name>`
witness in `position`'s own sequence folds the ledger's latest event per
name (latest wins) against a live digest: `True` for a current `returned`,
`False` for a current `raised`, `unmeasured` for a stale digest, a
pre-change event with no digest at all, or no event at all — never a false
`True`/`False` over code nobody ran against.

A step that runs remotely — one declared `placement: "remote"` with a
`job`, or one named after a job folder, the same two links `position
--reconcile` uses — is not measured from this ledger at all, so running it
locally with `step` never ticks it. `position` ticks it after `fetch`: the
main remote-execution ledger (`<Name>/.remote-execution/ledger.jsonl`; a
rehearsal in `smoke.jsonl` never counts) must hold a `returned` for every
worker's latest submission of the job, judged `current` by the
remote-execution fold (not quarantined as `fromStaleSubmission`), and the
returned artifact's `bootstrap.json` must name the commit the job folder is
pinned to now — a result from a pin the job has moved past expires, as a
smoke record does at `readiness`. Anything else reads `unmeasured`, never
`False`, and its `reason` says what is missing.

The digest is not narrowed to the code a step executes, and that is
deliberate: a step's callable may run the suite, read a file under `tests/`
or spawn a subprocess, and the engine cannot see which. A narrower scope
would let a mark stay satisfied over an edit the step actually runs. The cost
is that any edit under `src/` or `tests/` (a test-only edit included) or to
one of the manifests makes every earlier step mark unmeasured until that
step runs again, so commit the code and the tests before the first pilot
step and run the steps last. Each unmeasured `@step` item in a position
state's `unmeasured` list carries `reason`,
which says whether the step never produced a verdict or its last run no
longer counts and gives the exact `step` command that clears it, and
`digestScope`, which states this scope. **Stated non-goal**: this does
not distinguish a fully-executed suite from one that skipped tests —
`pytest` exits 0 on skips, so `returned` grades green over a skipped suite
exactly as a notebook report already does. An unknown `--step` name is
`STEP_UNKNOWN` on this command; the identical operand named inside a
position sequence's `@step` witness is `POSITION_STEP_UNKNOWN` instead,
raised by `position` (an argument to `step` is an invocation the caller
typed; a position item's operand lives in AGREED.md, so clearing it means
editing the document or declaring the step) — `STEPS_UNDECLARED` covers
the case where `__steps__` names nothing at all, in either command,
verbatim. This never touches `gate`: it calls none of the remote-execution
loaders, and a `kind: "step"` line is invisible to
`_verify_launch_authorization`, which selects on the exact string
`"gate"`.
