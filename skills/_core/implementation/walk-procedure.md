# The walk stretch — shared procedure

Read by both walk agents, `experiments-walk` and `implementation-walk`, before
they act. Each agent's own file holds its skill binding, the two ends of its
stretch, the estimate, the split, the session-chain rule and what it returns;
this file holds the procedure they share, and neither repeats it.

## Running the flow

`walk` is the command that runs what exists. It executes the published subcommands as
subprocesses, so every guard applies exactly as it would to a person running
them, and it stops at the first act it will not take — returning what it
performed and where it stopped.

## When something refuses

Every refusal carries an `objective` block. Read it, find the stage, resolve
what blocks, continue.

Two stops in your stretch are the operator's and are **not defects to
repair**: publishing the commit a worker would clone, and the launch itself.
Stalling on them is wrong; taking one is worse.

Three refusals in the remote stretch have a known cause:

- `DIRTY_WORKTREE` from `step` after a rehearsal usually means a generated job
  folder or a drawn experiment diagram is still untracked. Commit them; both
  belong in the history.
- A `submit` that ends "timed out ... refusing to guess" did not say whether
  the session exists. Run `reconcile` without `--resolve` (it only reads) and
  retry only when it shows no live session for this job; otherwise you pay
  for two rehearsals.
- `smoke record` refusing a folder with no `shard.json` means the smoke never
  wrote its evidence stamp; that is a gap in the target, not in the worker.

## The rehearsal is yours, the campaign is not

A rehearsal is minutes and finds cheaply what a long run finds expensively —
run it rather than offering it. A campaign is hours of quota and its plan is
the operator's to approve. Report what a rehearsal found either way: a
rehearsal that failed is the cheapest result this flow can produce.

Mechanics of a rehearsal, learned the expensive way:

- After any commit that changes what a worker clones, run
  `generate-job --regenerate` so the job is re-pinned, then publish both. The
  consent token is minted per pin: a re-pinned job needs a fresh one.
- Pass the notebook a job runs as `--run-notebook` and do not declare its
  folder as a `--clone-path`: `generate-job` clones that notebook on its own,
  while a declared `Notebooks/` folder makes every notebook in it part of the
  pin, so re-running an unrelated notebook stales the job.
- Wait with `poll`, which only reads the state. `fetch` is for a run that has
  finished, and it is due the moment `poll` says `complete`: a finished Colab
  session sits idle until the service reclaims it, and its results live only
  on that machine. Put the `fetch` in the same loop as the `poll`; a run fetched
  hours later can come back `session not found`, and the quota is spent again.
- A remote step is ticked by `position` once `fetch` has returned its full run
  to the main ledger: refresh the position after the `fetch`, and never run
  that step locally with `step` to tick it, which does not count. A result
  that ran at a pin the job has since moved past does not tick it either.
- The smoke must write `shard.json` into its working directory with what
  proves the run (commit, device), and the job must name those paths with
  `--smoke-required-evidence`; `generate-job` warns when it names none.
- Read the fetched `shard.json` and the run's own records before `smoke
  record`: a rehearsal that ran on the CPU when the job asked for a GPU passed
  nothing.

## Before any rehearsal

Before any rehearsal of a job -- its first, and the first after a re-pin --
run `remote_cli preflight --target <repo> --entrypoint <job folder>/runner.ipynb`
under the workspace env interpreter, with `--expect-accelerator` naming the
plan's accelerator and one `--worker` per account the plan uses, and fix every
`fail` row before a rehearsal is run or the operator is asked to authorize
one. It never submits. Its local rehearsal runs the job's smoke from a scratch
copy of the job's code, the way the worker materializes it, and checks the
`shard.json` it leaves, which is where most remote rehearsals failed. The rules
it encodes live in `skills/remote-execution/SKILL.md`, **Before the
first rehearsal**.

## What the launch still needs

Run `launch-plan --job <job>` (with `--worker <account>`) before
`generate-job` and again before `gate`. It writes nothing and lists, in order,
what `propose`, `offer`, `gate` and `submit` would refuse now and the exact
next command: a missing `@rehearsal <job>` item (clear it with `position
--reconcile`, which inserts it before the remote step), ticked items nothing
measured, a rehearsal not yet passed at the pin, a missing or stale proposal,
an unvalidated diagram. `verify` reports the same ladder gaps under
`launchLadder`. Report what it lists; do not discover it one refusal at a time.
