- `scripts/jobfolder.py` — `generate-job`, driven through `remote_cli.py`
  the same way every other command is: `remote_cli.py` loads it as a
  sibling module (`JOBFOLDER = _load_sibling(...)`) and its CLI parser gains
  a `generate-job` subcommand. `generate_job()` builds
  `<target>/tools/<service>/<job-name>/` — `run-config.json`,
  `runner.ipynb`, and one adapter-supplied metadata file — from
  target-supplied values (`--service`, `--job-name`, `--product`,
  an optional `--commit`, `--repo-url`/`--repo-ref`, `--clone-path` repeated,
  `--run-module`/`--run-function`/`--run-kwargs`, an optional
  `--smoke-module`/`--smoke-function`/`--smoke-kwargs`, and an optional
  repeatable `--smoke-required-evidence` — see "Smoke" below for what that
  last one is for) plus one adapter
  registry call: `ADAPTER.resolve_metadata(service)(run_config)` returns an
  opaque `(filename, text)` pair this module writes without ever learning
  what either means — the same registry `adapters/kaggle.py` already
  registers `assemble_metadata` under (see above). `--target` is resolved
  first, and `resolve_destination()` derives the job folder's path from
  that resolved value and refuses outright when the result does not stay
  under `target` — the guard against a crafted `--service`/`--job-name`
  (`../../etc`, say) writing outside the target repository. `run-config.json`
  is written first inside a `<job>.partial/` staging directory, then
  `runner.ipynb`, then the metadata file, and only a fully-written
  `.partial/` is ever renamed into place with `os.replace` — a half-written
  job folder cannot exist. Regeneration (`--regenerate`) replaces an
  existing job folder the same way, via a double-rename (existing folder
  aside under a fresh unused name, new folder into place, aside folder
  removed only after that second rename actually succeeds) so `destination`
  is always either the old folder or the new one, never neither and never a
  mix. A leftover `<job>.partial/` from a previous failed generation is
  reported and refused, never read as a job folder. `run-config.json`'s
  schema is validated both when `generate_job()` builds one and by a
  standalone `validate_run_config()` any future reader can call again;
  `clonePaths` is validated structurally at generation (non-empty, no
  absolute path, no `..`) by `validate_clone_paths()`.

  **A run declares one of two shapes, and a notebook is one of them.**
  `run` (and `run.smoke`) is a UNION: either a `module`/`function` pair or
  a `notebook` path, never both and never neither. `jobfolder.
  run_block_kind()` is the single judge, and it is re-run on every READ,
  so a job folder that acquired a shapeless or double-shaped block any
  other way — hand-edited, written by an older generator, copied between
  machines — is refused at `submit`, the decision point that spends the
  quota. Declared at the CLI as `--run-notebook`/`--smoke-notebook`
  (`--run-module` therefore lost `required=True`; the refusal for
  declaring no shape at all moved into `run_block_kind()`, where both
  shapes are visible and argparse's own error could not have named the
  second one).

  **Why the notebook shape exists.** A callable that documents itself as
  *"exactly what the pilot notebook's own cells run"* is an assertion
  nothing checks, and it has already drifted: the notebook gained a
  second pass, the callable did not, and what a pilot validated stopped
  being what a worker would run while the docstring still claimed it was.
  A job that names the notebook itself cannot drift from it. **The
  callable shape stays reachable**, deliberately — a worker asked to
  settle one question is legitimately a function call, and some entries
  cannot be named by a `module`/`function` contract at all. This adds a
  way to send a notebook; it removes nothing.

  **A notebook is an entry to the import cross-check too.** Nothing
  imports a notebook, so `resolve_clone_paths()`'s module queue can never
  reach one; `entry_notebooks` seeds it by path instead, parsing the
  notebook's code cells (`notebook_code_source()`, which drops `%` magic
  and `!` shell lines — a named transformation, not a silent tolerance:
  `%run other.ipynb` reaches nobody) and walking every import they make
  through the identical machinery a module's imports go through. Without
  it, a notebook importing a package no `--clone-path` declares generated
  cleanly, pushed, and died in the kernel with `ModuleNotFoundError`
  after the quota was spent — the failure the module-side cross-check was
  built to close, left open on the one entry the pilot actually
  validated. A notebook never becomes a `computed` clone path of its own:
  it is not a module and maps to no package directory, and whether it is
  DELIVERED is the `declared-notebook-reachable` condition's question,
  asked of the pin.

  **The run notebook is cloned on its own.** `generate-job` appends every
  `--run-notebook`/`--smoke-notebook` that no declared `--clone-path`
  covers to `clonePaths` as the notebook FILE itself
  (`jobfolder.with_entry_notebooks()`), so the notebook needs no
  `--clone-path` and only it enters the pin's staleness check. Declaring
  the whole folder instead (`--clone-path <Name>/Notebooks`) still works
  and is kept exactly as declared, but it makes EVERY notebook in that
  folder part of the pin: re-running and committing an unrelated notebook
  there (a report, say) stales the job (`pin-is-head`) and sends it back
  through smoke, proposal, offer and gate. A declared path is never
  dropped or narrowed. `git sparse-checkout set` delivers a file path in
  both modes (cone mode, the default since git 2.37, also brings the
  notebook's sibling files at the same pinned commit; they never enter
  staleness).
  `runnerTemplate` records each runner asset's path and sha256 as inert
  provenance — deliberately not a drift check; adding one would be a second
  staleness condition, out of bounds for this skill (see design #744
  section 2).

  **The pin conditions.** Before any of that — before clone paths are
  even resolved, before a byte is written, before any quota is spent — the
  pin goes through every condition in the table below. They live in ONE function,
  `jobfolder.verify_pin_preconditions()`, and both decision points call it
  and nothing else: `generate-job`, which writes a job folder, and
  `submit`, which spends remote quota. One word differs between the two
  calls — the one that appears in the refusal. The order below is the
  contract, and it is cheapest-first: the local, instant questions come
  before the one that reaches a network. The first failure refuses; nothing is
  written, nothing is submitted, no ledger event is appended.

| # | id | Condition | Enforced at | Refusal names |
|---|---|---|---|---|
| 1 | `clean-worktree` | The working tree is clean over the declared clone paths — `git status --porcelain`, so an untracked file counts and an ignored one does not. Not a repository, or no commits, refuses too. | `generate-job`, `submit` | Every offending path, and `git add`/`git commit`/`git restore` as the remedy |
| 2 | `pin-is-head` | The pin is HEAD, or nothing changed between the pin and HEAD under the declared clone paths. `unknown` refuses as firmly as `drift`. | `generate-job`, `submit` | The changed clone paths, the pin and HEAD, and git's own message |
| 3 | `declared-paths-exist` | Every declared clone path exists at the pin — `git cat-file -e <pin>:<path>`, asked of the pin and never of the working tree. `sparse-checkout` accepts a path the tree does not contain and fetches nothing for it, silently. | `generate-job`, `submit` | Every absent path, and that the remedy is committing them and pinning the commit that carries them |
| 4 | `declared-notebook-reachable` | Every notebook the run block declares (`run.notebook`, `run.smoke.notebook`) is covered by a declared clone path (generation adds an uncovered notebook as its own clone path) AND exists at the pin — `git cat-file -e <pin>:<notebook>`. Nothing imports a notebook, so the import cross-check has no representative for it and `sparse-checkout` reports nothing for a path its patterns do not cover. A job declaring no notebook passes through untouched. | `generate-job`, `submit` | Every notebook no clone path covers, every notebook absent at the pin, and the remedy for each |
| 5 | `pin-published` | The declared remote can serve the pin — `git fetch --dry-run --depth 1` from a scratch repository. Credentialless that probe is anonymous; with `--repo-credential` it authenticates through the staged askpass material (see the Colab environment block) and an SSH-shaped `--repo-url` refuses by name. `generate-job` refuses any SSH `--repo-url` before this probe, credential or not. Skipped, and only this condition, for a job that carries a code bundle (`--code-bundle`): its runner never clones. | `generate-job`, `submit` | The commit, the remote URL, the missing push addressed to `--repo-ref`, and git's own message |

  **Why the `clean-worktree` condition exists, and why it is `status` and not `diff`.**
  `resolve_clone_paths()` walks the WORKING TREE. Without this condition
  generation validated bytes the runner would never receive: a brand-new
  `run_search.py` that was never `git add`ed satisfied the import walk
  happily and was simply absent from the commit the runner clones, and the
  job died in the kernel with `ModuleNotFoundError` after quota was spent.
  `git diff` cannot catch that — it enumerates changes to *tracked*
  content, so an untracked path is outside its domain by construction. The
  pathspec is what keeps generation possible at all, since `generate-job`
  writes its own untracked output under `<target>/tools/`.

  **Why the `pin-is-head` condition refuses here and only reports at `read()`.** It is
  the same verdict, from the same one computation
  (`jobfolder._staleness_for()`), consumed two ways on purpose: it
  **refuses at a decision point** and **only reports** at `read()`.
  Reading is an observation — refusing there would make a drifted job
  folder unreadable, which is the one state where reading it matters most,
  and `status`, `fetch` and `reconcile` would lose the ability to say what
  is wrong. Refusing belongs where something irreversible is about to
  happen. For a long time only the reporting half existed, and a job
  folder pinned to code that had already moved on was generated, submitted
  and run with the drift printed beside the submission id like weather.

  **`--commit` is optional, and defaults to HEAD.** Omit it and the pin is
  the target's HEAD; stdout reports the commit and `commitSource:
  default-head`, so you can see what was pinned without opening the job
  folder. That source is stdout only — it describes how you typed an
  argument, not a fact about the job, and `run-config.json` records facts
  about the job. The default is safe only because of the `clean-worktree`
  and `pin-is-head` conditions: HEAD is the code that was validated
  precisely because the tree is
  clean over the clone paths and the pin is that commit. It is resolved
  locally, with `git rev-parse HEAD`, and never from the remote — the
  remote's tip was measured to be older than the entrypoint the operator
  needed, so a remote-derived default would pin code older than yours,
  pass every local check and die in the kernel after quota is spent. An
  explicit `--commit` is never substituted, discovered or overridden, and
  meets every pin condition the same way.

  **No escape hatch.** There is deliberately no dirty-tree escape hatch:
  no flag accepts a dirty tree, a drifted pin or an unpublished commit,
  and none will be added.
  Every refusal names the exact commands you can run and stops there: the
  tool never commits or pushes on your behalf, and never stages, stashes,
  resets or fetches into your repository either. A commit message is a
  human artifact, and an automatic commit poisons the very history later
  used to say which code produced which number.

  **The reachability probe** — the `pin-published` condition in detail. `generate-job`
  refuses a `--commit` the declared
  `--repo-url` cannot serve. `git cat-file -e` proves only that the pin
  exists in the checkout you are standing in, which is never in doubt and
  is not the question; the runner clones a *remote* and checks the pin out
  inside the kernel, so an unpushed pin fails there, after quota is spent.
  `git ls-remote <url> <sha>` cannot answer it either — `ls-remote` matches
  ref *names*, so a bare 40-hex pin comes back empty with exit 0 whether or
  not the remote has it. What answers it is `git fetch --dry-run --depth 1
  <url> <sha>`, whose exit code is the remote's own upload-pack either
  serving the commit or refusing it with `not our ref`.

  Three properties of that probe are load-bearing, and each was learned by
  getting it wrong first:

  1. **It runs in a scratch repository, thrown away afterwards — never in
     your repository.** A repository that already holds the pin answers the
     request from its own object store without contacting the remote at
     all, and the repository you ran `generate-job` from always holds the
     pin you just committed. The first version of this check asked from
     there and therefore passed for every pin anyone could write.
  2. **`--depth 1`, matching what `assets/runner_bootstrap.py` fetches.**
     The probe is only meaningful if it is the runner's own operation.
     `--dry-run` suppresses ref updates but not object transfer, so a
     full-depth probe would pull unbounded history on every generation —
     and running any depth inside your repository would leave those objects
     there (12.8 MiB per generation, measured against this project's own
     remote).
  3. **It is unauthenticated by default — and, with `--repo-credential`,
     it authenticates exactly because the runner will.** Credentialless,
     the child's environment is built from an allowlist that admits
     `PATH`, proxy configuration and the trust store, and admits no
     credential helper, no agent socket and no `HOME`;
     `runner_bootstrap.py` clones with no credential step either, so a
     probe that authenticated would pass jobs whose runner can never
     clone the repository — the same defect one layer up. An SSH
     `--repo-url` (scp-shaped `git@host:o/r.git`, `ssh://`, `git+ssh://`,
     `ssh+git://`) is refused by `generate-job` before any git call, naming
     the rule and the `https://` alternative: the runner's clone has no SSH
     agent and no key, so no job generated from it could clone. `submit`
     still probes an older job folder's SSH remote like any other and, if
     it fails, the refusal says the probe was unauthenticated so the
     failure is not misread as a local accident. With
     `--repo-credential`, the amendment S3 adds: the credential is
     staged for the RUNNER too (uploaded beside the executor, used by
     `clone_repo()`'s clone) and both transports are pinned to
     `https://` — with a credential, only `https://` remotes are
     admissible, an SSH-shaped remote refuses by name, and every other
     scheme refuses naming the rule. The credential value itself rides
     `_run_git()`'s `extra_env`, a per-call channel separate from the
     allowlist above, which this route never widens.
  4. **It owns its own time budget, `PIN_PUBLISHED_TIMEOUT_SECONDS` (240s)
     — a SEPARATE constant from `GIT_TIMEOUT_SECONDS` (120s), never the
     same one reused (Finding 4 case A).** That local budget times the two
     nearly-instant, purely-local calls elsewhere in this module
     (`rev-parse`, `cat-file -e`); this probe is the one call that
     transfers real bytes over the network, and measured against the live
     remote this skill targets, 12.4 MiB on a slow link took 209s once and
     27s on an identical re-run of the SAME commit. A shared 120s budget
     once made the verdict track the LINK, not the pin: the slower run
     reported the commit as "not pushed" from transfer time alone — a true
     measurement producing a false conclusion. 240s (~1.15x the measured
     worst case) is picked from that measurement, not invented.

  The refusal names the commit, the remote, the missing push addressed to
  `--repo-ref`, and carries git's own message. Failure to create or
  initialise the scratch repository refuses on that same path: a question
  that cannot be asked is never reported as a clean answer. Nothing is
  written into your repository by the probe — no ref, no `FETCH_HEAD`, no
  object — and the tool never commits or pushes on your behalf.

  **The refusal also states how much the recommended push would carry,
  when that can be known from your own clone's cache — never from the
  network.** Once the probe above has already failed for any reason
  other than its own timeout, a second, purely local reader asks one
  further question: how far is the pin beyond the last state *your
  clone* recorded for the declared remote? It reads only `git config`,
  `git rev-parse` and `git rev-list --count` against your own
  repository — never `ls-remote`, never a fetch, no bytes moved and no
  connection opened — and it owns its own small time budget,
  `PIN_WEIGHT_TIMEOUT_SECONDS`, a THIRD constant distinct from both
  `GIT_TIMEOUT_SECONDS` and `PIN_PUBLISHED_TIMEOUT_SECONDS`. The refusal
  this produces takes exactly one of two shapes:

  - **Measured** — your clone has a remote-tracking ref
    (`refs/remotes/<name>/<branch>`) whose configured URL is an exact,
    byte-for-byte match of the declared `--repo-url`. The refusal then
    states the exact commit count between that cached ref and the pin,
    and still names the push-and-pin remedy. That count is exact about
    your clone's cached record of the last fetch — it is **not** a live
    read of the remote, so it makes no claim about the remote's actual
    state right now, and no claim about how much remains to be pushed.
  - **Unmeasurable** — anything less than an exact URL match (a
    different scheme, a trailing `.git`, an SSH form naming the same
    host as an HTTPS form, two remotes sharing one URL, no matching
    remote at all, or a matching remote with no tracking ref yet)
    resolves to unmeasurable, on purpose: this tool never normalises or
    guesses at a URL match, because a number anchored on the wrong
    remote would look measured and would not be. The refusal states what
    is known and prescribes no remedy from a measurement that was never
    taken.

  **A timeout is refused through its own, separate message, never folded
  into the one above.** `_run_git()` raises `GitTimeoutError` (a distinct
  `JobFolderError` subclass) for an expired timeout; `_verify_commit_reachable()`
  catches it in its own branch and says the question could not be finished
  asking, which is NOT the same fact as the remote answering no — the two
  must never share a message, or a slow-but-published pin reads exactly
  like an unpublished one.
