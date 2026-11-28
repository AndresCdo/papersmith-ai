## Environment

**This skill's own Python is stdlib-only except one named driver script.**
The prior sentence here claimed a floor this section no longer defends and a
packaged-client absence this driver script disproves; both are retired
outright, not softened into a paraphrase that would leave the same claim in
different words. Every module here — the ledger, the adapter seam, the packer, `remote_cli.py`,
`jobfolder.py`, the runner assets — imports nothing beyond the standard
library. The one exception is `adapters/kaggle_driver.py`: it imports
`kagglesdk`, this repository's own `requirements.txt` pins at
`kagglesdk==0.1.37` (see the credential-transport table above) — a
STANDALONE distribution since 2025-07-11, not vendored inside the `kaggle`
CLI; that claim
was true of the retired `kaggle==1.7.4.5` and does not carry forward — and
it is the ONLY file in this skill permitted to import it. Nothing
else in this skill needs it: the ledger, the packer, the seam and every
command that only reads them run with no packaged client installed at all.
But `submit`, `poll`, `fetch` and `smoke` all end at that one driver script,
so on an interpreter that cannot import `kagglesdk` they cannot start.
`kagglesdk==0.1.37` itself declares `Requires-Python: >=3.11`.

**No enforced minimum Python version in THIS skill's own code — the
driver's own selftest gates, never a version number.** This skill declares
no `python_requires` and holds no version floor anywhere in its own code;
what actually gates is `kaggle_driver.py selftest`, run against the exact
interpreter that will invoke it (`sys.executable`, inherited from the
calling adapter process). It reports whether `kagglesdk` imports under
that interpreter and, if it does not, refuses by name — the interpreter
path and the exact install command — rather than asserting a version
nothing checks (`test_driver_selftest_imports_kagglesdk`). Measured on
this machine: `kagglesdk==0.1.37` is installed and importable under this
forge's own `.venv` (Python 3.12.13); it requires >=3.11 as its own
declared floor, which is a fact about the DEPENDENCY, not a floor this
skill's code enforces on its own — whichever interpreter a given machine
actually resolves `sys.executable` to is the one the selftest must pass
under, empirically, never a version this skill's own code promises in
advance.

Check pip's own note about where it put the driver's dependency: if that
directory is not on the resolving interpreter's import path, the package is
installed and still unreachable, which reads exactly like not having
installed it. A backend that cannot be found refuses by name and says this —
see `KaggleAdapter._run` and `kaggle_driver.py`'s own import-time refusal —
rather than surfacing a raw traceback and leaving a reader to guess.

**The Colab backend (`adapters/colab.py`).** Installed as the service's own
headless CLI, pinned exactly:

```
uv tool install --force --python 3.14 "google-colab-cli==0.8.0" --with "jupyter-kernel-client<1"
```

The pin is not decorative: `google-colab-cli` 0.6.0 with
`jupyter-kernel-client` 1.x crashes every `exec` (`AttributeError: module
'jupyter_kernel_client' has no attribute 'KernelClient'`; upstream #94), and
0.8.0 itself requires `jupyter-kernel-client==0.9.0`, which the `--with`
constraint still admits. The adapter shells out to `colab` on `PATH` by
default; a non-default location can be supplied as `colab_executable` when
constructing `ColabAdapter` directly.

The pin is 0.8.0, the version a paper workspace runs live. Read from its
own `--help` and installed source: `new`, `exec`, `upload`, `download`,
`install`, `status`, `stop` and `sessions` keep the flags the adapter
passes; `new --gpu` accepts T4, L4, G4, H100 and A100; and the hidden
`keep-alive` command 0.6.0 shipped is gone (its commands are download,
drivemount, edit, exec, install, log, ls, new, pay, repl, restart-kernel, rm,
run, sessions, ssh, status, stop, upload, url, usage and version), so the
adapter no longer spawns one.

Authentication is the CLI's own oauth2 copy-paste ritual, and the adapter
never reads what the CLI stores: the CLI's own child process resolves its
sign-in from the `HOME` the adapter forwards, and no module above the seam
learns a path to it. Where it lives depends on the version. 0.6.0 keeps the
token at `~/.config/colab-cli/token.json`. 0.8.0 keeps it in a Python
keyring (service `google-colab-cli`), migrates and deletes a legacy
`token.json` on first use, and writes no `token.json` at all. Because the
child gets only `PATH` and `HOME` (no `DBUS_SESSION_BUS_ADDRESS`), the
keyring cannot reach a desktop Secret Service and falls back to the file
backend under that `HOME` (`~/.local/share/python_keyring/`), so one
owner's sign-in stays inside their own `configDir`. The global
`--config PATH` flag names the session state FILE (`sessions.json`) only —
it never moves the sign-in. No OAuth client file is needed: the CLI ships
Google's public installed-app client (`colab_cli/oauth_config.json`) and
uses it whenever `~/.colab-cli-oauth-config.json` does not exist; its
copy-paste redirect is registered to that client, so substituting your own
client would break the flow (`redirect_uri_mismatch`, per the CLI's own
`auth.py`).

**Signed in, one definition.** `preflight`'s account check
(`ColabAdapter.account_check`) and `smith colab status` agree on what
"signed in" means: `colab sessions`, run under the owner's `HOME` and
`--config` with the allowlisted environment and stdin closed, exits 0. The
adapter takes the existence of `token.json` as a fast path (one stat, never
a read), so a 0.6.0 sign-in needs no subprocess; without it (every 0.8.0
sign-in) the probe decides. The probe's output, which carries a consent URL
when the owner is signed out, is discarded unread.

**Team accounts: one worker per owner.** When
`<workspace>/.papersmith/team.json` declares Colab accounts, the adapter
exposes one worker per owner, `colab:<owner>`, and runs every child for
that worker with `HOME=<configDir>` (the owner's own state directory)
plus `--config <configDir>/.config/colab-cli/sessions.json` — still only
`PATH` and `HOME` are forwarded. It reads three fields per member
(`owner`, `accounts.colab.tier`, `accounts.colab.configDir`), checks that
the directory exists with mode 0700, and never opens anything inside it.
It refuses a registry that is not schema 1, an owner listed twice, an
unknown tier, a relative `configDir`, and the same `configDir` under two
owners. With no registry (or one declaring no Colab account) the single
`colab` worker on the operator's own `HOME` is unchanged. Each owner signs
in once, on their own Google account, in a terminal:

```
mkdir -p -m 700 ~/.config/papersmith/colab/<owner>
HOME=~/.config/papersmith/colab/<owner> colab \
  --config ~/.config/papersmith/colab/<owner>/.config/colab-cli/sessions.json sessions
```

The CLI prints an authorization URL; the owner opens it, approves, and
pastes back the code Google shows. `--auth adc` (Application Default
Credentials) also resolves from `HOME`, so it isolates per owner the same
way.

The team rule, enforced at the adapter: one account per person, and a
`free` account is never a worker of a split campaign. The Colab FAQ
(https://research.google.com/colaboratory/faq.html, verified 2026-10-25)
disallows "using multiple accounts to work around access or resource usage
restrictions" on every managed runtime and, on free runtimes without a
positive compute-unit balance, "running distributed computing workers". So
a submission carrying campaign `units` on a free worker refuses by name,
citing that rule, before any CLI call; a single send (interactive work or
a proof-of-concept pilot) on a free worker is allowed; a campaign whose
units land on `pro`, `payg` or `enterprise` workers is allowed.
`workers()` lists free accounts first, so a campaign that would place a
unit on one refuses at its first assignment, before any paid account has
launched. `ColabAdapter.campaign_refusal(worker)` returns that reason (or
`None`) without a subprocess, for a planner that wants to exclude rather
than refuse. The declared capacity counts distinct owners on paid tiers.

GPU variants by tier: `colab new --gpu` accepts `T4`, `L4`, `G4`, `A100`
and `H100` (0.7.5 and 0.8.0 help). Expect `T4` on a free account and `L4`,
`G4`, `A100` or `H100` on paid compute; the FAQ itself names no models —
free access to GPUs "is heavily restricted", premium GPUs come with a paid
plan "subject to availability", and the types "vary over time". The
adapter maps `sm_75 → T4`, `sm_80 → A100`, `sm_89 → L4` (Ada Lovelace),
`sm_90 → H100` and `sm_120 → G4` (RTX PRO 6000 Blackwell)
(`COLAB_ACCELERATOR_VARIANTS`); any other declared architecture is refused
by name. The VM-side `check_accelerator()` compares architectures by name
against the installed torch build's arch list, so an `sm_89` or `sm_120`
job also needs a torch build that lists that architecture (CUDA 11.8+ for
`sm_89`, 12.8+ for `sm_120`).

**A Colab job asks for a GPU by default.** The adapter registers its own
default accelerator, `cuda` with `sm_75` (`COLAB_ACCELERATOR_KIND`,
`COLAB_ACCELERATOR_ARCHITECTURES`), the same way the Kaggle adapter does, so
`generate-job` with no `--accelerator-*` flags writes that block and `submit`
passes `--gpu T4`. Before this, a from-zero Colab job carried no block, got no
`--gpu`, and ran on a CPU runtime without a word. Because the block is
declared, the VM-side `check_accelerator()` refuses a runtime that arrives
without CUDA (its arch list is empty), so the smoke fails and `readiness` stays
`false` instead of counting a CPU rehearsal as ready. Pass
`--accelerator-kind cuda --accelerator-architecture sm_80` (or `sm_89`,
`sm_90`, `sm_120`) to ask a paid account for an A100 (or an L4, H100, G4).

**CPU-only jobs.** The GPU default stays for compatibility, and it is a
default, not a measured choice: `remote-parallelism plan` decides from the
timing record whether a CPU-only session, a GPU, or the local machine runs a
stage. When it recommends a CPU-only remote session, `generate-job
--accelerator-kind cpu` (no `--accelerator-architecture`) writes the block
`{"kind": "cpu", "architectures": []}`: Colab's `new` then gets no `--gpu`, and
Kaggle's `kernel-metadata.json` carries `enable_gpu: false` and no
`machine_shape`, which `submit` leaves as read. A service whose adapter does
not declare a CPU-only session (`ADAPTER.register_cpu_only`) refuses the flag
at generation, naming the service. A generation without the flag writes
byte-identical files.

Sessions are expensive and idle-reclaimed, so release is part of the flow,
not housekeeping: `fetch` stops a session only AFTER the manifest has
landed AND the run is terminal; nothing holds a session through a long run
(the pinned CLI has no keep-alive command, so the adapter spawns none, and
whether the service idle-reclaims a VM whose kernel is idle while the
detached executor runs is untested live: the executor's running manifest and
`fetch`'s kept snapshots are what survive a reclaim); a released or expired
session is simply gone, and the operator's own `colab stop -s <name>` is
the manual exit. When you are done with a session, stop it — an abandoned
one burns the account's capacity until the service reclaims it.

**Fetch as soon as the run is terminal.** Once the executor exits, the session idles
and the service reclaims it, taking every result with it (`poll` then
answers `unknown`, `session not found`). Whoever waits on a Colab run fetches
in the same loop that sees `complete`, never later.

What of this rule the code holds, and what it does not: releasing the session
after completion is verified in code, since `fetch` stops it only after every
manifest file is local and only when `status.json` exists
(`test_colab_fetch_stops_session_only_after_terminal_status`, and the
round-trip test's download-before-stop order). Unverified: nothing fetches on
its own when a run turns terminal, so a prompt fetch rests on whoever polls,
and the delay after which the service reclaims an idle session was never
measured.

**The manifest is kept current during the run.** The executor rewrites
`files.json` every `MANIFEST_REFRESH_SECONDS` (60 s) while the notebook
executes, atomically (`files.json.tmp`, then a rename), so a fetch of a
session still running, or one whose process died before `status.json`,
downloads every file already written and reports it `complete=False`.
Fetching periodically during a long run is what saves a reclaimed one:
each such fetch keeps a snapshot under `partial/`, and a later fetch that
finds the session gone records the last snapshot (see "Sessions,
checkpoints and resume").

**Never read, copy or print `~/.config/colab-cli/sessions.json`.** It
carries a live per-session access token beside each session record
(measured in spike S0), which makes it credential-grade: every session fact
this skill uses comes from the CLI's own stdout instead.

**Private repositories: `--repo-credential` (both `submit` and
`generate-job`).** It names a token file; only backends that declare
`REPO_CREDENTIAL_CARRIER` accept it (the Colab adapter does), and with it
only `https://` remotes are admissible — an SSH-shaped remote refuses by
name, because the runner's clone has no SSH agent and no key, and every
other scheme refuses naming the rule. The reachability probe authenticates
through the same staged material the runner's clone uses, so a pass means
the RUNNER can clone. The bytes are read at exactly one expression per
site, never appear on argv, in `run-config.json`, in the job folder or in
the ledger, and the staged material is deleted on the VM after the run.
Credential or not, `generate-job` refuses an SSH `--repo-url` (the
runner cannot clone over SSH): declare `https://`, or a local path for a
local rehearsal. A credential is never embedded in `--repo-url` itself: a URL carrying a
user, password or token before `@` (a bare SSH login such as
`git@host:o/r.git` excepted) is refused before any git call or write, and
a job folder whose `run-config.json` carries one is refused on every read,
without the refusal echoing the URL.

**Private repositories without a credential: `generate-job --code-bundle`.**
A service whose runner cannot be handed a repository credential at all ships
the code instead: its adapter class declares the optional capability
`CODE_BUNDLE_MAX_BYTES` (the Kaggle adapter does, 786,432 bytes — a
conservative bound, since the service documents no size limit for a pushed
notebook's source; 768 KiB of gzip is about 1 MiB of base64 in the cell).
With `--code-bundle`, generation takes the declared clone paths (plus the
run/smoke notebook) from the pinned COMMIT with `git archive` — never the
working tree, so an untracked or ignored file such as a token never enters
it — gzips them with a fixed mtime (the same pin always yields the same
bytes), writes `code-bundle.tar.gz` beside `run-config.json` and records
`codeBundle: {file, format, sha256, bytes}` there. The remote is never asked:
no published-tip default and no `pin-published` probe, while every local
condition (clean worktree, pin is HEAD, declared paths exist) still refuses
as always; no credential is read, and `--repo-credential` together with
`--code-bundle` refuses `CODE_BUNDLE_WITH_REPO_CREDENTIAL` before anything is
read or written. `submit` checks the file against the recorded sha256 and
rebuilds the bundle from the pin, comparing their files, before anything is
uploaded; the backend writes its bytes into the pushed notebook, and the
runner verifies the sha256 again and unpacks into the same clone directory
instead of cloning, refusing an entry that is absolute, carries `..`, lies
inside a `.git` directory, is a link or special file, or lies outside the
declared clone paths. It then writes `<clone>/.git/HEAD` holding the pinned
commit, the shape a detached clone leaves, so a notebook's repository-root
cell proves the root at `FORGE_CLONE_COMMIT` exactly as for a clone (and
still refuses any other commit). `bootstrap.json` and the run record the same
pinned `commit` as a cloned job, so smoke and readiness verdicts read identically,
and the job goes stale exactly when a cloned one would (a clone path changed
after the pin). Without `--code-bundle` nothing changes. A bundle honors the
commit's own `.gitattributes` `export-ignore`/`export-subst` under a clone
path. Refusals: `CODE_BUNDLE_NOT_CARRIED`, `CODE_BUNDLE_TOO_LARGE`,
`CODE_BUNDLE_UNSAFE_ENTRY`, `CODE_BUNDLE_MISMATCH`,
`CODE_BUNDLE_WITH_REPO_CREDENTIAL` (see "Refusal codes").

A second backend brings its own answer to this section: nothing above the
adapter seam knows a service exists, so nothing above it knows what a service
needs.
