### Every refusal declares how it is cleared

The write-verb table's `Refuses on` column enumerates codes. A code is not an exit: a live
session hit `POSITION_DISAGREES`, the engine printed the code and a sentence,
and the agent driving the CLI composed the next question itself — "Do you want
me to do that now?". That is the failure this section exists to make
impossible. **The engine publishes what happens next. The agent never composes
it.**

One hundred and thirty-three distinct codes are reachable from the ten gating
commands — `apply`, `admit`, `gate`, `offer`, `close`, `step`, `settle`,
`materialize`, `position`, `agree` (`GATING_COMMANDS`). **Reachable from, not
raised inside**, and the difference cost a live session: the roster was first
built from a walk over the `cmd_*` bodies alone, which cannot see a refusal a
command reaches through a helper, so forty-two codes — `DIRTY_WORKTREE` among
them — were never classified and reached users bare. The suite derives the set
by following calls out of those bodies and out of `implementation_cli.py` into
`_core/implementation/`. `agree` joins this roster unconditionally (its own
`cmd_agree` stays a plain module-level function whether or not `COMMANDS`
registers it for a given profile), so its two codes are reachable here even
under a profile that never registers `agree` at all. Each code is classified
in `GATING_REFUSALS` by one derivable test, and the classification is a
decision somebody made rather than a shape somebody noticed:

> Can the caller clear this by changing the invocation alone, without touching
> the repository?

- **Yes — an *invocation* defect** (61 codes). The detail already names the
  flag, the token or the mutual exclusion. Nothing is published beside it: a
  `resolve` key on every refusal is the shape a reader learns to skip, and that
  is how a real one stops being read.
- **No — a *work state*** (72 codes). Somebody must act on the repository, so
  the refused payload carries `resolve`: `{kind: "command", command}` when the
  engine can name the whole exit, or `{kind: "question", question, command}`
  when the next act is a decision, where `command` is the runnable `discuss`
  invocation that opens it.

Every published command — a `resolve`, a `next` act, an `offer` action, a `toDiscuss` entry — is runnable **verbatim from any directory**: it carries the absolute path of the interpreter running this CLI and the absolute path of the CLI itself (`CLI_INVOCATION`), both `shlex.quote`d, and every embedded path is absolute. The script ships mode 644 with no execute bit, so a bare relative script name was runnable from exactly one directory and silently not from any other — a shell's `command not found` reaches a harness on stdout with exit status 0, which is a step that never ran reported as a step that did.

A `resolve` is published only when the refused **call** is itself a gating one.
The roster's reach crosses helpers that non-gating commands share — `plan` runs
the same dirty-tree guard `apply` does — and a resolution built from arguments
the refused command never carried would not run.

`POSITION_DISAGREES` resolves to re-executing the verification notebook under
the target's own venv with that venv's `bin` on `PATH` — see
[Executing a notebook needs `PATH`](#executing-a-notebook-needs-path-not-just-the-right-python)
— and then re-running `position` to rebind the mark to what was measured.

Two classifications are worth stating because a reader will argue with them.
`GATE_AUTHORIZATION_REQUIRED`'s detail *does* name a flag, and it is still a
work state: naming `--authorization` is not the same as being able to fill it,
because the token is minted only by a prior `offer` publish. And
`POSITION_ABSENT` publishes a question rather than a command — measured, not
assumed: the obvious `position --reconcile` was run and refused
`POSITION_TARGET_LEVEL_REQUIRED`, because a fresh header cannot be written
without naming the rung the pass aims at, and only the target's own `__levels__`
name the rungs.

`position` was the ninth command to join the roster, and it joined on the
criterion rather than by history: it reads the target before it writes, and two
of its refusals — `POSITION_HOLDER_AMBIGUOUS` (two files carry the block) and
`POSITION_LEVELS_UNDECLARED` (a leveled item, no ladder declared) — were work
states reaching their reader as a bare code, which is the exact defect this
roster exists to make impossible. `POSITION_RUNG_SKIPPED` joined with it.

The roster is derived-against rather than proof-read, exactly as the Output
Contract's status table is: the suite walks the gating commands' own source for
the codes they raise, so **a refusal added to a gating command fails the tests
until it has been classified.** Adding a code that publishes nothing is now a
decision with a name on it, not an omission.

### When the forge itself crashes mid-flow

Declaring a defect is not the only way one gets recorded. `main()` catches
exactly one coded exception, `Refused`, for its ordinary exit-2 report; any
OTHER exception raised while dispatching a command — a bug in this forge's
own code, not a caller mistake — is, by definition, a forge-side defect, and
is auto-appended as a `kind: "defect"` event (naming the crashing module and
its own current digest) before the original error is raised again unchanged.
No agent has to notice this and run `defect` by hand first.

This needs `<target>` and `<name>` to have a ledger path to write into at
all, so it inherits the same stated limit `defect` itself does not close:
`env` (no `--name`), `name` (no `--target`) and `compose` (nothing
layout-shaped to address) cannot be recorded against and are left exactly as
crash-prone as they already were. A crash inside one of those three still
propagates in full; it is simply never captured.
