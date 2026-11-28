## Flow A — first pass

1. `node skills/proposal-deliberation/cli.mjs '{ "operation": "STATUS" }'` → take `latest`.
2. **Ask for the repository URL** and clone it:
   `GIT_LFS_SKIP_SMUDGE=1 git clone <url> implementations/<repo>` (or `git init`), pin the
   LFS skip in the clone's local config (see `references/usage.md`), then `env`.
   `env` adds `.venv/` and `*.egg-info/` to the clone's `.git/info/exclude`
   first, so its own products never leave the tree dirty for `plan`.
3. Install dev dependencies with the printed target `pip`, never the forge's.
4. **Is there prior work, and does its layout already comply?** Run `plan`. If
   `status` is `compliant`, go to step 6. Otherwise present every rename, move and
   reference update with its reason, and read `reorganization`:
   `decisionCount` is what the user actually reads: every move, every rename, every
   reference rewrite. `carriedFiles` is reported alongside it and is worth saying out
   loud — "this renames one folder and sweeps thirty-seven files with it" — but it is
   not what decides the branch. Renaming a folder of two hundred files is one line to
   read and one command to undo; counting those files would measure blast radius and
   call it reviewability, forcing a separate session for a trivial change.
   - **`scale: "reviewable"`** → **[GATE]** ask whether to reorganize. On approval,
     `apply` lands renames, moves and reference updates in one commit. On refusal,
     continue without touching the layout — that refusal needs no record, because
     the next session reads the tree, not a note about it.
   - **`scale: "large"`** → **do not apply it, even if the user says yes.** A list
     this long is approved without being read, and an unread approval is not one.
     Say so, and hand the user a self-contained prompt that performs exactly this
     reorganization in a separate session. Then continue without it.
5. **Fill every scaffold gap.** Run `materialize --stage scaffold --plan <path
   to the current plan> --seed <the suite's fixed seed>`. If step 4 ran `apply`,
   run `plan` again first and pass that new plan: `apply` carried out the old
   one (its moves and `createDirs`), so the old one is `PLAN_STALE` here by
   design (`references/usage.md`, "The plan, apply and materialize lifecycle"). `plan`'s
   `scaffoldFiles` and `verify`'s `structure.scaffoldGaps` report the same
   destinations — the table below, plus the two merge anchors
   (`.gitignore`, `pyproject.toml [tool.pytest.ini_options]`) when either is
   missing — and the command writes every one of them from the kit at
   `assets/kit/`, then records what it wrote in `<Name>/.implementation/
   materialization.json` — the receipt a later hand-edit is checked against
   (`SCAFFOLD_DRIFT`), and the reason a target scaffolded before this command
   existed reads `UNRECORDED_SCAFFOLD` until an operator runs `materialize
   --adopt <path>` on each of its scaffold destinations, deliberately, one at
   a time. The agent never copies these files by hand: a target `verify`
   reports incomplete after this command runs means the command refused, not
   that a row was skipped. `scripts/materialize.py` — the forge's own
   harness, never a step of Flow A — performs this exact mapping over the
   identical list (`scaffold_destinations`), so the test suite can examine a
   freshly scaffolded target the identical way: the rows marked `authored:`
   are written rather than copied, and the `.gitignore` is merged into
   whatever the repository already has instead of written over it.
   `src/<Package>_Benchmark/__init__.py` is **not** among these destinations —
   see [`nextStep: "declare-first"`](next-step-declare-first.md#nextstep-declare-first--the-benchmark-package-exists-and-says-nothing-yet).

   | Gap `plan` and `verify` report | Written from |
   | --- | --- |
   | `.gitignore (.venv/, __pycache__/, .ipynb_checkpoints/)` | authored: the entries a virtualenv inside the target needs kept out of the index, plus `*.egg-info/` (never a gap on its own) |
   | `pyproject.toml [tool.pytest.ini_options] pythonpath` | `assets/pyproject.template.toml`, or the anchor appended to the existing file |
   | `src/<Package>/__init__.py` | authored: exports the target's own modules (none yet), plus `__implementation__`/`__levels__`/`__steps__`/`__records__` prefilled empty, with guidance comments, awaiting step 8/9 |
   | `src/<Package>/report_digest.py` | `assets/kit/nb/report_digest.py` |
   | `src/<Package>/remote_stamp.py` | `assets/kit/nb/remote_stamp.py` |
   | `tests/test_smoke.py` | `assets/kit/tests/test_smoke.py` |
   | `tests/findings.py` | `assets/kit/tests/findings.py` |
   | `tests/conftest.py` | `assets/kit/tests/conftest.py` |
   | `tests/sweep.py` | `assets/kit/tests/sweep.py` |
   | `tests/admissibility.py` | `assets/kit/tests/admissibility.py` |
   | `tests/test_audit.py` | `assets/kit/tests/test_audit.py` |
   | `tests/test_remedies.py` | `assets/kit/tests/test_remedies.py` |
   | `tests/test_remote_readiness.py` | `assets/kit/tests/test_remote_readiness.py` |
   | `<Name>/Notebooks/verification.ipynb` | `assets/kit/nb/verification.ipynb` |

   `conftest.py`, `sweep.py` and `admissibility.py` declare no test of their own,
   and skipping them for that reason is what breaks the scaffold: `test_audit.py`
   and `test_remedies.py` both open by importing them, so a tree without them is
   not collected at all. `admissibility.py` belongs in `tests/` specifically —
   it reads the ruling from beside itself, which is where `admit` writes it.

   **Remote readiness ships with the scaffold.** `src/<Package>/remote_stamp.py`
   writes the `shard.json` that `remote-execution`'s `smoke record` reads:
   `write_shard(summary, directory=None, *, device=None)` writes it only when
   `FORGE_RUN_MODE` is set (the runner exports it around the call it makes),
   into the working directory unless `directory` names another, carrying
   `mode`, `evidence.commit` (the repository's `HEAD`, or `FORGE_CLONE_COMMIT`
   where git cannot answer: a code-bundle worker holds only `.git/HEAD`), `evidence.sourcesDigest`
   (the `report_digest.py` seal), `environment.device` (`{kind, name}`, from
   `device` or from `torch` when it is importable) and `runs` (the summary).
   Anywhere else it writes nothing and returns `None`. The target's smoke
   callable calls it once its work is done, or is decorated with `@stamped`,
   the scaffold's smoke template, which stamps whatever the smoke returns; pair it with `generate-job
   --smoke-required-evidence evidence.commit --smoke-required-evidence
   environment.device.kind`, so the smoke records only when the stamp
   carries both. Like the seal, it proves nothing and owes no
   `__provenance__` while its bytes are the kit's. `tests/test_remote_readiness.py`
   tests that stamp and carries `single_device()`, a guard that patches
   `torch.einsum`, `torch.matmul` and `@` to refuse operands on two devices.
   Set its `FORWARD` to a callable that builds the target's inputs on the
   device it is given and runs the forward: the test then runs it on
   `torch.device("meta")`, which needs no GPU but does not on its own refuse a
   CPU tensor mixed in. Until `FORWARD` is set that test skips and says what to
   fill in, and every torch test skips when torch is not installed.

   **Both kit notebooks open with a cell this skill does not own.** Its first
   code cell binds `ROOT`, every later cell reads it, and its bytes are a copy
   of `remote-execution`'s `assets/notebook_repo_root.py` — bound by a forge
   test that goes red the moment the two differ. Do not edit it here and do not
   re-answer that question further down the notebook. The reason lives in that
   skill: locating the repository two directories above the working directory
   is right on a person's own machine and wrong on a remote worker, where the
   kernel's working directory is the runner's own, the clone sits one level
   inside it, and two directories up names a directory that exists anyway — so
   the wrong tree goes on the path and the run dies much later naming a missing
   package rather than a wrong root. The cell reads a clone directory and a
   pinned commit from the environment when a runner exported them, proves the
   checkout is at that commit, refuses a half-exported pair, and falls back to
   the local layout only when nothing at all was handed over.

   `materialize --stage scaffold` substitutes the scaffold-time `{{TOKEN}}`
   placeholders (`{{PKG}}`, `{{SEED}}`, `{{NAME}}`, and `{{REVISION}}` once it
   is known — declared, or bound by `plan --revision`) itself; the step-9
   tokens are left standing on purpose, and `--stage objects` later fills the
   revision and the module name into scaffold files still exactly as written —
   see `references/usage.md` for the full token table and when each one is
   answered.
6. **Ask for the name.** Run `name --name "<whatever they typed>"` and show both
   forms it returns — the `<Name>/` directory and the `src/<Package>/` package —
   then **[GATE]** confirm before writing anything with them.
7. **[GATE] Ask for authorization to implement.** Nothing below writes code until
   this is given.
8. Present the object → module map, **and beside it the declaration's `revision`
   and `premises`**. Wait for approval. Only then write code, and write those two
   into `src/<Package>/__init__.py`'s `__implementation__` first — the method's
   own package, not the benchmark's: these two are facts about the method, and
   `src/<Package>_Benchmark/` is the comparison's own file. If the file does not
   exist yet (a target scaffolded before this literal existed), run `materialize
   --stage scaffold` first — it never overwrites what a target already has — then
   write `__implementation__` in beside `__all__`.

   Both are asked here rather than invented, and both have their answer already.
   `revision` is **proposed** as step 1's `latest` and confirmed inside this same
   approval — proposed, because a value taken silently is a value nobody agreed
   to, and a fabricated one binds the declaration to a revision that may not
   exist. `premises` is not new work either: the protocol the gate above was
   granted on already said what kind of prediction is assumed, over which
   statistical unit, by which metric and in which direction it is judged. Those
   four answers exist; what has never happened is anybody writing them down.
   Use the field names `authored_package_init`'s own template comment names —
   `prediction`, `statisticalUnit`, `metric`, `direction` — and carry the
   answers across unchanged.

   This is the same rule `AGREED.md` already states one section down: append
   at every gate, before writing any code the gate authorized. Recording what was
   agreed is part of the gate, not a chore that follows it. `__benchmark__`'s
   five blocks — `arms`, `search`, `report`, `distribution`, `entry` — are
   **not** filled here: they are read off the work as it happens, and step 9
   onward is where that happens.

   **Migrating a target scaffolded before this relocation.** A target whose
   `src/<Package>_Benchmark/__init__.py` still binds `revision`/`premises` at
   the old home refuses `OBJECT_MAP_AT_OLD_HOME`, naming both locations, rather
   than the plain `OBJECT_MAP_NOT_APPROVED` a target that never declared at all
   gets. The remedy uses mechanisms that already exist, once, by hand:
   1. `materialize --stage scaffold --plan <approved> --seed <seed>` — writes
      only what is missing; an authored `src/<Package>/__init__.py` is never
      overwritten.
   2. Move `revision` and `premises` (as `__implementation__`) and any of
      `__levels__`/`__steps__`/`__records__` the old file declares — **and any
      other top-level literal it carries, whether this skill reads it or not**
      — from `src/<Package>_Benchmark/__init__.py` into `src/<Package>/__init__.py`
      by hand, verbatim, comments and all. Leave `__benchmark__`'s remaining
      five blocks where they already are.
   3. `materialize --authored src/<Package>/__init__.py` — re-seals the edited
      scaffold destination so `SCAFFOLD_DRIFT` clears.
   4. Delete `src/<Package>_Benchmark/report_digest.py` if one is still there —
      a second copy of a file this skill's own doctrine refuses to keep twice.
   5. Re-execute the notebooks: the seal moved, so every prior stamp is stale
      by construction. Never hand-edit a stamp.
9. **Materialize the object scaffolding, then write one module per object with
   `__provenance__`, plus its invariant tests.** Run `materialize --stage objects
   --plan <path to the approved plan> --seed <the suite's fixed seed>`. It refuses
   `OBJECT_MAP_NOT_APPROVED` until step 8's `revision`/`premises` are recorded in
   `src/<Package>/__init__.py` — this stage cannot run before that gate.

   Pass `--module <name>` to write the first row under the name the approved
   map gives the module (`src/<Package>/<name>.py`); without it the stage
   writes `module.py`, and only while the package holds no module of its own.
   Once the map's modules exist, `structure.objectGaps` no longer names
   `module.py`.

   | Written into | Written from |
   | --- | --- |
   | `src/<Package>/<module>.py` | `assets/kit/src/module.py` |
   | `tests/test_invariants.py` | `assets/kit/tests/test_invariants.py` |
   | `tests/test_synthetic.py` | `assets/kit/tests/test_synthetic.py` |

   None of the three is a scaffold gap, and step 5's table does not name them on
   purpose: their tokens — `{{MODULE}}`, `{{FUNCTION_NAME}}`, `{{INVARIANT_ID}}`,
   `{{SECTION}}`, `{{EQUATION}}`, `{{EXPECTATION}}` — are answers to the map step 8
   has just approved, and nothing could have answered them before that.
   `materialize --stage objects` writes these three from the kit with
   `{{REVISION}}`, `{{NAME}}` and `{{MODULE}}` filled in and step 9's own tokens
   still standing inside identifiers — unlike the scaffold stage, this write is
   not gated on the result parsing, because nothing could make it parse yet; a
   test file still in that state fails as one item naming its placeholders. The
   same call fills the revision and the module name into the scaffold files
   that are still byte-identical to their receipt, and re-seals them.
   The agent authors the real module and tests over this scaffolding, then declares
   each path with `materialize --authored <path>` so `verify` stops reading it as
   drift. This is also why `tests/test_smoke.py`, which the scaffold does write,
   fails until this step runs: its `MODULES` names a module that does not exist yet.
   That failure is the question being asked, not a defect to suppress.
10. Audit: sweep 200 configurations, declare each finding in `tests/findings.py`
    with its kind, status, measured rate and proposed remedy.
11. `admit --revision <latest>`: rule on admissibility before anything is
    measured. Only admitted remedies proceed. When the audit found nothing,
    `FINDINGS = []` refuses `NO_FINDINGS` until that outcome is recorded
    explicitly with `admit --revision <latest> --no-findings`; only then does
    `verify` read the audit as `ok` instead of `none`.
12. Validate every admitted remedy over the same sweep: it must resolve its
    finding and preserve the properties already established.
13. **Report the findings and say what they cost to establish.** For each one:
    what is wrong, what the remedy is, and that it was **detected over 200
    configurations and confirmed over the same 200**. A remedy presented without
    that number reads as an opinion; it is a measurement, and the user is entitled
    to know it before authorizing anything.
14. **[GATE] Ask for authorization to apply the corrections to the proposal and to
    the code.** On approval this session drives the deliberation engine itself:
    `handoff` sizes each finding, `RESOLVE_TARGET` locates the entry, `compose`
    builds the replacement, and `CREATE_SUCCESSOR` publishes the next revision.
    See `references/usage.md`. Publishing advances the user's real lineage, so it
    happens only behind this gate.
15. Run the suite with the target interpreter, then execute the notebook —
    with the target venv's `bin` prepended to `PATH`, not merely as the
    interpreter that launches jupyter. See "Executing a notebook needs
    `PATH`, not just the right `python`" under Non-negotiable isolation:
    the kernelspec resolves a bare `python` off `PATH` at kernel start, so
    the obvious invocation runs the cells under a foreign interpreter and
    says nothing about having done so.
16. **Final check.** `verify --revision <latest>` → report `structure`, `fidelity`,
    `audit` and `validation`.
    - `--revision` is optional and pins the check. Omitted, `verify` discovers the
      newest revision of the family the bench itself declares, and `fidelity`
      reports which it used under `latestRevision` with `revisionSource` naming
      how it got there — `argument`, `discovered`, or `none` when there was
      nothing to discover from. Prefer omitting it: a revision you pass is a
      revision you asserted, and asserting the one the bench is already bound to
      is how a bench built against an older revision reads as current.
    - Discovery considers only **published** revisions. A revision is published
      when the deliberation skill wrote the artifact marker as the file's first
      bytes; a draft, an export or a copy left in the same directory carries no
      marker and is passed over, because marking every module stale against a
      document nobody published is drift the tool invented. The rule is the
      marker and never a filename shape: if any candidate of the family carries
      it, `fidelity.markerOwned` is `true` and every unmarked candidate is named
      in `fidelity.nonManagedCandidates`; if none does, resolution is unchanged
      and `markerOwned` is `false`, so a hand-authored family still works. Two
      candidates that tie are listed in `fidelity.revisionTie` rather than
      decided in silence. All three are reported and none of them refuses —
      report what was passed over, and let the user say whether it matters.
    - **Not faithful** → correct the code and re-enter from step 15. **At most
      three passes.** If the third still is not faithful, stop and hand the user
      the decision, with what the three attempts established. A loop with no bound
      does not fail — it keeps trying, and nobody notices.
    - **Faithful** → **do not stop here.** Continue into Flow B step 3: the
      repository is now in exactly the state a later invocation would find, so it
      gets the same answer. Ending here would make the reply depend on how the user
      arrived rather than on what the repository holds, and would leave them to
      re-invoke just to be told what comes next. `probe` is read-only and instant;
      what it reports is a question, not work, and the gate is where they stop.
    - **Then `close`.** `close --revision <latest> --session <your-session-id>` —
      writing the position becomes a precondition of finishing, not a courtesy.
      It refuses `POSITION_ABSENT`, `POSITION_STALE` or `POSITION_DISAGREES` and
      names which one, rather than ending a session with the position still only
      in the agent's own memory. A position is owed only once the target declares
      a flow (`__levels__`, `__steps__`, `__records__`, a shard root or a job
      folder): a proposal-only target closes without one and the response says
      `positionOwed: false`. An agreement no test could ever witness (a scoping
      decision, a premise, a deferral) is closed by asking the operator whether
      it is closed and why, then `settle --done --unwitnessed --reason "<their
      reason>" --text "<line>"` — recorded as a decision under
      `agreements.witness.decided`, never counted as witnessed. Never tick one
      by hand. When the line does not exist yet, put it in first with `settle
      --under "## Ladder" --unwitnessed --reason "<why>" --text "<line>"` (no
      `--about`, no discussion), never by hand.
