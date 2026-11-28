- `assets/runner_bootstrap.py` (cell 0) and `assets/runner_invoke.py`
  (cell 1) now hold their REAL content — copied byte-for-byte into every
  generated `runner.ipynb`, with zero interpolation, by `jobfolder.py`'s
  `build_notebook()` exactly as before. Both files are importable modules:
  nothing runs at import time, and the one orchestrating call in each
  (`bootstrap()`, `invoke()`) sits behind `if __name__ == "__main__":` —
  the state a notebook cell's own top-level code runs in, and what lets
  the forge test suite (`RunnerBootstrapTests`, `RunnerInvokeTests`)
  import each file under its own module name and drive every function
  directly against fake `run-config.json` payloads, with no notebook and
  no real clone involved for most of them.
  - `runner_bootstrap.py`'s `bootstrap()` runs, in order: read and
    validate `run-config.json` (`load_run_config`); sparse-clone the
    pinned commit (`clone_repo`, entirely through `_run_git()` — the one
    composition point for every git call: `shell=False`, list argv, a
    PATH-only env allowlist, an explicit timeout, non-zero exit is a
    refusal); put the clone's `src/` on `sys.path`
    (`add_clone_to_path`); import every declared entry module (the
    normal `run.module` and, when present, `run.smoke.module`) and
    assert each one's `__file__` resolves under that same clone
    (`verify_imports_under_clone` — the "pip-installed copy" refusal);
    detect hardware (`detect_hardware` — `torch` not importable IS
    "hardware missing", with no silent CPU fallback; it also captures
    `archList` and `capability`, described below); write
    `bootstrap.json`; then run the notebook-executor gate
    (`check_notebook_executor`) and the accelerator gate
    (`check_accelerator`). Any refusal along that path raises `SystemExit`
    on the spot, before cell 1 ever gets a chance to run.
  - **The notebook shape, on the worker.** When `run-config.json`
    declares a notebook, cell 0 adds two things and cell 1 adds one.
    `verify_notebooks_under_clone()` is the notebook's counterpart to the
    "pip-installed copy" refusal: a notebook cannot be imported, so the
    equivalent proof is that the file is where the pinned sparse checkout
    should have put it — `git sparse-checkout` reports NOTHING for a path
    its patterns do not cover, so that absence is silent by construction.
    `check_notebook_executor()` then PROBES rather than assumes: this
    cell installs only what the target declared in `environment.install`,
    nothing in this skill can know what a worker image ships, so
    `nbformat`, `nbclient` and `jupyter_client` are imported and the
    notebook's own declared kernel is resolved against an installed
    kernelspec — and a refusal names that same declaration as the remedy.
    The kernelspec half is not hypothetical: a notebook with no
    resolvable kernel made the service's own runner refuse before a
    single cell executed, discovered only after a real push with the
    quota already gone. Both gates run AFTER `bootstrap.json` is
    written, for the reason the accelerator gate already does — a refusal
    whose evidence was never written is unreadable no matter how early it
    fires.
  - `runner_invoke.py` executes the notebook out of the clone and writes
    it back EXECUTED to `<working dir>/executed-<name>.ipynb`. That
    destination is the whole of "the outputs come back": a fetch
    materializes the files the worker left in its working directory,
    which is already how `bootstrap.json` returns, so nothing in the
    ledger, the adapter seam or `fetch` changes at all. It is written on
    the failure path too — a notebook that died halfway is the only
    record of WHERE it died, and losing it means paying the quota again
    to find out. The kernel is started with the clone's own `src` first
    on `PYTHONPATH` (`kernel_python_path()`): cell 0's
    `sys.path.insert()` belongs to the RUNNER process, and the kernel is
    a separate process that inherits none of it, so without this a
    notebook importing the target's own package dies with
    `ModuleNotFoundError` on a worker whose clone is sitting right there.
  - **The handoff, and the third asset that reads it.** The kernel is
    started with `kernel_environment()`'s three variables, and that
    function is the ONE place any of them is decided: `PYTHONPATH` as
    above, plus `FORGE_CLONE_ROOT` (the clone directory) and
    `FORGE_CLONE_COMMIT` (the pinned commit). The names are forge-owned
    and deliberately generic — this is the contract between a runner and
    the notebook it starts, never a name borrowed from one repository.
    A CALLABLE job is handed the same two names (remote-preflight F1),
    applied to the runner's own environment around the call and restored
    after it, whenever its run-config carries the pin, so a callable smoke
    on a code-bundle worker reads its commit from `FORGE_CLONE_COMMIT`
    exactly as a notebook does.
    `assets/notebook_repo_root.py` is the reading side: the FIRST code
    cell of every notebook a job may run, owned here and copied byte for
    byte into `proposal-implementation`'s kit, where a forge test binds
    the two copies. It answers one question — where is the repository this
    notebook runs against — and every later cell reads what it binds.
    Measured, and the reason both halves exist: these notebooks locate
    their repository two directories above the working directory, which is
    right on a person's own machine and wrong here, because the kernel's
    working directory is the RUNNER's own and the clone sits one level
    inside it. Two directories up then names a directory that EXISTS on
    any worker — the insert succeeds, the wrong tree goes on the path, and
    the run dies later with a missing module naming a package, never the
    wrong root.
    - **Both variables, or neither.** Absent means LOCAL and the cell
      behaves exactly as it always has, checking nothing. One present
      without the other REFUSES: that is an environment somebody built and
      got half right, which is the one case a fallback cannot tell apart
      from a laptop. Cell 1 refuses the same shape from the other side — a
      notebook run with no pin to hand over never starts a kernel at all.
    - **The commit is checked, not trusted.** A root handed over is still
      a directory nobody proved, so the cell reads the checkout's own
      `HEAD` (out of `.git` directly — no subprocess, so no git binary has
      to be on a worker's PATH and no checker of these notebooks has cause
      to skip the cell every later cell depends on) and refuses a
      mismatch. This is the path that spends metered quota and a job that
      runs the wrong commit RUNS: it returns numbers shaped exactly like
      the right ones. The runner clones and the notebook receives,
      deliberately — a notebook that cloned would be a SECOND place
      deciding which commit runs, outside the one function that checks the
      pin before anything irreversible happens.

  **Accelerator contract: declare an architecture list, compare against
  what is installed, refuse only after the evidence is on disk.** A real
  rehearsal died inside the kernel with no kernel image available for its
  device: the torch build installed in the runner's image simply did not
  ship kernels for the architecture the assigned card carried, and that
  failure was invisible for days because no earlier check ever asked
  whether the build and the card actually agreed. Two decisions close
  that gap:

  - **Declare architecture, not a device name.** `run-config.json` may
    carry an additive `accelerator: {kind, architectures[]}`, written by
    `jobfolder.build_run_config()` only when a caller supplies both
    `accelerator_kind` and `accelerator_architectures` — this module
    names those two fields and never a value; the values are whatever
    the caller declares. A device name answers *is this the card I
    named* and breaks in both directions on a card whose name varies
    (a single unit versus a paired one, say); an architecture list
    answers *can this build run here*, which is the question a mismatch
    actually turns on. Omitted entirely, no `accelerator` block is
    written and a job behaves exactly as it did before this field
    existed — additive, `schemaVersion` stays 1.
  - **A job may also declare its own local-sufficiency budget.**
    `generate-job --local-budget-seconds N` writes `run-config.json`'s
    additive `localBudget: {seconds: N}` block, in the identical
    conditional-block site the `accelerator` block above already uses —
    written only when the flag is passed, silence otherwise, never a
    forge-invented default of zero. `the-pilot-decides-the-remote-
    strategy`'s `classify_remote_necessity` (`_core/implementation/
    impl_execution_strategy.py`) compares this declared seconds figure
    against the pilot-projected cost to decide whether a job needs a
    remote worker at all; a job with no `accelerator` and no
    `--local-budget-seconds` classifies `optional` — the recorded facts
    do not decide, and `proposal-implementation`'s `gate` then requires
    an explicit `--elect` naming it, on every gate call.
  - **The from-zero gap, closed (session addition): a job generated with
    no caller-declared accelerator at all is not left unprotected
    anymore.** `generate-job` exposes `--accelerator-kind`/
    `--accelerator-architecture` (repeatable) as an OVERRIDE only; a
    caller who gives neither gets `jobfolder.generate_job()`'s own
    fallback instead of a silent omission: `ADAPTER.resolve_default_accelerator(service)`,
    a THIRD registry beside `register`/`register_metadata`, the same
    shape and the same reason — service knowledge (which architecture a
    backend is expected to hand out) never becomes a forge-invented
    value, and a backend that registers no default leaves generation
    exactly as it always was, no block written. `adapters/kaggle.py`
    registers its own, beside `KAGGLE_WORKER_CAPACITY`, in the identical
    honest framing: observed against real rehearsals (both a `sm_60` and
    a `sm_75` card seen for the same request), not a law, and expected to
    be revised as the service's own hardware pool changes.
    `--environment-requirement` (repeatable)/`--environment-index-url`
    carry no such default — an install is TARGET knowledge (which
    packages one specific repository needs), so `generate-job` only ever
    forwards what a caller explicitly declares, never a registry, never
    a guess.
  - **Compare against the INSTALLED build, and refuse only after
    `bootstrap.json` is written.** `detect_hardware()` now also captures
    `environment.archList` (`torch.cuda.get_arch_list()` — the
    architectures the installed torch build actually ships kernels for)
    and `environment.capability` (the arriving device's own capability,
    from `torch.cuda.get_device_capability()`, formatted the same way
    `archList` names its own entries). `check_accelerator()` then makes
    two assertions, in this order: (1) the arriving `capability` must
    appear in the installed `archList` — the physics check, which needs
    no declaration at all and runs whenever a capability was detected;
    (2) any declared `accelerator.architectures` must be covered by that
    same installed `archList` — this is how a dual-architecture build
    gets VERIFIED rather than assumed. Either failing raises
    `AcceleratorError` (a `BootstrapError` subclass, converted to
    `SystemExit` the same way as every other refusal). Cell 1 already
    cannot run after cell 0's own `SystemExit`, so "before training" is
    structural regardless of ordering; what the ordering decides is
    whether the refusal is READABLE. `check_accelerator()` runs strictly
    after `write_bootstrap_output()`, never before, so `bootstrap.json`
    already carries the arriving device, the torch build, and the
    installed arch list the verdict was computed from by the time the
    refusal fires — a refusal whose evidence was never written is
    unreadable no matter how early it fires.
  - **`bootstrap.json` names the host it ran on (#186).**
    `detect_hardware()` also returns `environment.runtime`: `host` (the
    job's `MVIA_TIMING_HOST` when `generate-job --env` set it, else
    `host-<12 hex>`, a digest of the machine's node name, or `unknown-host`;
    `hostSource` says which), `hardware` (`machine`,
    the CPU model, `cpuCount`, the GPU model or `null`), `libraries`
    (`python`, and `numpy`, `torch`, `scikit-learn` when installed) and
    `threads` (`torch.get_num_threads()` and `OMP_NUM_THREADS`,
    `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS` as set, `null` when unset).
    The keys `device`, `torch`, `archList` and `capability` are unchanged.
    No username, home path or machine name is recorded.
  - `runner_invoke.py`'s `invoke()` selects the normal `run` block or its
    `smoke` variant (when `run_config["mode"] == "smoke"`, the mode a
    later slice's `submit --smoke` sets) via `select_block()`, resolves
    `module`/`function` through `importlib` via `resolve_callable()`, and
    calls it with its declared `kwargs`.
  - Both files gained their own `*_module_names_no_service` guard, in the
    same family as `jobfolder.py`'s, `adapter.py`'s, `remote_cli.py`'s
    and `credentials.py`'s — eight in total across this skill now.

  `resolve_clone_paths(target, entry_modules, declared_clone_paths)` now
  holds real content, wired into `generate_job()`. It reuses
  `implementation_cli.py`'s `prior_work_state()` idiom exactly for the walk
  itself (`ast.parse` + `ast.walk` over `ast.Import`/`ast.ImportFrom`,
  inspecting only `node.module`/`alias.name`, with no relative-import
  resolution and no per-name submodule disambiguation) — walked
  transitively, over every module the declared entry modules (`run.module`,
  plus `run.smoke.module` when present) reach, instead of over one fixed
  file set. The granularity rule: a resolved import maps to its top-level
  package directory under `src/`, never to a single file (`src/A/B/C.py`
  => clone path `src/A`; a true top-level module `src/A.py` => clone path
  `src/A.py`). An import that is not this repository's own code (its
  top-level segment names nothing under `<target>/src` at all) is filtered
  and never becomes a clone path or an uncertainty.

  It returns `{declared, computed, computedNotDeclared, unresolved}`.
  `computedNotDeclared` non-empty always refuses generation, naming every
  missing path — never a warning, since this is exactly the sibling-import
  bug that broke a real run. `unresolved` names every uncertain case: a
  non-literal `importlib.import_module(...)` call, any `__import__(...)`
  call, a `sys.path` mutation, an unparsable file, or an import that looks
  like this repository's own code but does not resolve to a file on disk —
  a non-empty result also refuses generation unless `--accept-unresolved`
  is passed, which writes the uncertainty verbatim into `run-config.json`'s
  `unresolvedImports` instead of guessing, converting a silence into a
  recorded, reportable decision. `--accept-unresolved` never bypasses a
  `computedNotDeclared` refusal — only `unresolved`.

  **The kit's notebook bootstrap cell is recognised, nothing looser.** A
  notebook code cell byte-identical to `assets/notebook_repo_root.py`
  (exact text match against the shipped asset, never a heuristic) is
  blanked to the same number of empty lines before the notebook is
  parsed, so its `.git`/`HEAD`/loose and packed ref reads — the kit's own
  proof of the pinned commit — never become `unresolvedReads`, and every
  other cell keeps its line numbers. After that cell, the one
  `sys.path.insert(0, str(ROOT / "src"))` is not an uncertain import:
  `src/` is the clone's own source root. It stays uncertain when it sits
  before the cell, when anything in the notebook rebinds `ROOT`, or when
  the cell was edited by a single byte. Any other `sys.path` mutation and
  any other uncertain read is flagged exactly as before, so a kit notebook
  generates without `--accept-unresolved`/`--accept-unresolved-reads`
  while every other notebook still needs them.

  **Undeclared-read detection (Unit 1, same-file).** The field incident this
  exists to catch: a job declared its imports correctly and still failed,
  because a module-level `Path` constant chain it never imported anything
  about was READ from at runtime — a resume record, a cached result file —
  and nothing checked whether that resolved path was covered by a declared
  clone path at all. `resolve_clone_paths()` now reuses the SAME parsed
  `ast.Module` tree its import walk already holds for every transitively-
  reached file (no new file traversal) and reads two more node families off
  it: module-level `ast.Assign` (`_fold_module_constants()`, building a
  constant -> `Path` table per file, each constant folded on top of the ones
  already folded above it in the same file) and `ast.Call`/`ast.Attribute`
  (`_scan_read_call_sites()`, classifying every call site against a closed
  read/write/neutral roster).

  The returned dict gains three keys (the corrective batch below added the
  third): `computedReadsNotDeclared` (a folded, target-contained read whose
  resolved path is not covered by a declared clone path — `Path.
  is_relative_to`, never exact-match-only, since a data file legitimately
  nests under a declared directory rather than naming it exactly, AND
  which nothing in the same walked file set writes — see the
  reclassification below), `producedReadsNotDeclared` (the SAME
  containment/coverage test, but the resolved path IS also targeted by a
  WRITE call site somewhere in the same walked file set), and
  `unresolvedReads` (a read call site whose path could not be folded, or a
  folded, target-contained path used in a call this walk cannot classify).
  All three are always present, even empty — never absent.
  `computedReadsNotDeclared` non-empty always refuses generation
  unconditionally, exactly like `computedNotDeclared` — never a warning.
  `producedReadsNotDeclared` non-empty refuses generation unless the
  caller passes **`--accept-produced-reads`**. `unresolvedReads` non-empty
  refuses generation unless the caller passes
  **`--accept-unresolved-reads`**. All three accept-flags
  (`--accept-unresolved`, `--accept-unresolved-reads`,
  `--accept-produced-reads`) are SEPARATE — passing one never waives
  another's refusal. The severity asymmetry that makes these separate
  flags rather than one shared flag: an accepted uncertain IMPORT dies
  loudly in the kernel minutes later (`_refuse_absent_clone_paths`); an
  accepted uncertain READ is reported by nobody — the field incident ran
  green. A shared flag would let the loud hatch cover the quiet ones.
  Each acceptance is recorded verbatim in `run-config.json`
  (`unresolvedReads`, `acceptedProducedReads`), mirroring
  `unresolvedImports`'s own omit-when-empty convention exactly — a job
  folder generated before a field existed simply omits it, and
  `validate_run_config()` checks required fields with no key allowlist, so
  an existing job folder stays a valid, readable job folder regardless.
  There is no declared `reads` field: `_refuse_absent_clone_paths` already
  verifies every declared path at the pin, data file or module alike, so
  only the INFERENCE side was missing.

  **The generation-deadlock CRITICAL, and why `producedReadsNotDeclared`
  exists.** A job whose own purpose is to PRODUCE a file it also reads
  back (a resumable record, exactly the real target's
  `config.<RECORD>` shape: written by `search_record()`'s own run,
  read back by a later one) could not be generated at all under Unit 1 +
  Unit 2 alone: leaving the read undeclared refused unconditionally via
  `computedReadsNotDeclared` (no hatch); declaring it as the file or its
  parent directory instead refused via `_refuse_absent_clone_paths` (no
  tree object at the pin, since the file has never yet been produced).
  Declaring refused; not declaring refused; no third option existed for a
  job's first-ever run. The fix is RECLASSIFICATION using the write
  signal, not suppression: `_scan_read_call_sites()` also collects every
  folded, target-contained path targeted by a WRITE call site anywhere in
  the same walked file set. An undeclared read whose resolved path is
  ALSO written somewhere in that same walk moves from
  `computedReadsNotDeclared` into `producedReadsNotDeclared` — still a
  refusal by default, but now with an escape hatch
  (`--accept-produced-reads`) that lets the job be generated WITHOUT
  declaring the not-yet-existent file, because an undeclared clone path is
  never checked against the pin by `_refuse_absent_clone_paths` at all.
  The operator is still told and still decides — nothing disappears
  silently. This is deliberately NOT the exclusion proposed and REJECTED
  below (Decision 5): that one would have silently dropped the read from
  candidacy entirely, with no refusal and no record, based only on the
  mkdir-then-write shape. Reclassification with a recorded acceptance
  keeps the operator in the loop; silent exclusion would not have.

  Containment FILTERS, it never accuses: a path outside `target`
  (`.resolve()` + `relative_to`) is dropped entirely — not a candidate and
  not an uncertainty — the same `external` posture `_classify_import()`
  gives a non-local import, and the same absolute-path refusal
  `validate_clone_paths()` already applies to a declared clone path. This
  containment drop applies only to a folded MODULE-LEVEL constant: an
  absolute path bound to a module-level constant and never re-assigned is
  dropped silently, never proposed and never a refusal. It does NOT apply
  the same way to a read whose absolute path is built through a LOCAL
  variable — `_fold_module_constants()` never folds locals by design, so
  that shape does not reach the containment test at all; it instead lands
  in `unresolvedReads` (refuses by default, `--accept-unresolved-reads`
  available) via the read-shaped-method-name fallback. The real target's
  own battery probe (`harness.py:167-169`,
  `online = Path("/sys/class/power_supply/AC/online")` then
  `online.read_text()`) is exactly this LOCAL-variable case — it refuses
  by default and takes the hatch, it is never silently dropped by
  containment. (A prior revision of this doctrine and its covering test
  claimed the two shapes were equivalent "regardless of which name holds
  the Path" — measured false; corrected here and in the test that used to
  make that claim.) A write call site (`.write_text`/`.write_bytes`/a
  write-mode `.open`/`.mkdir`/`.touch`/`.unlink`/`.rename`) is never a
  READ candidate — the roster IS that exclusion, and there is deliberately
  NO separate "run-produced output" exclusion layered on top of THAT
  roster (Decision 5, unchanged): a write call site collected for
  `producedReadsNotDeclared` (above) is a completely different mechanism
  — it never removes a read from candidacy, it only moves an already-
  surfaced, already-refusing candidate into the hatch-bearing bucket. That
  exclusion was proposed and REJECTED on measurement: a real target's own
  resume-artifact record is built under a directory the same run also
  `mkdir`s and writes on a later invocation — the same walked file set
  both writes AND reads that constant, so excluding "a path the run
  creates" from candidacy entirely would have suppressed the exact read
  this detector exists to catch, with no record and no refusal at all.
  Under Unit 1 alone that resume-artifact read was cross-module (the
  constant is folded in a DIFFERENT file than the one calling
  `.read_text()` on it) and therefore unfoldable, landing in
  `unresolvedReads` — refusing by default, never silently excused, but
  only via the weakest of the (then two, now three) refusal paths. Unit 2
  resolves exactly this cross-module shape, so that same read now folds
  fully; the corrective batch above is what then keeps that fully-folded
  read generation-reachable at all, by moving it to
  `producedReadsNotDeclared` (write-backed) instead of leaving it in the
  hatch-less `computedReadsNotDeclared`.

  The admitted grammar `_fold_path_expr()` folds is CLOSED and documented,
  never implied complete: `Path(__file__)` and `.resolve()`/`.parent`
  chains off it; `Path(__file__).resolve().parents[N]` with `N` a
  non-negative int literal; `Path("<string literal>")`; a bare `Name`
  already folded earlier in the same file's table; `BinOp(Div)` with a
  string-literal right operand, chained (`X / "a" / "b"`); and
  `.joinpath("a", "b", ...)` with every argument a string literal.
  Everything outside this roster returns `None` from `_fold_path_expr()`,
  never a guess, and is documented here as the same list the helper's own
  docstring carries: f-strings, `%`/`+`/`str.format` string building,
  `os.path.join(...)`, `os.environ[...]`, `sys.argv[...]`,
  `.with_name(...)`/`.with_suffix(...)`/`.stem`/`.glob(...)`, `Path(x)` for
  any `x` other than `__file__` or a string literal, a ternary
  (`ast.IfExp`), `AugAssign`, a tuple-unpack assignment target, and
  `.parents[N]` with a non-literal index. A name assigned twice at module
  level is dropped from the table entirely, never last-wins. A name bound
  ANYWHERE in a non-module scope (a function/lambda parameter, or a local
  assignment/`for`/`with`/comprehension/`except` target) is never folded
  through the table at all, even at its module-scope occurrence of the
  same spelling — a shadowed name lands in `unresolvedReads`, never
  silently resolved to a module constant it happens to share a spelling
  with. An evaluator whose limits are undocumented is a detector that
  implies completeness.

  **The limitation, measured — not a proof about every target.** This check
  finds a read whose path folds from module-level constants. It does not
  find a read of a pinned repository input whose path is built from a
  runtime parameter. Measured on one target: every runtime-parameterized
  path there was a run-produced output, so at that instance the
  unresolvable class and the defect class did not overlap. That is one
  target, not a proof about all targets. Do not inherit a scarier caveat
  than this. All five of one real target's `shard_paths()` consumers are
  write-first: `write_shard_stamp` writes; `seal_shard_stamp` reads back
  what it just wrote; `_partial_path` takes the static branch;
  `<search_entrypoint>` reads a resume artifact a prior run of the same shard
  wrote (this one becomes an `unresolvedReads` entry, not a silent miss);
  `campaign`/`smoke` `mkdir` then open for writing.

  **Cross-module attribute reads (Unit 2).** `sibling.CONSTANT.read_text()`
  — a constant folded in a DIFFERENT file than the one doing the read
  (the real, cited target's own `search_record()` reading
  `config.<RECORD>.read_text()`, the constant folded in `config.py`
  rather than the file calling it) — now resolves too. Chosen as
  LAZY-FOLD-ON-DEMAND, not two-pass: `_resolve_module_constant()` reuses
  `_classify_import()` UNCHANGED (the same function import classification
  already calls) to turn the local name an import bound (`_import_alias_
  map()`) into a sibling file, purely from the filesystem — independent of
  whether the main walk's own queue has visited that sibling yet. This is
  what makes resolution correct regardless of visit order: an entry
  module is always scanned for its own read call sites before its
  transitively-imported siblings are ever popped off the queue, so a
  same-file-only, visit-order-dependent design would have missed exactly
  the shape this Unit exists to catch. A per-`resolve_clone_paths()`-call
  cache memoizes each sibling file's folded table by resolved file path,
  so a repeatedly-referenced constant is folded once, not once per
  reference, and doubles as a cycle guard for a circular cross-module
  reference (an edge case no cited target exhibits). A module that does
  not resolve to this repository's own code (`_classify_import()`'s
  `"unresolved"` or `"external"` postures, unchanged) folds to `None`
  exactly like any other unfoldable receiver — the read call site still
  reaches `unresolvedReads` by its own read-shaped method name, never
  silently dropped.

  `validate_clone_paths()` gained an optional `target` argument: when
  given, each clone path is also resolved against it and refused if that
  resolution escapes `target` (the symlink-escape case a purely textual
  check cannot see). This is the SAME validator every caller uses —
  `build_run_config()` at generation time (structural only), and
  `resolve_clone_paths()` again once `target` is known — never a second,
  parallel validator for the symlink case.

  Decision this slice inherited from `cmd_submit`'s own `--product`
  migration (T6b) and did not change: `status`, `fetch` and `reconcile`
  still expose no `--product` flag, only `submit` does. Each of those three
  commands reads an already-generated job folder whose own
  `run-config.json` already declares its product (`product_for()`'s step
  2), so an explicit override is not load-bearing there the way it is for
  `submit`, which can be asked to record a submission for a job folder with
  no declared product at all. `generate-job` itself needs no `--product`
  resolution step either — it writes the declared `product` value straight
  into `run-config.json`, it never has to resolve one from a path the way
  `product_for()` does. Since that gap between "declares the flag" and
  "does not" is real and intentional, `product_for()`'s refusal message
  is derived from `_build_parser()` per calling subcommand (Finding 4 case
  C) rather than naming `--product` unconditionally — a `status` refusal
  used to point a caller at a flag `status` itself refuses to parse.

  `jobfolder.read(job_dir) -> JobFolder` is now the ONE reader. There is
  no `is_stale()` a caller can forget: `JobFolder.staleness` is computed
  INSIDE `read()`, before it ever constructs one, so reading a job folder
  without getting a staleness verdict alongside it is not something this
  module's API can express at all. `JobFolder` carries `path`, `run_config`
  (re-validated on every read through the same `validate_run_config()`
  `generate_job()` already calls, never a second copy) and `staleness`.

  There is exactly ONE staleness condition, always computed, never
  skippable:

  ```
  head    = git rev-parse HEAD                      # detached HEAD unchanged
  exists  = git cat-file -e <pinned>^{commit}
  changed = git diff --name-only <pinned> HEAD -- <clonePaths…>
  ```

  The pathspec (`-- <clonePaths…>`) does the intersection with the
  declared clone paths itself — deliberately: there is no second,
  independent prefix-matching implementation anywhere in this module that
  could drift from `implementation_cli.py`'s own `prior_work_state.reached()`.
  Verdict is `drift` iff `changed` is non-empty, and it is NEVER a
  refusal — staleness informs, it does not block; two non-gating layers
  already cover it (reported at submit and at `generate-job`'s own CLI
  output, `fromStaleSubmission` on `fetch`). `run-config.json`'s
  `runnerTemplate` provenance is deliberately NOT part of this condition —
  see the note on it above; adding a template-drift check would be a
  SECOND staleness condition, which is out of scope by design.

  `unknown`, with a reason, whenever the question cannot be answered at
  all: no git history, not a repository, or an absent pinned commit —
  reusing `implementation_cli.py`'s own `prior_work_state()`
  `recordStatus: "unavailable"` → `unknown` discipline, never letting an
  unanswerable record pass for a clean one. `unknown` is never rendered as
  `fresh`: absence of evidence is not evidence of freshness, and the two
  are separate branches in `_staleness_for()`, neither one falling back to
  the other.

  `clonePaths` is validated again inside `read()`, through the SAME
  `validate_clone_paths()` `generate_job()` already calls at generation
  time (including its optional `target` argument for the symlink-escape
  check) — never a second, parallel validator. The target a staleness
  check runs `git` against is derived structurally from `job_dir` itself
  (`<target>/tools/<service>/<job-name>/`, exactly as
  `resolve_destination()` builds it), not accepted as a second argument.

  `read()` has its own `_run_git()` — a SEPARATE single composition point
  from `assets/runner_bootstrap.py`'s own `_run_git()` (the two modules
  share no import), with the exact same discipline: `shell=False`, list
  argv, a `PATH`-only env allowlist, an explicit timeout, and `cwd` always
  the caller's already-resolved target — never `git -C` applied to a raw,
  unresolved argument. A pinned commit carrying shell metacharacters
  reaches this argv as one element and is never evaluated by a shell.

  Every job-folder-touching command that exists today routes through
  `read()` and reports its `staleness` alongside whatever else it already
  reports: `generate-job`'s own CLI output, `submit`, `status`, `fetch`
  (both its early "not complete yet" return and its final one), and
  `reconcile`. `remote_cli._job_folder_staleness()` is the one place that
  decides WHETHER a given entrypoint has a job folder to route through at
  all — `None` for the legacy shape (no job folder exists) and for a
  `run-config.json` `read()` cannot make sense of, the same tolerant
  "falls through cleanly" rule `product_for()`'s own narrower run-config
  lookup already applies one step up, so an already-tolerant command never
  became stricter just because staleness reporting was added beside it.
  `poll` is deliberately NOT routed: it receives only `--submission-id`
  and must not learn the worker or the job, so it has no job folder to
  route through in the first place. `readiness` (see below) now routes
  through this same `read()` too, never a second staleness computation of
  its own. Probe's own `remoteExecution` fact does not exist yet (a later
  slice builds it); once it does, it will route through `read()` the same
  way.
