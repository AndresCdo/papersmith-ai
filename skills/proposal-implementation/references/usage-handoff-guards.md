## `handoff` — back to the deliberation, sized by reach

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py handoff \
  --target implementations/<repo> --name <Name> --revision research-concept-r05.md
```

Every open finding is measured against the document itself: how many equations
the remedy rewrites, how much notation it adds, and how often the rest of the
text cites those equations. Nothing is judged — all three are read.

| class | condition | what happens |
| --- | --- | --- |
| `local` | one equation, no new notation, cited at most once elsewhere | `settleInline`: an agenda item for the current deliberation |
| `structural` | anything wider | `deferToOwnSession`: the reason code and the numbers behind it, for the agent to put into the reader's own language |

A deferred item says why in `deferredBecause`:

| value | meaning |
| --- | --- |
| `structural-reach` | the remedy rewrites more than one equation, adds notation, or touches an equation the text leans on |
| `remedy-text-missing` | local reach, but nobody wrote the corrected block (`remedy_block`) |
| `remedy-locus-missing` | it measures as local only because `remedy_equations` is empty, so there is no equation to resolve against |
| `prose-remedy` | the finding declares `"remedy_in_prose": True`: its remedy rewrites prose, which carries no `\tag{n}` to substitute at, so only a session of its own can decide the new wording |

Measured on this repository: three remedies are local, and the confidence one is
not — it rewrites two equations, adds three symbols, and touches Eq. (24), which
the text cites three times.

`adoption` is read from the revision rather than assumed:

| state | meaning |
| --- | --- |
| `open` | the text the remedy replaces is still there |
| `adopted` | it is gone and an expected form is present |
| `changed-unrecognized` | it is gone but nothing expected appeared — confirm by hand |
| `unknown` | the finding declares no marker |

Inference is textual, so it is built to fail toward `open`. An adopted finding
stops counting as introducing notation — in `admit`'s `introducesNotation` and
in `verify`'s `audit.compatibility` alike: the deliberation settled that when it
published. Every reader (`admit`, `verify`'s audit, `migration`, `handoff`)
reads adoption from the same text: the document(s) the finding names, or
document 0 when it names none.

### After adoption: the remedy becomes an invariant

`audit.migration` closes the loop. Once the deliberation publishes a remedy it
is no longer a correction under consideration — it is what the proposal says,
and it belongs where every other claim of the proposal lives.

Each finding declares `becomes_invariant`. When its adoption reads `adopted`,
three things must have happened:

```
test_remedy_<id>            retired
test_<becomes_invariant>    present in the invariant suite
__provenance__["invariants"] declares <becomes_invariant> in the module
```

`audit.status` stays `incomplete` until all three hold. The skill checks the
move; writing it is the agent's work, as with any other code. Leaving the
remedy in place would keep reporting a defect the revision no longer has.

Once all three hold the finding is in its terminal state: `audit.adopted` names
it with the revision and the expected form that confirmed it, it stays in
`tests/findings.py` with its `test_finding_<id>` as evidence, and it no longer
holds `audit.status` below `ok`.

## Guard codes

A guard's failure is silent by definition: when one stops working, every happy
path stays green. They are exercised as a suite, each driven to its failure
state, alongside the scenarios — not verified by hand once.



| Code | Meaning |
| --- | --- |
| `OUTSIDE_WORKSPACE` | Target is not under `implementations/`. Clone it there. |
| `NOT_A_GIT_REPO` | No `.git`. Migration needs a revertible commit. |
| `DIRTY_WORKTREE` | Uncommitted or untracked changes. Commit or stash first. |
| `FORGE_INTERPRETER` | The CLI is running from a forge venv. Use system `python3`. |
| `PLAN_STALE` | The repository changed after approval — a rename, a move, a directory **or a reference update**. Re-plan, re-approve. |
| `MALFORMED_FINDINGS` | `tests/findings.py` exists but cannot be read as a list of mappings each carrying an `id`. Reading it as empty would answer `audit: none`, which is what a repository that declares no finding answers. |
| `NO_FINDINGS` | `admit` was run while `tests/findings.py` declares no finding. Write the findings, or, when the audit found nothing, record that with `admit --no-findings`. |
| `FINDINGS_DECLARED` | `admit --no-findings` was run while `tests/findings.py` declares findings. The flag records an empty audit only; drop it to rule on the findings. |
| `DESTINATION_CONFLICT` | A destination is taken, or two sources target one path. For `materialize --stage`, a destination appeared between the destination set's computation and the write; the whole stage refuses before any byte lands. |
| `UNCLASSIFIED_FILES` | No rule covers some files. Ask where they belong. |
| `APPLY_ABORTED` | Something failed mid-migration, or mid-`materialize`. Nothing was committed/written and the tree was restored; re-run `plan`. |
| `MATERIALIZE_MODE_REQUIRED` | `materialize` needs exactly one of `--stage`/`--authored`/`--adopt`; none was given. |
| `MATERIALIZE_MODE_CONFLICT` | Two or more of `--stage`/`--authored`/`--adopt` were given together; the three modes are mutually exclusive. |
| `PLAN_REQUIRED` | `materialize --stage` needs `--plan <approved plan JSON>`. |
| `MODULE_STAGE_MISMATCH` | `materialize --module` was given with a mode other than `--stage objects`, the only one that writes a module. |
| `MODULE_NAME_INVALID` | `materialize --module` names something that cannot be the module's file: not an importable identifier, a keyword, `__init__`, or a file the kit owns (`report_digest`). |
| `SEED_REQUIRED` | `materialize --stage scaffold` needs `--seed`, substituted into `{{SEED}}`. |
| `STAGE_CANNOT_ANSWER` | A scaffold-stage `.py` destination still fails `ast.parse` after `{{PKG}}`/`{{SEED}}` substitution — its remaining token answers a later step. Names the file. Never raised by `objects`/`harness`: their three destinations are either written with tokens deliberately left standing (`objects`) or already parse cleanly (`harness`'s two `.py` files). |
| `OBJECT_MAP_NOT_APPROVED` | `materialize --stage objects` ran before step 8's `revision`/`premises` were recorded in `src/<Package>/__init__.py`'s `__implementation__`. The detail names whichever of the two is still blank, so a half-written map does not send you back to re-read the half that is already right. Get that declaration approved and written first. |
| `OBJECT_MAP_AT_OLD_HOME` | `materialize --stage objects` ran on a target scaffolded before this change: `src/<Package>_Benchmark/__init__.py` still binds `revision`/`premises` there, and `src/<Package>/__init__.py`'s `__implementation__` is blank. Distinct from `OBJECT_MAP_NOT_APPROVED` — this target once declared, at the old home — and names both locations. Follow SKILL.md step 8's migration procedure: scaffold, hand-move the literals (including any this skill has no reader for), `materialize --authored`, delete the orphaned seal copy, re-execute notebooks. |
| `SCAFFOLD_DRIFT` | (`verify`, reported in `structure.scaffoldDrift`, never raised) A receipt-recorded scaffold destination's on-disk bytes no longer match its `writtenSha256`. For a notebook (`.ipynb`), its source content (each cell's type and source, in order) is compared as well, against the entry's `writtenSourceSha256`: executing it in place, which rewrites outputs, execution counts and kernel metadata, is not drift, and a changed cell source or cell type is. An entry written by an earlier release has no `writtenSourceSha256`; for an engine-written entry the source content is rebuilt from the kit and trusted only when it hashes to `writtenSha256`, and any other entry is compared on full bytes alone until its next `--authored`. Release the seal with `materialize --authored <path>` after declaring the edit. `objects`/`harness` destinations get the identical check under `structure.objectDrift`/`structure.harnessDrift`. |
| `UNRECORDED_SCAFFOLD` | (`verify`, reported in `structure.unrecordedScaffold`, never raised) A scaffold destination exists on disk with no receipt entry — most often because the target was scaffolded before this command existed. Remedy: `materialize --adopt <path>`, one path at a time, deliberately. **This degrades the guarantee**: adoption records who is responsible for the bytes, never that they came from the kit — the record names who wrote them, not that the engine owns them. `objects`/`harness` destinations get the identical check under `structure.unrecordedObjects`/`structure.unrecordedHarness`. |
| `NOT_A_KIT_DESTINATION` | `materialize --authored`/`--adopt` named a path outside `all_kit_destinations` — the scaffold, objects and harness destination lists, concatenated (the paths listed under "The sealed set"); `--authored` also accepts a file the objects stage recorded under a `--module` name. The detail lists every accepted path. The receipt is not a general-purpose ledger. |
| `MATERIALIZE_PATH_ABSENT` | `materialize --authored`/`--adopt` named a path with no bytes on disk. |
| `NO_RECEIPT_ENTRY` | `materialize --authored <path>` named a path the engine never wrote. There is no seal to release; use `--adopt`. |
| `ALREADY_RECORDED` | `materialize --adopt <path>` named a path the receipt already carries. Adoption is not a re-seal; use `--authored`. |

### Every refusal says how it is cleared

Every refusal leaves the CLI through one handler and prints the same JSON:
`status`, `code`, `detail`, exit `2`, nothing appended anywhere. Refusals a call
to one of the ten **gating** commands can reach — `apply`, `admit`, `gate`,
`offer`, `close`, `step`, `settle`, `materialize`, `position`, `agree` — carry
one more thing. `agree` is on that roster but not on this skill's command line:
it is registered only for a profile declaring more than one document, and this
one declares a single document. Its codes are reachable here in the sense the
roster means — derivable from a module-level function — and unreachable in the
sense a reader cares about, which is that no invocation of this skill raises
them. Which refusals carry the extra key is itself the answer to a question:

> Can the caller clear this by changing the invocation alone, without touching
> the repository?

**Yes — an invocation defect.** The detail already names the flag, the token or
the mutual exclusion. Sixty-one codes, and nothing is published beside them:
`SETTLE_STDIN_CONFLICT`, `OFFER_ANSWER_NOT_A_TOKEN`, `MATERIALIZE_MODE_REQUIRED`,
`NOT_A_GIT_REPO`, `GATE_ELECTION_REQUIRED` and the rest. Retype the call.

**No — a work state.** Somebody has to act on the repository, so the payload
carries a `resolve` key saying what. Seventy-two codes, including
`POSITION_DISAGREES`, `AGREEMENT_DISAGREES`, `POSITION_STALE`, `DIRTY_WORKTREE`,
`GATE_AUTHORIZATION_CONSUMED`, `STEP_MODULE_MISSING`,
`POSITION_RUNG_SKIPPED`, `POSITION_STEP_UNKNOWN`, `STEPS_UNDECLARED`,
`POSITION_RECORD_MALFORMED` and `NOT_READY`:

```json
{ "status": "refused", "code": "POSITION_STALE",
  "detail": "the position section is bound to a revision whose bytes no longer match; ...",
  "resolve": { "kind": "command",
               "command": "/usr/bin/python3 /abs/path/to/implementation_cli.py position --target /abs/path/to/implementations/repo --name Name --session s1 --revision r7.md" } }
```

Every published command is runnable **verbatim, from any directory**: it begins with the absolute path of the interpreter running this CLI and the absolute path of the CLI itself, both `shlex.quote`d, and every embedded path is absolute too. That is not decoration — the script ships mode 644 with no execute bit, so a bare relative `implementation_cli.py …` was runnable only from one directory, and a shell that answers `command not found` can hand a harness that text on stdout with exit status 0. Do not shorten a published command before pasting it.

`resolve.kind` is `command` when the engine can name the whole exit — run it
unedited — and `question` when the next act is a decision nobody but a human
can take, in which case `resolve.command` is the runnable `discuss` invocation
that opens it and `resolve.question` is the text it will ask.

`POSITION_DISAGREES` — a ticked item whose own witness contradicts the mark —
resolves to re-executing the verification notebook under the target's own venv
with that venv's `bin` on `PATH`, then re-running `position` to rebind. The
`PATH` prefix is not decoration; see
[Executing a notebook needs `PATH`](../SKILL.md#executing-a-notebook-needs-path-not-just-the-right-python).

The roster lives in `implementation_cli.py` as `GATING_REFUSALS`, and the suite
derives the gating commands' refusal codes from their own source: **a refusal
added to a gating command fails the tests until it has been classified.** No
code reaches a reader as a bare word again.

`DESTINATION_CONFLICT` also covers a rename whose destination already exists.
That case is not cosmetic: `git mv A B` with `B` present does not rename, it
moves `A` *inside* `B`, which silently produces `<Name>/Images/Results/...`.

`apply` is all-or-nothing. The tree is verified clean before any mutation, so a
failure discards the partial work and restores exactly the reviewed starting
point instead of leaving a half-migrated repository.
