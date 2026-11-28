## Sessions, checkpoints and resume

How each part of the session-chain rule above is carried out.

**Declared limits.** Each adapter declares its service's limit through
`Adapter.session_limit_seconds(machine_shape=None)` -- a classmethod, not a
seventh abstract operation, whose default is `None` (unknown). Kaggle:
`KAGGLE_SESSION_LIMIT_SECONDS`, 12 h for a GPU session. Colab:
`COLAB_PRO_SESSION_LIMIT_SECONDS`, 24 h for a Pro session, with idle reclaim
possibly much earlier. Both are the services' published limits at the time
of writing and must be re-checked against their documentation before a plan
leans on them.

**The deadline.** For a job folder, `submit` copies the declared limit into
the job's `run_config["sessionLimitSeconds"]` (nothing at all when the
adapter declares none, so such a job is unchanged), and the runner
(`assets/runner_invoke.py`) exports, to a callable and to a notebook kernel
alike,

    FORGE_SESSION_DEADLINE = session start + limit - max(10% of limit, 30 min)

in epoch seconds (`SESSION_MARGIN_FRACTION`, `SESSION_MARGIN_MIN_SECONDS`).
The margin covers the setup before the runner's cell, the checkpoint write
and the upload of the outputs. A target uses it like this:

```python
import json, os, time
from pathlib import Path

deadline = float(os.environ.get("FORGE_SESSION_DEADLINE", "inf"))
for index, unit in enumerate(units_to_run):    # skip the ones already done
    if time.time() + estimated_seconds(unit) > deadline:
        save_checkpoint()                      # what a new session resumes from
        unfinished = units_to_run[index:]      # this unit and every one after it
        Path("partial.json").write_text(json.dumps({"remaining": unfinished}))
        break                                  # exit 0: the outputs still come back
    run_and_record(unit)                       # one runs.jsonl record per unit
```

**Honest states.** A fetch that comes back without a complete result never
records `returned`. Its bytes are moved out of `.partial/` into
`<target>/<Name>/.remote-execution/partial/<submissionId>/<UTC stamp>/` --
kept, never overwritten, never deleted, and never offered a results path.
The run's own state (`poll`) decides the rest: `failed` (a Kaggle `ERROR`,
which includes a session that hit its limit) or `unknown` (a session the
service no longer reports, as after a reclaim) appends an `errored` event
naming the kept path (`artifactPath`, `runState`); a run still going appends
nothing, and the ledger stays `pending`. When the backend cannot reach the
run at all and an earlier fetch kept a snapshot, the snapshot is what gets
recorded. Kaggle's `fetch` reads the session status before the output
listing and reports `complete=False` for anything but `COMPLETE`. The
ordinary incomplete path therefore never leaves a `.partial/` behind; one
left by a killed fetch still refuses, naming the command that clears it.

**Remaining units.** Every campaign `submitted` event records its share
(`units`). `remaining --target <t> --entrypoint <e> --unit <u> ...` pairs
each submission with the terminal event that settled it, in append order
(so an id the service reused for a later resubmission never erases what an
earlier one returned), and counts a unit complete when a submission at the
current source digest carrying it was `returned` -- with two exceptions. A
result `fetch` sent to `.remote-execution/quarantine/` (a
`fromStaleSubmission` verdict) completes nothing. A returned result holding
a `partial.json` (the run stopped early and exited 0) completes only the
units of its share that the marker's `remaining` list does not name; a
marker without that list, or one that does not parse, completes none. With
`--unit-field <dotted.path>` -- the field of the target's `runs.jsonl`
records that names a unit -- the per-unit records inside a kept partial
result, or inside a returned one with a `partial.json`, count too: a unit
with its own record is complete even when a marker lists it. A returned
result whose recorded `artifactPath` is no longer a directory on disk
completes nothing: its units are reported as `unknown` and stay in
`remaining`, and `refetch` names, per submission, the exact `remote_cli
fetch ... --dest <artifactPath> --backend <service>` that brings it back
(run it before resending them, or you pay for those hours again); it is
never continuation evidence either. Units of a submission still unsettled are reported as
`inFlight` and are not resent. `remaining` keeps the declared order, which is
the order the consent token binds, so its list goes to `distribute` and
`submit` unchanged (`unitArgs` spells it as `--unit` flags).

**Carry-over, automatic for declared paths.** A job declares what a
continuation needs with `generate-job --carry-path <path>` (repeatable;
relative to the product folder, e.g. `Results/e1/runs`,
`Results/checkpoints`, `hpo/studies`), recorded as `carryPaths` in
`run-config.json`. A job that declares none behaves exactly as before. For
one that does, a campaign `submit` finds, for each unit it sends, the
earlier submission of the same entrypoint that left it to be continued --
the evidence `remaining` reads: a settled submission at the current source
digest whose returned result holds a `partial.json` listing it (or listing
nothing), or whose `errored` event names bytes kept under
`.remote-execution/partial/`. Then:

1. **Same account only.** `distribute` (and `submit`, which distributes the
   same way) places such a unit on the worker that produced its earlier
   output when that worker is in the pool; when every place of that worker
   is taken the unit joins one of its slots' queues. A unit whose worker
   is not in the pool refuses `CARRY_WORKER_MISMATCH`, naming that worker;
   `submit --no-carry` starts it fresh instead (`carry: fresh`). Carrying a
   private kernel's output across two accounts was never verified.
2. **Automatic attach.** The share's job gets `run_config["carry"]`, one
   `{"submissionId", "ref", "mount"}` row per earlier submission, from the
   adapter's optional `carry_source(submission_id)` (not a seventh abstract
   operation). Kaggle answers the submission id itself as the kernel ref
   and adds it to the pushed `kernel-metadata.json`'s `kernel_sources`, so
   the earlier kernel's output is mounted at
   `/kaggle/input/notebooks/<owner>/<slug>/` (verified on a live account on
   2026-10-27). The `submitted` event records `carriedFrom`, and the
   submission's row in `submit`'s output reports `carry: attached` with the
   same `carriedFrom`.
3. **Restore before the entrypoint.** The runner (`restore_carry()` in
   `assets/runner_invoke.py`) copies each declared carry path from each
   mount back to where the earlier session wrote it, before the callable or
   notebook starts, so the target resumes from the checkpoints already on
   disk with no code of its own. A mount mirrors the earlier session's
   working directory (the folder whose files come back), and a declared
   path is looked up there in two layouts, each restored in place: the
   product layout `clone/<product>/<path>`, which is where a target that
   binds its root to `FORGE_CLONE_ROOT` (`<cwd>/clone`) writes its product
   folder, restored to `<cwd>/clone/<product>/<path>`; and the working
   layout `<path>`, where a job writing relative to its working directory
   (every job before the product layout) left it, restored
   into the working directory. Both are restored when both exist; nothing is moved between
   them, nothing outside a declared path is copied, and the mount is only
   read. `<product>` is `run-config.json`'s `product`, joined only when it
   is one folder name. A symbolic link in the mount is never followed: a
   declared path that is one, or sits under one, is skipped (`[carry]
   skipped carry path <path> from <ref>: <link> is a symbolic link in the
   mount; it is never followed`), and a link inside a carried tree is not
   copied. A file is written only where its resolved destination stays
   inside the working directory, so a link already in the clone never
   carries a write out of it (`its destination resolves outside the working
   directory`). Each restore is one `[carry] restored <path> from
   <ref> into <where>` line in the run log. The runner then exports the
   present mounts as `FORGE_CARRY_IN` (joined with `os.pathsep`). A missing
   mount or path is one `[carry]` line in the run log, and the unit starts
   fresh; it is never fatal.
4. **Services without kernel inputs upload the fetched output.** A backend
   whose jobs cannot mount another job's output, but which can put local
   files into the session it starts, declares the optional class attribute
   `CARRY_UPLOAD` (not a seventh operation). Colab does: its CLI's `upload`
   writes one local file into a running session (a contents-API `PUT`; the
   parent directory must exist). For such a backend the share's job gets
   one `{"submissionId", "ref", "upload"}` row per earlier submission,
   `upload` naming the local directory `fetch` left (the returned result
   holding the `partial.json`, or the kept bytes under
   `.remote-execution/partial/`); the row reports `carry: uploaded` and
   `carriedFrom` as above, and the ledger never records the local path.
   Before the launch, the Colab adapter creates
   `<root>/<session>.carry/<k>/` (beside the session directory, so the
   manifest never fetches carried inputs back), uploads every regular file
   under a declared carry path in either layout (`clone/<product>/<path>`
   and `<path>`) and nothing else -- a declared path the runner would
   refuse (empty, `.`, absolute, `..`) is skipped, so no row uploads the
   whole fetched output -- and hands the runner the same row with
   `mount` in place of `upload`, which `restore_carry()` reads as above. A
   source that is not a directory refuses before any CLI call; a failed
   upload stops the session before the launch. A backend that can neither
   mount nor upload reports `carry: unsupported` and carries nothing;
   upload the checkpoint into the new session yourself.

A single send (no `--unit`) and the legacy shape carry nothing. A single
send of a job that declares carry paths is still sent, but its output
reports `carry: no-share` and a `carryWarning`: it records no share, so if
its session is cut at the limit `remaining` lists none of its units and no
continuation carries its checkpoints. Send a chain as `submit --unit <id>`.

**No push replaces an output a continuation reads.** `submit` hands every
job of a job declaring carry paths -- every share of a campaign, a single
send, a rehearsal -- `run_config["carryProtected"]`: the ref of every
submission whose output a unit still waits to continue from, read from the
main ledger whether or not this invocation sends that unit. Kaggle never
pushes to a protected ref, nor to one the job itself carries from: the push
goes to the first alternate kernel not protected, deterministically
`<slug>-carry`, then `<slug>-carry-2`, ... (`CARRY_ALTERNATE_SUFFIX`,
`kernel_ref()` in `adapters/kaggle.py`). So a fresh share never overwrites
the kernel another share of its campaign mounts, two continuations never
push each other's source, a later fresh-only campaign leaves a pending
continuation's source intact, and a kernel never names itself in
`kernel_sources` (never verified live). A carry path that names the product
folder itself (`.`) is refused like one that escapes it.

**No push replaces a kernel still running.** The protected set also holds
the ref of every submission of the same entrypoint that is still in flight
(submitted, never settled) in the main ledger -- and in `smoke.jsonl` for a
rehearsal -- at any source digest, for every job folder, including one that
declares no carry paths. A second campaign started while the first still
runs therefore goes to `<slug>-carry` (or the next free alternate) instead
of re-pushing the running kernel. When nothing is in flight and nothing is
pending, no `carryProtected` key is written and the job is byte-identical
to before; when something is, that key is the only addition. The legacy
shape (no job folder) is unchanged.
