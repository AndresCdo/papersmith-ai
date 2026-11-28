---
name: remote-execution
description: "Trigger: run, track and fetch remote work on Kaggle or Colab workers through `remote_cli` (generate-job, preflight, smoke, readiness, submit, status, poll, fetch, reconcile). Append-only ledger; readiness comes from rehearsal evidence."
---

# Remote Execution

**Scope.** Durable record of what a repository has submitted to a remote worker, what came back, and how much to submit at once: the append-only ledger and the fold that derives per-entrypoint state, the capacity clamp and worker auto-selection, the `remote_cli` front door (`submit` with its path guard, `status`, `poll`, `fetch`, `reconcile`, `distribute`, `remaining`, `generate-job`, `smoke`, `record`, `readiness`, `preflight`, `generate-jobs`, `prune-caches`), the backend-agnostic adapter seam (ABC, frozen shapes, registry), and one shipped backend -- `adapters/kaggle.py`, the only file here allowed to name a service, shelling out to `adapters/kaggle_driver.py`, the only one allowed to import the pinned `kagglesdk` client. Credentials travel as a `CredentialHandle(worker_id, token_path)`, read at one expression in that one file; readiness is derived from `smoke.jsonl` evidence, never a human assertion and never a clock. Stdlib-only except that one named driver script.

A submission to a remote worker is a fact once it happens, and this skill's
job is to make sure that fact survives being written, to derive current
state from the record rather than store it separately, and to decide how
much work a worker is asked to take on at once without either side of that
decision asserting the other's fact. One concrete adapter ships today —
`adapters/kaggle.py`, the only file here allowed to name a service, shelling
out to `adapters/kaggle_driver.py`, the only one allowed to import the
client — alongside the CLI a user would invoke directly (`submit`, `status`,
`poll`, `fetch`, `reconcile`). This skill's own suite reaches neither: it
exercises both the adapter and a `FakeAdapter` against fakes, never the
network, so a defect that only a live account can produce is invisible to a
green run here and has to be found by using it. One was, on 2026-09-24 —
see the capacity op's bullet under "What this skill cannot see".

## The objective flow

**Why this skill was invoked, and where it has to arrive.** Declared here and in
`OBJECTIVE_FLOW`, held equal by a test, and independent of any ledger, job folder
or result on disk. `status` answers *where am I* by folding what happened; this
answers *what is this for*, which nothing on disk implies.

It exists for the moment something breaks. A session that hits an error, an
interruption or a gap consults it, locates itself, resolves what blocks, and
rejoins. Every refusal this CLI raises carries it — which required creating the
single place they all reach a reader, because there were fourteen and nothing
could hold them to agreeing.

**Purpose:** carry work a repository declared to a worker and bring its result
back verified — not accepted, not running, back and current.

| Stage | Establishes | Behind you when |
| --- | --- | --- |
| `reachable` | A job folder pinned to a commit the declared remote can actually serve, which is what a worker clones | `generate-job` wrote the folder — it proves the pin against the remote before writing a byte, so a folder that exists is a pin that was published |
| `wire` | That this worker, at this pin, carries current — paid in minutes rather than in the hours a campaign costs | `readiness` says ready, from a verdict derived from a rehearsal's own evidence and never asserted |
| `authorized` | A launch bound to this exact commit, entrypoint and unit list, with a token minted for it and consumed once | a `gate` record matches; a bound fact that moved makes it stale, which is not the same as time passing |
| `sent` | The submission is out and the ledger knows it, so no second one answers a question already being answered | the ledger holds it with a terminal state |
| `returned` | The result is on disk, current, and not quarantined | this is the arrival; it is behind nobody |

**Arrival:** the result on disk and verified as the current one, which is the only thing anybody can read a number out of.

**`reconcile` is not a stage and never advances one.** It is the way back when
the ledger and the service stop agreeing — `drift`, or a ledger line that could
not be read at all — and it returns to `sent`. Said explicitly because without
it `drift` reads as having lost the work rather than as a detour.

**Two stops are a person's, not defects to repair:** publishing the commit a
worker would clone, which `generate-job` refuses without and names precisely,
and authorizing the launch itself.

**Arrival is the result back and verified, never the submission accepted.** That
distinction is the whole point: a submission the service took is a receipt, and
a receipt is not a measurement. Between the two sit a poll, a fetch, and a
quarantine that refuses a result which is not current.


## What this skill cannot see

**It does not know how much time budget a worker has left, and it has no way
to find out.** The adapter seam exposes `capacity` -- how many submissions may
run at once -- and `list_active`. Neither is a time budget. `distribute` plans
in concurrency slots, so its answer is "how many can run simultaneously",
never "how many hours remain this week".

**The capacity op's per-ref handling is written, and it lives in
`kaggle_driver.py`, not `adapters/kaggle.py`.** `reconcile` makes exactly one
remote call, `adapter.list_active(worker)`, which reaches a zero-argument
capacity op (`kaggle_driver.py::cmd_capacity`) that enumerates this worker's
kernels with one `list_kernels` call and then issues one status request per
ref. `adapters/kaggle.py` never talks to the service directly; it only
consumes that op's JSON result, so the loop this bullet is about was always
INSIDE the driver, never inside the adapter.

MEASURED, not assumed, against the live service on 2026-09-24, across all 9
accounts configured on this repository at the time: `list_kernels` itself
succeeded on every single one of the 9. Two distinct per-ref failure shapes
explained 7 of the 9 looking unreachable before this was fixed:

- HTTP 404 from `get_kernel_session_status` — 17 refs across 6 accounts
  (per-account spreads ranging from 1-of-13 to 9-of-20; the accounts
  themselves are deliberately not named here — this file ships in the kit
  to other people's workspaces, and `AccountVocabularyLeakTests` refuses
  any skill source that names a stored account of the machine it is read
  on. The counts are the evidence; the identities are not). A 404 on that
  endpoint
  means no session exists for that kernel — a reading that rests on the
  ordinary meaning of a 404 on a session-status resource, NOT on ever
  having observed a genuinely `queued` or `running` kernel answer
  differently: no account had one in flight at probe time, every resolved
  status was `COMPLETE`, `ERROR` or `CANCEL_ACKNOWLEDGED`. Say that
  plainly; do not overstate it into a claim this measurement never made.
- `ValueError` from `ref.split("/", 1)` — one of the nine accounts enumerated
  an entry with `ref == ''` and `title == '[Private Notebook]'`;
  `''.split("/", 1)` yields `['']`, which cannot fill the two-target
  unpack, and raised before any request was attempted. The 2 healthy
  accounts simply had zero unresolved refs.

A hypothesis TESTED AND REFUTED against that same measurement: the
per-kernel `current_version_number` field does NOT discriminate a
resolvable ref from an unresolvable one — every enumerated kernel reported
`0`, resolved and unresolved alike. Do not gate anything on it and do not
retry citing it as evidence either way.

Before the fix, NEITHER shape was caught: `cmd_capacity` had no per-ref
exception handling at all, so either one propagated straight out of it and
turned a successful enumeration into a driver-level refusal, which
`adapters/kaggle.py`'s `_parse_capacity_result` then stamped `"(list_kernels
failed structurally)"` — the enumeration had succeeded, one downstream
per-ref call had not, and the operator was told the service was
unreachable. `cmd_capacity` now guards a ref before using it (one with no
`/` is recorded unresolved without an attempt) and wraps the status call
itself so any exception it raises makes that one ref unresolved without
interrupting the refs around it, returning `{"kernels": [...], "unresolved":
[{"ref", "reason", "detail"}, ...]}` and exiting 0 whenever `list_kernels`
itself succeeded. `reason` is one of three facts: `session_absent` (404 —
definitive, no session exists), `unaddressable_ref` (never asked), or
`status_lookup_failed` (timeout/429/5xx — genuinely unknown).
`adapters/kaggle.py::list_active()` counts a ref confirmed
`queued`/`running` OR left `status_lookup_failed` as active (undercounting
an unknown ref would oversubscribe a worker). `session_absent` and
`unaddressable_ref` are real evidence of NOT in flight, so an all-404
account is ordinary and idle and returns `[]`; the fail-closed raise fires
only when nothing resolved and no definitive evidence exists either.

**Any plan that reasons in weekly hours takes that number from the operator.**
Ask; do not assume, and never read one out of this repository.

This is stated first because getting it wrong is not hypothetical. A comment
in `adapters/kaggle.py` once recorded one rehearsal's cost as `75s of a
21600s/week (6h) per-account quota`. No constant held that figure, no code
read it, no test covered it -- an aside wearing the shape of a documented
service property. Two sessions built arithmetic on it and produced a two-week
schedule for work that fits in an afternoon; the operator's real figure was
four to five times larger.

**The tell was available the whole time.** Before believing a number that
governs spending, look for the constant that holds it, the code that reads it,
and the test that covers it. A number nothing enforces is a sentence, not a
limit.

## Current Scope

Section reference: `references/scope-front-door.md`. Read it before a `submit` (worker selection, `--unit`, slot queues, lanes, the diagram, consent and launch-authorization gates) or before explaining what `status`, `poll`, `fetch` or `reconcile` reported: the ledger, the adapter seam, the packer and the `remote_cli.py` front door.
Section reference: `references/kaggle-adapter.md`. Read it before a Kaggle submission, poll or fetch, or a question about how its credential travels or which machine it asks for: the one adapter that names a service, with the credential-transport table.

Section reference: `references/jobfolder.md`. Read it before `generate-job`, or before explaining a job folder's pins, its clone paths or its clone measurement.

Section reference: `references/runner-assets.md`. Read it before debugging what runs on the worker: the bootstrap and invoke cells, the notebook shape, the handoff, the declared accelerator and the local-sufficiency budget.

## The commands

`remote_cli.py` accepts exactly thirteen top-level subcommands; this table is the
closed roster `skill-audit`'s `roster` move derives against, driving the CLI
with a nonce it cannot accept and reading the accepted set out of its own
refusal.

| Command | What it does |
| --- | --- |
| `submit` | submit one notebook to a registered backend's worker |
| `status` | report the fold for one product's ledger; resolves nothing |
| `distribute` | report how opaque work units would spread across every healthy worker account right now, with each worker's per-slot `shares` and, when units outnumber the slots, each slot's `queues` and their `sessionFit`, and the units already returned complete under `done` and still running under `inFlight` (neither placed again); issues no work and records nothing |
| `remaining` | report which declared units have no complete result yet (`complete`, `inFlight`, `unknown` with its `refetch` commands, `remaining`, in the declared order), the list the next campaign sends; asks no backend and records nothing |
| `poll` | ask the adapter for one submission's status |
| `fetch` | materialize one submission's result, quarantining it when it is not current; an incomplete result is kept under `partial/` and, when the run is over (`failed`/`unknown`), recorded `errored` naming it |
| `reconcile` | compare the ledger against the adapter's `list_active()` in both directions |
| `generate-job` | generate a forge-owned job folder at `<target>/tools/<service>/<job-name>/` |
| `generate-jobs` | generate every remote step's job folder in one call from the product's declared `__steps__` (and a `schedule` output), deriving service, run, clone paths, code bundle, requirements, carry paths and `--dataset` inputs, with per-step smoke kwargs, carry paths and input datasets and an `--only`/`--skip` selection; prints one row per job and the single `preflight` command to run next |
| `smoke` | smoke-run bookkeeping: its nested `record` stores a rehearsal's evidence-derived verdict (`smoke record`) |
| `readiness` | state whether a job is ready for a full submission on a worker, from that worker's own latest rehearsal; reports only, issues no submission |
| `preflight` | check a generated job locally before its first remote rehearsal, one `pass`/`warn`/`fail` row per check with its evidence and fix, including a local rehearsal of its smoke; exits non-zero on any `fail`, never submits |
| `prune-caches` | list, or with `--apply` remove, the dataset caches, bytecode, virtual environments and VCS metadata an older fetch brought back under `<product>/.remote-execution/**/clone/`; results, models, logs, notebooks and rehearsal evidence stay |

## Refusal codes

Refusals that carry a stable code print it first in the message, so a caller
can branch on it without parsing prose.

| Code | Raised by | Meaning |
| --- | --- | --- |
| `DIAGRAM_NOT_VALIDATED` | `submit` (every mode) | the product holds an approval whose experiment diagram the operator has not validated |
| `CAMPAIGN_WORKERS_NOT_READY` | campaign `submit` (`--unit`, not `--smoke`) | a worker the distribution assigns units to has no passing rehearsal of its own at the current pin; the message names every such worker |
| `DUPLICATE_SUBMISSION_ID` | campaign `submit` | the backend answered two slots of one campaign with the same submission id; the repeat is not recorded |
| `LEDGER_EVENT_TOO_LARGE` | campaign `submit` | a slot's share of units would make its `submitted` event exceed the ledger's 4096-byte line; checked for every slot before the first submission, so nothing is sent |
| `PLACEMENT_NOT_CONSENTED` | campaign `submit` (a slot queues more than one unit, or units are `done` or `inFlight`) | the token's campaign part matched, but its placement part does not approve this exact placement (each slot's queue and the units left out as done or in flight, named in the message): capacity moved, a unit was launched or a result returned since `distribute`, or the token approved another campaign. Checked after the read-only distribution, before anything is sent; the message names the placement and asks for a fresh `distribute` |
| `CODE_BUNDLE_NOT_CARRIED` | `generate-job --code-bundle` | the service's adapter does not declare `CODE_BUNDLE_MAX_BYTES`, so it cannot ship a code bundle; refused before any git call |
| `CODE_BUNDLE_TOO_LARGE` | `generate-job --code-bundle` | the compressed bundle exceeds the service's `CODE_BUNDLE_MAX_BYTES`; the message names both sizes and nothing is written |
| `CODE_BUNDLE_UNSAFE_ENTRY` | `generate-job --code-bundle`, the runner | an archive entry is absolute, carries `..`, is a link or special file, or lies outside the declared clone paths |
| `CODE_BUNDLE_MISMATCH` | `submit`, the backend's push, the runner | the job folder's `code-bundle.tar.gz` is absent, does not hash to `codeBundle.sha256`, or (at `submit`) holds files that differ from the pin's; nothing is pushed or unpacked |
| `CODE_BUNDLE_WITH_REPO_CREDENTIAL` | `generate-job` | `--code-bundle` and `--repo-credential` were both given; a bundled job never clones, so the credential would be ignored. Refused before anything is read or written |
| `WORKSPACE_WITHOUT_DATASET` | `generate-job --workspace` | `--workspace` was given without `--dataset`; it only chooses which registry `--dataset` reads, so alone it would change nothing |
| `DATASET_UNKNOWN` | `generate-job --dataset`, `generate-jobs --dataset` | the slug is not in the workspace's `datasets/registry.json` |
| `DATASET_LICENSE_NOT_ALLOWED` | `generate-job --dataset`, `generate-jobs --dataset` | the dataset's license decision is missing or refused; run `/datasets license` first |
| `DATASET_NOT_PREPARED` | `generate-job --dataset`, `generate-jobs --dataset` | the dataset has no official preparation (`/datasets prepare`), so there is no sha256 to record |
| `DATASET_NOT_PUBLIC` | `generate-job --dataset`, `generate-jobs --dataset` | the dataset is published privately and its source names no public dataset page; the fix names `/datasets publish ... --public` with the operator's consent. Nothing is uploaded |
| `DATASET_NOT_PUBLISHED` | `generate-job --dataset`, `generate-jobs --dataset` | the dataset is not published and its source names no public dataset page a worker can attach; the fix names `/datasets publish` with the operator's consent. Nothing is uploaded |
| `DATASET_HOST_NOT_ATTACHABLE` | `generate-job --dataset`, `generate-jobs --dataset` | the dataset resolves to a host other than the one the service's adapter attaches from (`INPUT_DATASETS_HOST`) |
| `DATASETS_SKILL_MISSING` | `generate-job --dataset`, `generate-jobs --dataset` | the workspace has no `skills/datasets/scripts/datasets_cli.py` beside this skill, so the registry cannot be resolved; the fix names `smith upgrade` |
| `STEPS_UNREADABLE` | `generate-jobs` | the product's `src/<Package>/__init__.py` or `config.py` does not parse, or the `__steps__` it assigns is not a literal the reader can evaluate without running the target's code |
| `SCHEDULE_UNREADABLE` | `generate-jobs --from-schedule` | the file is not readable JSON, holds no `steps` list, or a step has no `id` or names no `services` |
| `STEP_UNKNOWN` | `generate-jobs --only`, `--skip`, `--smoke-kwargs-for`, `--carry-path-for`, `--input-dataset-for` | the step name is not a remote step the product's `__steps__` declares (undeclared, or declared with another placement); the message names the remote steps. Refused before anything is written |
| `STEP_SELECTION_CONFLICT` | `generate-jobs --only`, `--skip` | one step is named by both `--only` and `--skip`, a `--*-for` flag names a step the selection leaves out, or the selection leaves no remote step. Refused before anything is written |
| `STEP_DECLARATION_MALFORMED` | `generate-jobs` (that job's row) | the step's `smoke` is not an object of `module`, `function` (strings), `kwargs` (an object) and `requiredEvidence` (a list of strings), or its `carry` is not a list of paths; only that job is refused |
| `SCHEDULE_IS_A_PLAN` | `generate-jobs --from-schedule` | the file is the schedule's input plan (it carries `schema` and no `makespanMinutes`), whose `services` are only the allowed ones; the fix names `parallelism_cli.py schedule --plan <file>` and passing its output instead |
| `EMPTY_SMOKE_SHARD` (a warning, never a refusal) | `smoke record` (its `warnings`), `readiness` (its `warnings`), `preflight` (`local-rehearsal` and `account` rows read `warn`) | the smoke's `shard.json` is complete but records no work: a `runs.jsonl` beside it holding no record, or a `runs` summary of `0`, `[]`, `{}` or one whose `units`/`runs`/`count`/`result` counts are all `0` (`shard_io.recorded_work`, positive evidence only: a stamp with no `runs` and no `runs.jsonl` is not flagged). The smoke still passes, so `readiness` stays `true`; the `smokeResult` event carries `work: "none"` and `workEvidence`, and the fix is a smoke that runs at least one unit |
| `BARE_WORKER_ID` | `preflight` (an `account` row), `submit`, `reconcile`, `readiness`, `smoke record`; the implementation engine's `gate` and `launch-plan` | `--worker` names a bare team owner (`carlos`) on a backend whose worker id for that owner differs (`colab:carlos`, from the adapter's optional `canonical_worker` hook); every command refuses it with the same message naming the id to pass, so no record is written under one form and checked under the other. A backend without the hook (Kaggle, whose worker ids are account names) takes `--worker` as given |
| `CARRY_WORKER_MISMATCH` | campaign `submit` (a job declaring `--carry-path`) | a continuation unit's earlier output was produced on another worker than the one it is placed on; an earlier output carries only within its own account. The message names that worker and `--no-carry`; checked for every slot before the first submission, so nothing is sent |

## Before the first rehearsal

Run `preflight` on every generated job before the operator is asked to
authorize its first rehearsal, and again after any re-pin. It never submits;
it reaches a service only through the existing read-only probes (the
anonymous reachability probe `generate-job` already runs, the adapter's own
interpreter and account probes). A `--repo-credential` token is read only
through the generator's single read site, inside that probe, exactly as
`generate-job` reads it; preflight itself opens no credential file.

```
python3 scripts/remote_cli.py preflight --target <repo> \
    --entrypoint <repo>/tools/<service>/<job-name>/runner.ipynb \
    [--worker <id>]... [--expect-accelerator <name|sm_*>] \
    [--timing <Results/timing.json>] [--candidate <host>:<owner>/<machine>] \
    [--stage poc|full] [--units N] [--unit <id>]... [--deadline-block smoke|run] \
    [--local-smoke-kwargs '<json>'] [--local-timeout SECONDS] \
    [--skip-rehearsal] [--keep-rehearsal <new dir>] [--interpreter <python>] \
    [--repo-credential <token file>] [--workspace <workspace>]
```

`--entrypoint` is repeatable: given more than one (the command
`generate-jobs` prints), it prints `{jobs: [one report per job], summary}`
with the summed counts and one `ok`; given one, the report below, unchanged.
`--workspace` names the workspace whose env interpreter, dataset registry,
team registry and account credentials are checked (default: the workspace
this skill is installed in), so a CLI run from another checkout checks the
accounts that workspace actually holds.

It prints one JSON object: `checks`, one row per check as
`{check, status, evidence, fix}` (`status` is `pass`, `warn` or `fail`; an
`account` row also carries `worker`, the rehearsal row `details` with its
duration), and `summary` with the counts and `ok`. It exits 0 only when no
row fails. Run it under the workspace env interpreter, the one `submit` uses.

| Check | Fails (or warns) when | Fix it names |
| --- | --- | --- |
| `pin` | the job's clone paths moved since its pin (`staleness` not `fresh`) | commit, then `generate-job --regenerate` |
| `diagrams` | an approval (`AGREED.md`, `Experimental_AGREED.md`) owes an experiment diagram that is not `validated`; `submit` would refuse `DIAGRAM_NOT_VALIDATED` | the dashboard's "Validar diagrama", or `diagram_cli.py validate` on the operator's explicit approval in the chat |
| `interpreter` | the service's driver is not usable under the interpreter running this command | the workspace env interpreter, `<workspace>/.micromamba/envs/papersmith/bin/python`, when it exists |
| `code-reachability` | the job carries no code bundle and the runner could not clone the pin anonymously (nor with `--repo-credential` on a service that carries one) | `--repo-credential` on a carrier; `generate-job --code-bundle --regenerate` on a service that ships bundles |
| `inputs` | warns: a service that attaches inputs, a job declaring no `--input-dataset`, and a workspace `datasets/registry.json` naming a remote source | `generate-job --dataset <slug> --regenerate`, or `--input-dataset <owner>/<slug>` |
| `local-rehearsal` | the job's smoke, run locally under runner conditions, raises, overruns `--local-timeout`, leaves no `shard.json`, or leaves one missing a `requiredEvidence` path | the target's smoke stamps (`remote_stamp.write_shard`, `@remote_stamp.stamped`); `--local-smoke-kwargs` for a cheaper local scale |
| `account` | fails when the worker's account does not authenticate or is not signed in; warns when it has no passing rehearsal of its own at this pin | validate or sign in the account; `submit --smoke --worker <id>` once authorized |
| `accelerator` | fails when the machine the job will request is not the one `--expect-accelerator` names, or lacks the job's declared architecture; warns when it is the service default and no expectation was given, saying the GPU is a default, not a measured choice; passes a CPU-only job (`--accelerator-kind cpu`) and says so | compare candidates with `remote-parallelism plan`, then regenerate with `--accelerator-kind cpu` or `--accelerator-kind`/`--accelerator-architecture`, or confirm with `--expect-accelerator` |
| `deadline-rehearsal` | present only for a job that declares carry paths or whose unit or whole-session estimate exceeds the usable session. Fails when the job's smoke (or `--deadline-block run`), run locally under a deadline that has already arrived, overruns `--local-timeout`, raises, leaves no `partial.json`, leaves one whose ids are not among the `--unit` ids, leaves it inside a carry path, leaves none of its declared carry paths, or when the second session, handed only the remaining ids with those paths restored, does not finish them; warns when skipped (`--skip-rehearsal`, no `--unit`, or a failed local rehearsal) | read `FORGE_SESSION_DEADLINE` before each unit, epoch or trial, checkpoint into a carry path, write `partial.json` with the `FORGE_RUN_UNITS` ids and exit 0; `--unit <id>` per unit |
| `session-fit` | fails when one unit's upper-bound estimate (the timing record's measurements on this service; on a schema 2 record, the `--candidate` named, or else the slowest candidate of this service on the job's own kind of machine, CPU-only or accelerator, at its fastest measured setting) exceeds the usable session (`remote-parallelism`'s 80% margin) and the job declares no carry paths, or declares them and the deadline rehearsal failed; warns when the deadline rehearsal was skipped (quoting why), when it ran but never stopped early (quoting its evidence), and when unmeasured. Declared carry paths alone never pass a unit that spans sessions | more units, or `generate-job --carry-path` and a passing deadline rehearsal |

The local rehearsal materializes the job's code with the runner's own
functions in a fresh scratch directory outside the target: unpacked from
`code-bundle.tar.gz` when the job carries one (so only `.git/HEAD`, never git
history), sparse-cloned at the pin from the target otherwise. It runs the
smoke block through the runner's own `invoke()` with `mode` `smoke`, under the
target's `.venv` interpreter (`--interpreter` overrides it). The child
inherits only `PATH`, `HOME`, `LANG`, `LC_ALL`, `TMPDIR` and `SYSTEMROOT`
(those set here), and gets the clone's `src` on `PYTHONPATH`,
`FORGE_CLONE_ROOT`, `FORGE_CLONE_COMMIT` and what `invoke()` exports itself
(`FORGE_RUN_MODE`, `FORGE_INPUT_DATASETS` with every declared input
unattached, `FORGE_SESSION_DEADLINE`). The `shard.json` it leaves is judged by
the same `shard_io.completeness()` `smoke record` uses. The scratch directory
is removed afterwards, passing or failing, and an unexpected error during the
rehearsal is a `fail` row carrying the error, never a traceback.
`--keep-rehearsal <new dir>` keeps the scratch directory there to read; the
path must not exist yet and must lie outside the target, and either refusal
happens before anything is written.

**The deadline rehearsal** (`deadline_rehearse()` in
`scripts/local_rehearsal.py`) proves, before any remote hour, that a chain of
sessions resumes. It runs in its own scratch directory outside the target
(`<--keep-rehearsal>/deadline/` when kept), with the same runner functions,
interpreter and environment as the local rehearsal, two sessions in a row:

1. Session 1 gets the `--unit` ids as `FORGE_RUN_UNITS` and a session limit
   whose `FORGE_SESSION_DEADLINE`, by the runner's own formula, arrives one
   second after the runner starts. It must exit 0, leave a `partial.json`
   (`{"remaining": [<unit id strings>]}`, read by `shard_io.partial_marker`
   exactly as `remaining` reads it) whose ids are among the `--unit` ids and
   which lies outside every carry path, and leave at least one declared
   carry path where `restore_carry()` looks (`clone/<product>/<path>` or
   `<path>`).
2. Session 2 gets only the remaining ids, a `carry` row whose mount is
   session 1's directory (restored by the runner's own `restore_carry()`),
   and the service's own limit; it must exit 0 and leave no `partial.json`.

Each session has `--local-timeout` seconds. The rehearsal needs the unit ids
the job's `submit --unit` will send, because a marker's ids must equal the
submitted unit strings: `remaining` and the carry evidence intersect them
with each `submitted` event's `units`, and a `submit` without `--unit`
records no share at all, so a run cut at its limit is never listed as
remaining. `FORGE_RUN_MODE` is set only for a smoke (`run_config["mode"]`),
so a target must write `partial.json` whatever that variable says.

The rehearsal is not a sandbox. It runs the target's smoke on this machine
with the real `HOME`, so a smoke that downloads reaches the network and
writes its caches (under `HOME`) exactly as it would anywhere else; what it
withholds is the workspace, not the network.

Every rule below was learned from a remote round that a local check would
have saved:

1. Validate every approved experiment diagram before generating the jobs:
   `submit --smoke` refuses `DIAGRAM_NOT_VALIDATED` only at launch.
2. Run `remote_cli` under the workspace env interpreter. A system interpreter
   without the pinned service driver refuses at `submit`, and the driver's
   refusal names that interpreter (never a `pip install --user` into
   whichever one ran it).
3. A private repository needs a way in: a repository credential on a service
   that carries one, the code bundle on a service that ships bundles. A
   bundled worker has only `.git/HEAD`.
4. A job on a service whose non-interactive sessions cannot download a dataset
   declares every public dataset it reads with `--input-dataset`; the target
   still downloads when `FORGE_INPUT_DATASETS` maps it to null.
5. The smoke writes `shard.json` into its working directory carrying every
   `--smoke-required-evidence` path, including a smoke that only measures
   timing.
6. Read the commit with `git rev-parse HEAD`, falling back to
   `FORGE_CLONE_COMMIT` when git cannot answer (a code-bundle worker); the
   scaffold's `remote_stamp.py` does.
7. Register each person's own account and take its credential in before any
   rehearsal; every account needs its own rehearsal at the current pin.
8. Name the accelerator the plan expects (`--expect-accelerator`) and generate
   with `--accelerator-*` when it is not the service default, or with
   `--accelerator-kind cpu` when `remote-parallelism plan` recommends a
   CPU-only session; the service's GPU default is never the measured choice.
9. The workspace's `datasets/` folder is not in the target: a remote run
   reaches its data through a declared input or a download the target checks
   by sha256, never through a workspace path. `generate-job --dataset <slug>`
   declares it from the registry and records the preparation's sha256 values
   (`FORGE_DATASET_CHECKS`).
10. Several remote steps: `generate-jobs` writes every job in one call (code
    bundle, requirements, carry paths and inputs derived; per-step smoke
    kwargs, carry paths and inputs, and `--skip` for a finished job), then
    run the one `preflight` it prints.
11. Every fix after a rehearsal moves the pin, which means regenerated jobs and
    re-minted consent tokens: fix what `preflight` reports first.
12. A run longer than one session rehearses its deadline here first:
    `preflight --unit <id> ...` with the job's own unit ids. A target that
    ignores `FORGE_SESSION_DEADLINE`, writes no `partial.json`, writes ids that
    are not its units, or checkpoints outside its carry paths loses the
    session's hours remotely and is caught here in seconds.

## Smoke — a readiness gate, evidence-derived

A smoke run is a rehearsal, not a submission whose result feeds any report.

| Smoke subcommand | What it records |
| --- | --- |
| `record` | a `smokeResult` event: pass/fail derived from `shard_io.completeness()`, never a human assertion |

**A distinct file, not a fourth ledger `kind`.**
`<target>/<product>/.remote-execution/smoke.jsonl` lives beside
`ledger.jsonl`, appended through the exact same `ledger.append()` — but a
different FILE, load-bearing not stylistic. A fourth `kind` inside
`ledger.jsonl` was rejected: `fold()` indexes `latest[entrypoint]`, so a
smoke submission recorded there would become that entrypoint's latest
`submitted` event and silently reclassify a real, still-pending full run
as superseded. `fold()` never reads `smoke.jsonl`, so that is structurally
impossible. `smoke.jsonl` carries two kinds with no such conflict, since
nothing folds it that way: the ordinary `submitted` event a smoke
SUBMISSION writes, and a `smokeResult` event `smoke record` writes.

**`submit --smoke` stays explicit and human-invoked.** It sets
`run_config["mode"] = "smoke"` on the `Job` — opaque to `packer.py`/
`ledger.py` like every other `run_config` key — and routes the resulting
`submitted` event to `smoke.jsonl` instead of `ledger.jsonl`.
`assets/runner_invoke.py`'s `select_block()` already branches on that mode
to pick the declared `run.smoke` block over the normal `run` block.

**The verdict is not a human assertion.** `remote_cli.py smoke record
--job-dir <dir> --from-artifact <path> --worker <worker>` reads the
artifact (a fetched `shard.json`) and passes iff
`shard_io.completeness(stamp, required)` — the SAME predicate T10's
`merge()` uses — reports it complete. Smoke pass ≡ *the evidence stamp is
complete, at this commit, on this worker*. The `required` list reaches
`smoke record` WITHOUT this forge naming a field of its own: it travels
through `run-config.json`'s `run.smoke.requiredEvidence`, declared by the
TARGET at `generate-job` time via the repeatable
`--smoke-required-evidence` flag — carried, never interpreted, the same
way `run.module`/`clonePaths` already are (confirmed by
`test_remote_cli_source_names_no_evidence_field_of_its_own`). Declaring
that list without a smoke block is refused at generation time. `smoke
record` routes through `jobfolder.read()`, and — unlike
`_job_folder_staleness()` — does NOT swallow a `JobFolderError`: this
command has no legacy-shape fallback to fall through to.

**The smoke writes the stamp; nothing else does.** The runner never
writes `shard.json`: the target's smoke does, into its own working
directory, which is the folder `fetch --smoke` returns. A callable smoke
runs with `FORGE_RUN_MODE` set (the runner exports it around the call),
so writing the stamp only when that variable is present keeps local runs
clean. Put in it what proves the rehearsal ran the code you think on the
hardware you think — typically the commit (`git rev-parse HEAD` of the
clone), a digest of the sources, and the device kind and name — and
declare those paths with `--smoke-required-evidence`. `generate-job`
reports a `warnings` entry when a smoke block declares none, because
`completeness(stamp, [])` passes on any JSON at all. `smoke record
--from-artifact` takes either the `shard.json` itself or the fetched
rehearsal folder, and a folder with no stamp is refused with what the
smoke must write. The kit's `remote_stamp.write_shard` also writes a
top-level `runtime` block (the host label, hardware model, library versions
and thread settings, the same shape as `bootstrap.json`'s
`environment.runtime`), beside `mode`, `evidence`, `environment` and `runs`,
which are unchanged; being a key of its own, it never makes shards disagree
on a declared `environment` field. `identicalAcrossShards` compares
top-level stamp keys, so declaring `runtime` there refuses a merge whose
shards differ in any part of that block (host, hardware, libraries or
threads). Without that declaration, `verify --shards` still flags a merge
whose shards differ in `runtime.host` or `runtime.threads`: a non-blocking
`distribution.runtimeWarnings` entry `{kind: "cross-host" |
"thread-settings", shards, values}` (`shard_io.runtime_warnings`) that
changes neither `status` nor `shardsDisagree`, present only when shards
differ; shards with no `runtime` block are skipped.

**Readiness, and no clock.** `remote_cli.py readiness --job-dir <dir>
--worker <worker>` reports whether a job is ready for its full submission
on that worker — issues no submission, offers no menu, the same
"reports and resolves nothing" discipline `status` already holds
structurally (no `adapter` parameter in either signature). It binds three
facts on the LATEST `smokeResult` record for this job ON THIS WORKER
(append order, last line wins): `result == "pass"`, `commit` equal to the
job's CURRENT pinned commit, `worker` equal to the worker asked about.
Readiness is per worker: a later rehearsal on another account never
revokes this one's, so several accounts can be ready for one campaign at
once — which campaign `submit` requires (`CAMPAIGN_WORKERS_NOT_READY`).
`latest_smoke_event(path, job)` without a worker still returns the job's
latest record on any worker. Nothing here
reads a timestamp — a record's usefulness expires the moment the job
re-pins to a different commit or the worker changes, never after elapsed
time.

`probe` states the fact and submits nothing — `readiness` still reports
only and still issues nothing: its own signature takes no `adapter`
parameter, exactly as before. What changed (design §4,
`the-position-nobody-holds`): a non-rehearsal `submit` now READS this same
three-fact bind — through `gate`'s own recorded transition, never through
`readiness` directly — so a job whose `smokeReady` is not `True` cannot be
gated, and an ungated job cannot be submitted at full scale. `piloted` (a
`proposal-implementation` concept) remains untouched and still implies
nothing.

This is narrower than it may first read, and the distinction is
load-bearing: `probe`'s own ECHO of `smokeReady` still gates nothing —
that row above is unedited, and reading it is still purely informational.
What now gates is `readiness`'s underlying THREE-FACT MEASUREMENT, reached
only through a separately-recorded `gate` transition — permitting the
rehearsal to unlock authorization is not the same as branching on the
reported fact itself.

Section reference: `references/ledger-format.md`. Read it before reading, appending to or explaining the ledger: why it appends, why an append can be trusted, and its event kinds.

Section reference: `references/environment.md`. Read it before installing or checking the interpreter, the Kaggle driver's dependency, the Colab CLI and its sign-in, team accounts, a CPU-only job or a private repository's credential or code bundle.

## The session-chain rule

Every service stops a session after a continuous run time it publishes, and
some also reclaim a session they judge idle. Whatever the session had not
written out by then is lost, together with the hours it cost. A run longer
than one session is therefore planned, checked and executed as a chain of
sessions that checkpoint and resume. The rule, for every agent that plans,
builds or launches a remote run:

1. **Estimate against the session margin.** Compare the stage's upper-bound
   estimate (`remote-parallelism` `estimate` and `plan` over
   `Results/timing.json`) with 80% of the account's session limit, per unit
   and for the whole session. A unit (a fold, a seed, a trial batch) that
   fits is one session. One that does not is split along the declared axis
   (never by arm) or declared resumable and planned as a chain of sessions
   on the same account, each paying the setup again (`plan --resumable
   --checkpoint-minutes`, `"resumable": true` in a `schedule` plan). Never
   plan a unit that only finishes if the session is never interrupted.
2. **Checkpoint every epoch or trial** into a path the job declares with
   `generate-job --carry-path`, relative to the product folder; under the
   runner the target writes it at `clone/<product>/<path>` below
   `FORGE_CLONE_ROOT`.
3. **Stop at the deadline.** Read `FORGE_SESSION_DEADLINE` (epoch seconds)
   before starting each unit, epoch or trial; when the next one may not
   finish before it, write the checkpoint and the results so far, write
   `partial.json` in the working directory as `{"remaining": [<unit ids>]}`
   naming the units it did not finish, and exit 0. The ids are strings equal
   to the units it was sent, read from `FORGE_RUN_UNITS`: `remaining` and
   the carry evidence intersect them with the submitted share, so any other
   id is dropped. A `partial.json` without that list means none of the
   share's units is finished. Write the marker whatever `FORGE_RUN_MODE`
   says: the runner sets that variable only for a smoke.
4. **Send a chain as a campaign**, `submit --unit <id>` per unit. A plain
   `submit` records no share, so a session cut at its limit is never listed
   as remaining; `submit` reports `carry: no-share` and a `carryWarning`.
5. **Rehearse the deadline before the first remote rehearsal.** `preflight
   --unit <id> ...` runs the `deadline-rehearsal` row (see "Before the first rehearsal"):
   locally, under a deadline that has already arrived, the job must stop with
   a valid `partial.json` and its carry paths, and a second session handed
   only the remaining ids, with those paths restored, must finish them.
   `session-fit` fails when it fails and warns when it was skipped; declared
   carry paths alone never pass a unit that spans sessions.
6. **Fetch promptly, then resubmit only the remaining units.** Fetch as soon
   as a run is terminal, and periodically during a long one, so a reclaimed
   session still leaves its last snapshot on this side. `remaining` names the
   units left; pass its list unchanged to `distribute` and then `submit`,
   which carries the declared paths to the continuation on the same account
   (`carry: attached`, `carry: uploaded`, or `carry: unsupported`; see
   below).
7. **Count quota weeks.** An account whose assigned hours exceed its weekly
   quota waits for the reset: `remote-parallelism` `schedule` and `plan` put
   the wait in the makespan and report `quotaWeeks`, and a chain waits on its
   own account rather than moving to one that cannot read its checkpoints.

Section reference: `references/sessions.md`. Read it before running a session chain: declared limits, the deadline, honest states, remaining units and carry-over.

Section reference: `references/generate-jobs.md`. Read it before `generate-jobs`, which generates every remote step's job folder in one call.

Section reference: `references/job-inputs.md`. Read it before declaring a job's dataset inputs (`--input-dataset`, `--dataset`).

## Ledger data location

Code is forge-owned and lives here, inside the skill. Data is target-owned:
`<target>/<Name>/.remote-execution/ledger.jsonl`, inside the target's own git
checkout, alongside the repository whose submissions it records.

## Smoke data location

`<target>/<product>/.remote-execution/smoke.jsonl` — the SAME directory
`ledger.jsonl` lives in, product-scoped exactly like it, but a distinct
file (see "Smoke" above for why that separation is load-bearing, not
stylistic).

## Kept partial results location

`<target>/<Name>/.remote-execution/partial/<submissionId>/<UTC stamp>/` --
what `fetch` brought back from a run without a complete result, one
directory per fetch. Outside `Results/shards/` for the same reason as
quarantine below.

## What a fetch leaves out

A job clones its product into `clone/`, and the product's code downloads its
dataset into the clone's `.cache/`. Fetch skips every file under a `.cache`,
`__pycache__`, `.venv` or `.git` directory of `clone/`, on Kaggle (the driver
never requests them) and on Colab (the executor's `files.json` never lists
them, and the adapter skips them when an older executor did). Bringing them
back kept one copy of the dataset per run on the operator's disk: one
workspace held 23 copies of a 306 MB cache, about 13 GB. Nothing local reads
them: the gate reads `bootstrap.json`, a continuation reads `partial.json`,
`runs.jsonl` and its declared carry paths, and the dashboard reads the ledgers.
A carry path inside one of those directories would never come back, so
`generate-job` and `submit` refuse it.

`python skills/remote-execution/scripts/remote_cli.py prune-caches --product
<dir>` lists what older fetches left there, with the bytes they hold, and
`--apply` removes it, reporting `removed`, `failed` and the bytes `freed`; it
exits 1 when a directory could not be removed and 2 when `--product` is not a
directory. Symlinks are neither followed nor removed.

## Quarantine location

`<target>/<Name>/.remote-execution/quarantine/<submissionId>/` — a
`fromStaleSubmission` result's fetch destination, structurally outside
`Results/shards/`. This is what makes the non-merging structural rather than
procedural: the tree a shard reader enumerates never contains this path, so
there is nothing a filter could forget to apply.
