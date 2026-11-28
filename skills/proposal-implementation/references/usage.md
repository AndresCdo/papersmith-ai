# Proposal Implementation — worked invocations

See [SKILL.md](../SKILL.md) for the contract. Everything below is a real
invocation of `scripts/implementation_cli.py`: standard library only, no keys, no
network. Each command prints one JSON object; exit code `2` means a guard
refused and nothing was touched.

Run the CLI with a **system** interpreter (`python3`), and it must be **3.10 or
newer**. It refuses to run from a forge virtualenv, so it can never hand the forge's
interpreter to a target venv — but the floor is a separate requirement from that
refusal, and it is not enforced: under an older `python3`, `verify` reaches
`remote-execution`'s adapter, which evaluates `tuple[int, int] | None` at import time,
and the command dies with `TypeError: unsupported operand type(s) for |` instead of
refusing. Worse than a crash: `main()` records that exception as an open defect, and an
open defect then refuses `step`, `gate`, `offer`, `close`, `settle`, `apply`, `admit`
and `materialize` until somebody closes it. Check with `python3 --version` before the
first command; this is not the same thing as `env`'s `--python` floor for the TARGET's
venv, which is enforced and refuses `PYTHON_BELOW_FLOOR`.

The launcher sets `IMPLEMENTATION_DOMAIN_PROFILE` to this skill's own
`impl_profile.py` only when the environment does not already carry the
variable, so an explicit fixture profile wins. When the inherited value is
another skill's own `impl_profile.py` (for example `experimental-implementation`'s,
left exported by a shell or an earlier process), the launcher refuses
`IMPLEMENTATION_DOMAIN_PROFILE_SIBLING` with exit `2` before the engine loads,
naming both profiles, instead of reading the other skill's documents and
holder. Unset the variable and run the command again. "Another skill's" is the
skill the profile declares (the skill directory of its `PROFILE["cli"]["path"]`),
so a sibling's profile from a different checkout or workspace is refused as
well, while this skill's own profile is accepted wherever it lives.

If you set `IMPLEMENTATION_DOMAIN_PROFILE` yourself — a fixture profile, or
running the engine without this launcher — it must be an **absolute** path. A
relative one refuses `IMPLEMENTATION_DOMAIN_PROFILE_NOT_ABSOLUTE` before any
command runs, because it would resolve against whatever working directory a
child process happens to have.

`smith implement --action <command>` (the workspace CLI's bridge) runs only
`env`, `name`, `plan`, `apply`, `admit`, `handoff`, `compose`, `probe` and
`verify`; every other command on this page runs through this launcher directly.
Its `--action materialize` is a kept alias of `apply`, not of the `materialize`
documented below.

### Session ids

`position`, `propose`, `gate`, `offer`, `close`, `step`, `settle`, `defect` and
`walk` require `--session <id>` (`adopt --apply` accepts one). The id is yours:
the engine never mints or looks it up, and validates it only where `position`
writes it into the header (below). It is stamped verbatim into
every event the call appends to `<Name>/.implementation/position.jsonl` and, for
`position`, into the position block's header, so a later reader can tell which
working session made each write. Use one id for one working session (a
conversation, a sitting at the terminal) and pass the same id to every write in
it; a new session gets a new id. Write it as one shell-safe token with no
whitespace — for example `2026-10-12-a`, or your agent harness's own session
id — because the commands `offer` publishes (its `launch` and `run-step` actions)
carry it unquoted. `position` refuses an empty, non-ASCII or whitespace-holding
id as `POSITION_SESSION_INVALID` before writing, because the header reads it
back as one ASCII token. It is an attribution, not a credential: `close` uses it
only to recognize a repeat close by the same session over an unmoved position, which
reports `not_open` instead of recording a second close.

## 0. Bind the revision

```bash
node skills/proposal-deliberation/cli.mjs '{ "operation": "STATUS" }'
```

Take `latest` (e.g. `research-concept-r05.md`). That string is what modules
declare in `__provenance__["revision"]` and what `verify --revision` compares
against. Everything downstream is bound to it.

## 1. Land the repository under `implementations/`

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone <url> implementations/<repo>   # existing repository
git init implementations/<repo>                                # new one
```

`implementations/` is gitignored in the forge, so the clone's own `.git` never becomes a
stray gitlink in the forge's index.

On a repository that tracks weights, pin the skip in the clone as well — the
environment variable covers the clone and nothing else, so a later `git reset
--hard` or branch switch starts downloading again:

```bash
git -C implementations/<repo> config --local filter.lfs.smudge "git-lfs smudge --skip -- %f"
git -C implementations/<repo> config --local filter.lfs.process "git-lfs filter-process --skip"
```

Measured: without this, `git reset --hard` on the migration commit hung
downloading blobs; with it, the same reset took 0.2 s.

`GIT_LFS_SKIP_SMUDGE=1` is not optional on a repository that tracks weights.
Measured on a real target: a smudging clone pulled **3.2 GB** of `.pth` blobs
(4.5 GB on disk); skipping it produced the same 47-file inventory in **43 MB**,
with each weight present as a 133-byte pointer. Every command here works on
paths and on `.py` sources, so the pointers are sufficient — and the LFS quota
stays untouched. Fetch real blobs only when the user actually runs a model.

### The name, normalized before the directory exists

The product directory and the Python package are two spellings of one name, and
a hyphen is legal in exactly one of them. `name` answers that before anything is
created, which is the only moment the answer is free:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py name \
  --name "Example-Method"
```

```json
{ "status": "ok", "input": "deep set", "directory": "Deep-Set",
  "package": "Deep_Set" }
```

It is the one command that takes no `--target`: normalizing a name runs before a
repository exists. Show the pair to the user before scaffolding either, because
renaming afterwards is a migration and this is a question.

## 2. The isolated environment

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py env \
  --target implementations/<repo> [--python python3.12]
```

Without `--python` the venv is built from the interpreter running the CLI.
Check `pythonVersion` in the response: the templates declare `requires-python
>= 3.10`, so pass `--python` when the system default is older.

```json
{
  "command": "env",
  "target": "…/implementations/<repo>",
  "status": "created",
  "pythonVersion": "Python 3.12.4",
  "interpreter": "…/implementations/<repo>/.venv/bin/python",
  "pip": "…/implementations/<repo>/.venv/bin/pip",
  "nextCommand": "…/pip install -r …/assets/requirements-dev.txt -r …/requirements.txt",
  "manifests": {
    "rows": [{"name": "requirements.txt", "status": "honoured"}],
    "args": ["-r", "…/requirements.txt"],
    "absentNote": "…"
  },
  "lfs": {"status": "none", "patterns": []},
  "excluded": [".venv/", "*.egg-info/"],
  "note": "Run every target command through this interpreter. Never the forge's."
}
```

Before it builds anything, `env` appends `.venv/` and `*.egg-info/` to the
clone's own `.git/info/exclude` (`excluded` lists what it added; `[]` on a
rerun). Those are the two things `env` brings into the target — the virtualenv
and the metadata the printed `pip install -e .` creates under `src/` — so a
fresh `git init` target is still clean for the `plan` that follows, and no file
of the target's tracked tree changes. Anything else untracked still refuses
`DIRTY_WORKTREE`. The tracked `.gitignore` gets the same entries later, from
`apply` or `materialize --stage scaffold`, so a clone carries them too.

`--torch cpu|gpu` (with optional `--torch-version X`) adds a torch build to
the same invocation and reports it as `torch`: `cpu` appends
`--extra-index-url https://download.pytorch.org/whl/cpu torch==X+cpu` (X from
the flag or the one exact `torch==X` pin a manifest carries, else
`TORCH_VERSION_REQUIRED`), `gpu` appends `torch` or `torch==X` from the
default index, whose Linux build is the CUDA one. Without the flag, `torch` is
`{"variant": null, "args": []}`.

`nextCommand` is one invocation: the forge's own dev requirements first, then
every manifest the target declares and this flow can honour — `-r
requirements.txt`, `-r requirements-dev.txt`, `-e .` when a build descriptor
exists — last. A conda `environment.yml` is named in `manifests.rows` with
`"status": "unhonoured"` and a reason, never silently skipped; a target that
declares nothing gets `"rows": []` and an `absentNote` saying so. Run
`nextCommand` as printed. From here on, every command that touches target
code goes through the returned `interpreter`.

## 3. Plan the migration (read-only)

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py plan \
  --target implementations/<repo> --name Example-Method > /tmp/plan.json
```

```json
{
  "command": "plan",
  "target": "…/implementations/<repo>",
  "name": "Example-Method",
  "status": "drift",
  "renames": [],
  "referenceUpdates": [],
  "reorganization": {
    "decisionCount": 2,
    "breakdown": {"moves": 2, "renames": 0, "referenceUpdates": 0},
    "carriedFiles": 2, "limit": 15, "scale": "reviewable"
  },
  "createDirs": ["Example-Method/Notebooks", "Example-Method/Results", "Example-Method/Models", "src/Example_Method", "tests"],
  "moves": [
    { "from": "analysis.ipynb", "to": "Example-Method/Notebooks/analysis.ipynb", "reason": "notebook" },
    { "from": "utils.py", "to": "src/legacy/utils.py",
      "reason": "pre-existing implementation moves into its own package under src/" }
  ],
  "conflicts": [],
  "unclassified": ["notes.docx"],
  "scaffoldFiles": [".gitignore (.venv/, __pycache__/, .ipynb_checkpoints/, .implementation/)",
                    "pyproject.toml [tool.pytest.ini_options] pythonpath",
                    "src/Example_Method/__init__.py",
                    "src/Example_Method/report_digest.py",
                    "src/Example_Method/remote_stamp.py",
                    "tests/test_smoke.py", "tests/findings.py",
                    "tests/conftest.py", "tests/sweep.py",
                    "tests/admissibility.py",
                    "tests/test_audit.py", "tests/test_remedies.py",
                    "tests/test_remote_readiness.py",
                    "Example-Method/Notebooks/verification.ipynb"]
}
```

Present `moves` to the user file by file. `unclassified` means no rule covers
those files — ask, never invent a destination. `apply` refuses while the list is
non-empty.

`status` is `compliant` only when there is nothing left to decide: no move, no
rename, no missing directory, no scaffold gap **and** no `conflicts` or
`unclassified`. A tree `apply` is about to refuse is never reported as settled.

`reorganization` sizes the whole plan before anybody reads it file by file:
`decisionCount` is the moves, renames and reference updates added together, its
`breakdown` says which of the three they were, `carriedFiles` counts the files that
travel, and `scale` compares the count against `limit`. Use it to decide whether the
plan is one a person can review in a sitting or one worth splitting; it decides
nothing on its own.

### `renames` beats a pile of moves

When one top-level folder already groups `Notebooks/`, `Results/` or `Models/`
and only its *name* breaks the `<Name>/` ↔ `src/<Name>/` correspondence, the
plan proposes a single directory rename instead of reclassifying its contents:

```json
{
  "renames": [{ "from": "Images", "to": "Example-Method",
                "reason": "product folder has the right shape but the wrong name; renaming preserves every subtree" }],
  "createDirs": ["src/Example_Method", "tests"], "moves": [], "conflicts": [],
  "referenceUpdates": [
    { "file": "src/Example_Method/artifacts.py", "occurrences": 2,
      "kind": "path prefix", "replace": "Images/", "with": "Example-Method/" },
    { "file": "src/Example_Method/artifacts.py", "occurrences": 1,
      "kind": "quoted path segment", "replace": "\"Images\"", "with": "\"Example-Method\"" }
  ]
}
```

Note `createDirs`: with a hyphenated name the product folder is `Example-Method/`
but the package is `src/Example_Method/`, because `import Example-Method` is a syntax
error. The two forms are derived, never asked twice.

### `referenceUpdates` — a rename is half a migration

Renaming or moving a directory leaves every notebook, module and doc that
addresses the old path pointing at nothing. `apply` rewrites them inside the
same commit, mapping the planned pre-rename paths through the rename first.

Mappings come from renames **and** from moves. A move's prefix is derived by
stripping the longest common suffix, so `Alpha/Results/x.csv -> <Name>/Results/x.csv`
yields `Alpha -> <Name>`, while `Results/x.csv -> <Name>/Results/x.csv` yields
`Results -> <Name>/Results`. An ambiguous prefix (two destinations) is reported
rather than rewritten.

Two forms are detected, and the second matters most:

- **path prefix** — `Images/Results/...` in a string, a URL or prose.
- **quoted path segment** — `root / "Images"`. It contains no slash, so the
  prefix pattern cannot see it, yet it is the form that actually breaks at
  runtime. On the real target, this was the single functional break of the
  whole rename.

`anchored` says how the match is made, and the distinction is not cosmetic:

- A **pure rename** (`Images -> <Name>`) matches anywhere, because the new value
  cannot contain the old one. This is what rewrites a Colab URL such as
  `.../blob/main/Images/Notebooks/`.
- A **nesting** mapping (`Results -> <Name>/Results`) is anchored to a path
  boundary. Without that, `Images/Results/` would become
  `Images/<Name>/Results/` — measured, not hypothetical.

`apply` also removes directories left empty by the moves. `git` does not track
directories, so the old parents survive as empty shells and make a vanished
path look like it still exists.

This is not cosmetic. Reclassifying those files individually flattens
`Results/Resnet18/`, `Results/Resnet50/` and `Results/Transformer/` into one
directory — on a real target that meant three different `results.csv` files landing
on the same path. `conflicts` catches both clash kinds (onto an existing file,
and two sources onto one destination) and `apply` refuses, because a cascade of
`git mv` onto one path destroys files silently.

Outside a rename, a file already sitting under a category folder keeps that
category and its subtree whatever its extension says: a `.csv` under `Results/`
is a result, not a dataset.

## 4. Apply, as one separate commit

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py apply \
  --target implementations/<repo> --name Example-Method --plan /tmp/plan.json
```

The plan is recomputed and compared before anything moves: if the repository
changed since approval, it refuses with `PLAN_STALE`. The comparison covers the
`referenceUpdates` too, not only the renames, moves and directories — a commit
that edits nothing but a file's *contents* leaves all three identical, and
without that check `apply` would rewrite a file that was never on the list the
user approved. On success everything lands in one commit — `git revert <commit>`
undoes the whole migration.

### The plan, apply and materialize lifecycle

A plan describes the tree it was taken from. `apply` carries out its renames,
moves and `createDirs` (on a fresh `git init` target, `createDirs` is the whole
plan), so once `apply` has run that plan is `PLAN_STALE` for `materialize` by
design: the gate cannot tell "applied" from "moved by somebody else", and it
must refuse the second. Re-plan once `apply` has run, and pass the new plan to
`materialize`:

```text
env -> plan (A) -> [GATE] apply --plan A -> plan (B) -> materialize --stage scaffold --plan B
```

Plan B normally lists nothing to move (`decisionCount: 0`), so it needs no
second reorganization approval; it is what binds `materialize` to the tree
that `apply` left. When `plan` A was already `compliant` and nothing was
applied, A itself is current and `materialize` takes it.

## Adopt an external folder (survey, then apply)

When the work starts as a folder outside the workspace — prior code, a paper
draft, or both — rather than a repository URL, `adopt` brings it under
`implementations/` in two phases mirroring `plan` → `apply`, with the human
gate between them. No deliberation-engine change and no new engine operation:
the paper leg performs the deliberation skill's own ADOPT file operation
(marker bytes plus rename to `research-concept-r01.md`), and every other step
reuses the existing plan, scaffold and verify machinery.

### Phase 1: survey (read the source, write the copy and the plan)

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py adopt \
  --source /path/to/external-folder --target implementations/<repo> --name Example-Method
```

```json
{
  "command": "adopt", "mode": "survey", "status": "surveyed",
  "source": "/path/to/external-folder",
  "target": "…/implementations/<repo>",
  "name": "Example-Method",
  "sourceTreeHash": "4f43…00",
  "paper": { "candidate": "draft.md", "mode": "adopt-as-v1" },
  "reorganization": { "decisionCount": 1, "scale": "reviewable", "…": "…" },
  "scaffoldGaps": ["…the scaffold destinations on a fresh tree…"],
  "adoptFiles": [],
  "plan": "…/implementations/<repo>/adoption-plan.json",
  "scaleNote": "…",
  "nextCommand": "… adopt --apply --target … --name … --plan …"
}
```

The survey validates before copying: a missing `--source` or a source that
is not a directory refuses `SOURCE_NOT_FOUND`; a target outside
`implementations/` refuses `OUTSIDE_WORKSPACE`; a target that already exists
— or one nested inside the source it would copy — refuses
`DESTINATION_CONFLICT`. The `--name` is normalized through the existing
`name` command first, before any `<Name>`/`<Package>` path is written.

The copy is one way: the source is never moved, never edited, never
git-touched. `.git/` is not carried over — adoption starts its own history
with one survey commit holding the copy and the plan. The survey mutates
nothing else: no reorganization, no scaffold, no paper placement.

Paper drafts are detected, not guessed at: every `*.md` file outside version
control, environments, caches and vendored trees, except `README.md` — a
readme describes the folder, it is never the paper. Zero drafts means
code-only (`"candidate": null`); one is proposed as the v1 base; several
refuse `ADOPT_AMBIGUOUS` before anything is copied, because choosing among
drafts is the decision the gate exists to take.

The plan machinery runs over the copy as it stands: `reorganization` carries
the decision count and scale (`reviewable` or `large`), alongside the moves,
renames, reference updates, conflicts and unclassified files. Prior work
keeps its own package under `src/` and never lands in `src/<Package>/` —
that is `classify`'s own rule, reused unchanged. `scaffoldGaps` names the
scaffold destinations still open. `adoptFiles` names the kit
destinations the copy already holds, each with `kind: "adopted"` and the
degraded guarantee spelled out: **the record names who wrote the bytes, not
that the bytes came from the kit** — adoption records responsibility for
bytes the engine never saw, and must never be read as engine confidence in
them. `sourceTreeHash` binds the approval to the surveyed bytes: anything
the copy gains, loses or changes before the apply refuses `PLAN_STALE`.

The gate between the phases is human-side, and there is no code to override
it: a `scale: "large"` list is presented, never applied blind, and no `--yes`
flag exists to skip the reading.

### Phase 2: apply (revalidate, place the paper, migrate the code)

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py adopt \
  --apply --target implementations/<repo> --name Example-Method \
  --plan implementations/<repo>/adoption-plan.json [--session <id>] [--seed 7]
```

The plan hash is revalidated first: a copy that moved since the survey
refuses `PLAN_STALE`, and a plan written for another target or name refuses
`PLAN_MISMATCH`. Then the paper leg, when the survey proposed a candidate:
the draft is copied into `proposals/` under its own basename — still
unmanaged — `STATUS` confirms that standing, the marker bytes
(`<!-- proposal-workspace:artifact:v1 -->\n`) are prepended and the file is
renamed to `research-concept-r01.md`, and the post-adoption consistency
(managed marker present, the unambiguous latest, no tie) must hold before
anything else runs. A paper leg that fails removes what it placed and
refuses `ADOPT_AMBIGUOUS`, leaving `proposals/` as found; a `proposals/`
that already holds managed revisions refuses the same way, because adopting
an external draft as v1 beside them is a standing no flag can settle.

Then the code leg: the `git mv` migration lands with its reference updates
in one commit, exactly as `apply` performs it; the scaffold stage writes
(`--seed` substitutes `{{SEED}}`, default `7`); each surveyed file is
recorded through the unchanged per-file adopt, which keeps its own refusals
intact — `ALREADY_RECORDED` on a path the receipt already carries,
`NOT_A_KIT_DESTINATION` outside the sealed set (listed under "The sealed set" below), `MATERIALIZE_PATH_ABSENT`
with no bytes on disk. The run closes with the `verify` report, read-only.
The migration commit reverts as one; the scaffold writes and the adoptions
stay uncommitted for review, then commit.

```json
{
  "command": "adopt", "mode": "apply", "status": "applied",
  "paper": { "candidate": "draft.md", "status": "adopted",
             "revision": "research-concept-r01.md",
             "consistency": { "status": "PASS", "latest": "research-concept-r01.md",
                              "multipleActive": false,
                              "sourceClassification": "LATEST",
                              "markerPresent": true } },
  "migration": { "commit": "1cd11…", "moved": 1, "…": "…" },
  "scaffold": { "written": ["…the scaffold destinations…"], "anchors": ["…"] },
  "adopted": [],
  "verify": { "…": "the read-only report" }
}
```

## Materialize the scaffold

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py materialize \
  --target implementations/<repo> --name Example-Method \
  --stage scaffold --plan /tmp/plan.json --seed 7
```

This is the command that fills every scaffold gap — never the agent copying
files by hand. It writes every one of `scaffoldFiles`' file destinations
(`scaffold_destinations(name)`, the one list this call and `plan`/`verify`'s
gap report both read) from `assets/kit/` — `kit/tests/` and `kit/nb/`, with
`src/<Package>/__init__.py` authored directly — merges the two anchors
(`.gitignore`, `pyproject.toml [tool.pytest.ini_options]`) into whatever the
target already has, and records every write in
`<Name>/.implementation/materialization.json`, git-ignored, written last and
atomically after every file has landed. `src/<Package>_Benchmark/__init__.py`
is **not** among these destinations — it is a harness destination, written
only once a comparison is accepted (see "Materialize the harness" below).

The plan gate is the same one `apply` uses: `PLAN_MISMATCH` for a plan
produced elsewhere, `PLAN_STALE` if the repository's structure moved since
approval. `--stage` requires a clean worktree — commit whatever `apply` just
produced first. A destination already present on disk is never a
destination: it is simply excluded from what this call writes, so a target
scaffolded by hand keeps its hand-written files untouched (and unrecorded —
see `UNRECORDED_SCAFFOLD` below). `DESTINATION_CONFLICT` fires only on the
genuine race of a file appearing between that computation and the write.

## Materialize the object scaffolding

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py materialize \
  --target implementations/<repo> --name Example-Method \
  --stage objects --plan /tmp/plan.json --seed 7
```

The three destinations SKILL.md step 9 names: `src/<Package>/module.py`,
`tests/test_invariants.py`, `tests/test_synthetic.py`. The first follows the
approved map rather than the kit's file name. `--module <name>` writes it as
`src/<Package>/<name>.py` (from the same template; sealed in the receipt and
released by `--authored` like the default), refusing `MODULE_NAME_INVALID` for
anything but an importable identifier that is not a keyword, `__init__` or a
kit-owned file such as `report_digest`, and `MODULE_STAGE_MISMATCH` with any
other mode. Without the flag, `module.py` is written only while the package
holds no `.py` file of its own (its `__init__.py` and the kit's seal do not
count); once the map's modules exist under their own names it is not written,
and `verify`'s `structure.objectGaps` stops naming it. A target that already
carries `module.py` keeps verifying unchanged. Same plan/clean-worktree
preflight as `--stage scaffold`, plus one more: it refuses
`OBJECT_MAP_NOT_APPROVED` until `src/<Package>/__init__.py`'s `__implementation__`
carries step 8's `revision`/`premises` — or, on a target scaffolded before this
literal existed and whose old `src/<Package>_Benchmark/__init__.py` still binds
them, `OBJECT_MAP_AT_OLD_HOME`, naming both locations (SKILL.md step 8's
migration procedure). Unlike scaffold, this write is **not** gated on
the result parsing — `writable_at_scaffold_time`'s `ast.parse` check is scoped
to the scaffold stage on purpose. It fills in what it knows: `{{REVISION}}`
(the declaration the gate just read), `{{NAME}}`, and `{{MODULE}}` whenever it
writes the module (the `--module` name, or `module`). The rest
(`{{FUNCTION_NAME}}`, `{{INVARIANT_ID}}`, `{{EXPECTATION}}`, ...) sit inside
Python identifiers that only step 9's own authoring can answer, so this stage
writes them as scaffolding for the agent to author over. Until then the kit's
`conftest.py` collects a test file that does not parse because of them as one
failing item naming the placeholders and the step that answers them, instead
of a collection `SyntaxError`. Author the real module and tests, then run
`materialize --authored <path>` on each of the three so `verify` stops reading
them as drift.

The same call fills `{{REVISION}}`, `{{NAME}}` and `{{MODULE}}` into every
scaffold destination that still carries them **and** is still byte-identical
to what its receipt sealed (typically `tests/test_smoke.py`,
`tests/admissibility.py` and the verification notebook, scaffolded before the
revision was declared), re-sealing each entry with the new bytes; the result
lists them under `filled` (present only when it filled something). A scaffold
file somebody edited, adopted or declared authored is never touched.

## Materialize the harness

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py materialize \
  --target implementations/<repo> --name Example-Method \
  --stage harness --plan /tmp/plan.json
```

The destinations the harness-wiring section names: `src/<Package>_Benchmark/__init__.py`
(the benchmark declaration itself — copied verbatim from `assets/kit/src_benchmark/`
and never populated by this command), `benchmark.py`, `verdict.py`, `probe.ipynb`.
No `--seed`: none of the four carries a `{{SEED}}` token (`probe.ipynb` carries
`{{SEEDS}}` instead, answered later, at probe time, not by this command). No
object-map precondition either — `__init__.py`/`benchmark.py`/`verdict.py` carry
no unresolved token at all and parse the moment they land. `wiring.py` stays out
of this stage entirely: SKILL.md states it is bespoke-authored, never a kit
destination. This is the only stage that ever writes `src/<Package>_Benchmark/`
into a target — the scaffold stage does not, and never runs it merely because a
comparison was declined or an acid test was run instead.

### Declaring authorship, and adopting what was never recorded

Two more modes, both ledger-only — no file write, no plan gate, and
deliberately no clean-worktree requirement, because the file they name is by
definition an uncommitted edit:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py materialize \
  --target implementations/<repo> --name Example-Method \
  --authored src/Example_Method/module.py
```

`--authored <path>` releases the drift seal on one receipt-recorded
destination after the agent has genuinely authored over it — the record's
`writtenSha256` is updated to the new bytes and `kind` becomes `"authored"`.
For a notebook it also records `writtenSourceSha256`, the digest of its cell
types and sources, so running the notebook in place afterwards is not drift;
editing a cell's source is. Executing the kit's own `verification.ipynb` or
`probe.ipynb` needs no `--authored` at all: the stage that wrote them recorded
the same digest.
It refuses `NO_RECEIPT_ENTRY` on a path the engine never wrote in the first
place; that path is adopted, not re-sealed. The release is per-declaration:
a second silent edit after this drifts again.

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py materialize \
  --target implementations/<repo> --name Example-Method \
  --adopt tests/test_smoke.py
```

`--adopt <path>` is the remedy for `UNRECORDED_SCAFFOLD` (see the refusal
table below): a kit destination exists on disk with no receipt entry
explaining it — most commonly because a target was scaffolded before this
command existed. Adoption records the destination's current sha256 with
`kind: "adopted"`, distinguishable forever from `"materialized"`. **This
degrades the guarantee, and says so where an operator reads it**: adoption
records who is responsible for the bytes; it does not verify the bytes came
from the kit. For an adopted destination the guarantee is "the record names
who wrote them," not "the engine owns the bytes." Adopt one path at a time,
deliberately — there is no batch or automatic adopt, because auto-adopting
would record engine confidence in bytes the engine never saw.

#### The sealed set

`--authored` and `--adopt` accept exactly these paths — the scaffold, objects
and harness destination lists, in that order (`all_kit_destinations`). Any
other path refuses `NOT_A_KIT_DESTINATION`, and the refusal lists the paths it
would have accepted. `<Name>` is the product folder (`--name`), `<Package>` its
importable form (hyphens become underscores).

- `src/<Package>/__init__.py` (scaffold)
- `src/<Package>/report_digest.py` (scaffold)
- `src/<Package>/remote_stamp.py` (scaffold)
- `tests/test_smoke.py` (scaffold)
- `tests/findings.py` (scaffold)
- `tests/conftest.py` (scaffold)
- `tests/sweep.py` (scaffold)
- `tests/admissibility.py` (scaffold)
- `tests/test_audit.py` (scaffold)
- `tests/test_remedies.py` (scaffold)
- `tests/test_remote_readiness.py` (scaffold)
- `<Name>/Notebooks/verification.ipynb` (scaffold)
- `src/<Package>/module.py` (objects)
- `tests/test_invariants.py` (objects)
- `tests/test_synthetic.py` (objects)
- `src/<Package>_Benchmark/__init__.py` (harness)
- `src/<Package>_Benchmark/benchmark.py` (harness)
- `src/<Package>_Benchmark/verdict.py` (harness)
- `<Name>/Notebooks/probe.ipynb` (harness)

`--authored` also accepts a file `materialize --stage objects --module <stem>`
wrote under its own name (`src/<Package>/<stem>.py`), because its receipt entry
already names it; `--adopt` does not, since such a file was never unrecorded.
`.gitignore` and `pyproject.toml` are merge anchors, not destinations, and
`src/<Package>_Benchmark/wiring.py` is authored by hand and never sealed: none
of the three is accepted by either mode.

Substitute these placeholders. Every one of them occurs in some template, and
no template carries any other. `materialize --stage scaffold` substitutes
`{{PKG}}`, `{{SEED}}` and `{{NAME}}` itself, and `{{REVISION}}` when it is
already known: the target's `__implementation__` declares one, or the approved
plan was taken with `plan --revision` (its `boundTo`). It never guesses one; an
unknown revision stays a token, and the kit's `admissibility.py` and
`test_smoke.py` then fail saying so, until `--stage objects` fills it in after
step 8. Every other token is left standing on purpose, and the stage refuses
`STAGE_CANNOT_ANSWER` if a scaffold-stage `.py` destination still fails to
parse after substitution. The receipt records each entry's substitutions.

`Answered at` says when the value exists, which is not the same as when the file
carrying the token is written. `tests/test_smoke.py` is placed by the scaffold and
carries `{{MODULE}}`, which only step 9 can answer: a leftover `{{MODULE}}` there
is the scaffold posing its question, not a substitution somebody missed. Guessing
a value to make it disappear produces a suite that passes while asserting nothing.

| Token | Substituted with | Answered at |
| --- | --- | --- |
| `{{NAME}}` | the `<Name>/` product folder form | scaffold |
| `{{NAME_LOWER}}` | the distribution name, lowercased and hyphenated | scaffold |
| `{{PKG}}` | the `src/<Package>/` importable form | scaffold |
| `{{MODULE}}` | the module being written, without its suffix | step 9 |
| `{{FUNCTION_NAME}}` | the function that module's invariant is asserted over | step 9 |
| `{{INVARIANT_ID}}` | the invariant's identifier, as `__provenance__` declares it | step 9 |
| `{{REVISION}}` | the bound revision's filename | scaffold |
| `{{SECTION}}` | the section of the proposal the module implements | step 9 |
| `{{EQUATION}}` | the equation it implements, by tag | step 9 |
| `{{ONE_LINE_STATEMENT_OF_THE_MATHEMATICAL_OBJECT}}` | one line saying what the module computes | step 9 |
| `{{SEED}}` | the seed the suite fixes | scaffold |
| `{{SEEDS}}` | the seeds a probe run repeats over | probe |
| `{{EPOCHS}}` | the epoch count a probe run reduces to | probe |
| `{{FRACTION}}` | the fraction of the data a probe run uses | probe |
| `{{DATASET}}` | the dataset a probe run reads | probe |
| `{{BASELINE}}` | the baseline a probe compares against | probe |
| `{{PROBE_RESULTS}}` | the filename a probe writes its record to | probe |
| `{{EXPECTATION}}` | what a synthetic case is expected to produce | step 9 |
