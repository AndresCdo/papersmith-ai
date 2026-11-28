- `scripts/adapters/kaggle.py` — the ONE file below the adapter seam allowed
  to name a service. `workers()` reports usernames from kaggle-accounts' own
  sanctioned `list --json` command (run as a subprocess; this module never
  opens kaggle-accounts' own credential file itself, directly or otherwise),
  each stamped with this service's own documented per-worker allowance
  (`KAGGLE_WORKER_CAPACITY`, a module constant, explicitly not a universal
  one). `submit`/`poll`/`fetch`/`cancel`/`list_active` shell out to
  `adapters/kaggle_driver.py` — the ONLY file in this skill permitted to
  import `kagglesdk`, invoked as a child process the same way this adapter
  used to invoke the `kaggle` CLI directly: `shell=False`, list argv, an
  env built from an allowlist (`PATH` plus, when a credential is involved,
  `KAGGLE_API_TOKEN`), and an explicit timeout on every call; a non-zero
  exit or an expired timeout is a refusal (`KaggleAdapterError`), never a
  fabricated `Status`, `Submission` or `Fetched`.

  **Team accounts: only owner-mapped Kaggle accounts are workers.** When
  `<workspace>/.papersmith/team.json` maps at least one owner to a Kaggle
  username (`accounts.kaggle.username`), `workers()` returns only the
  accounts kaggle-accounts lists whose username an owner maps — one per
  owner. Every other listed account stays in kaggle-accounts but is never
  a worker, and `submit` to it refuses before any credential is asked for:
  it is "not mapped to a team owner: one account per person — Kaggle
  staff: 'the one account per person applies to all Kaggle site use'"
  (https://www.kaggle.com/discussions/general/192527, verified
  2026-10-25). Registering a second account under a different email does
  not make it a different person's account. An owner whose mapped
  username kaggle-accounts does not list is reported as not validated and
  yields no worker until that account is taken in and validated.
  `KaggleAdapter.team_report()` returns all three lists (`workers`,
  `excluded` with each reason, `not_validated`), and the declared capacity
  counts mapped workers only. The adapter reads two fields per member
  (`owner`, `accounts.kaggle.username`) and nothing else; it refuses a
  registry that is not schema 1, an owner listed twice, and the same
  username under two owners. With no registry, or one mapping no Kaggle
  account, every listed account is a worker exactly as before.

  **`fetch()` owns its own time budget, `KAGGLE_FETCH_TIMEOUT_SECONDS`
  (1800s) — a SEPARATE constant from `SUBPROCESS_TIMEOUT_SECONDS` (120s),
  never the same one reused.** This is the same finding as
  `jobfolder.py`'s `PIN_PUBLISHED_TIMEOUT_SECONDS` above, in a second
  place. The 120s constant times the control plane — worker listing, the
  submit push, `poll`, `capacity` — where every call is a small request the
  service answers immediately and failing fast is exactly right. `fetch()`
  is the one call that moves bulk bytes, and its SIZE IS DECIDED BY THE
  REMOTE JOB, not by anything this process can see beforehand; measured
  link throughput against this service varies by more than an order of
  magnitude (2.1 MB/s in one measurement, 0.06 MB/s in another). Under the
  shared budget that combination does not merely fail slowly, it
  MISDIAGNOSES: a 256 MB artifact from a completed 75-minute GPU run was
  killed at 120s and read as a broken fetch, exactly as the pin probe's
  slow run once read as an unpublished commit. 1800s is generous at the
  slow end of that range and still BOUNDED — a hung child must still die.
  The refusal names whichever budget actually expired, never the other, or
  the message sends the reader hunting for a limit that was not enforced.
  Both are constructor parameters (`timeout=`, `fetch_timeout=`) so a test
  can inject small values.

  `poll()` translates the
  driver's own reported `KernelWorkerStatus` member name into the seam's
  five-value vocabulary and never passes it through; the raw name goes in
  `Status.detail` only. `CredentialHandle(worker_id, token_path)` is
  the only credential type this adapter accepts, exposes no read method, and
  is consumed at exactly one expression in the whole skill: `_env_for()`
  reads the file that path names and puts its stripped CONTENT on
  `KAGGLE_API_TOKEN` for one child process — the driver's own.

  **The credential travels by value, and that is a trade, not a wording
  change.** The installed client's `_try_fill_auth()` reads
  `KAGGLE_API_TOKEN` and hands it straight to `BearerAuth(api_token)` — by
  value, with no path check of any kind — so a path in that variable becomes
  the literal text of an `Authorization: Bearer` header and authenticates
  nothing. The legacy `KAGGLE_CONFIG_DIR`/`kaggle.json` shape is not an
  escape from that either: it routes an access token (`KGAT...`, the shape
  this skill's credential store issues) through a Basic-auth path it was
  never meant for, and Kaggle answers 401 for every account regardless of
  validity. There is no by-path option left to prefer, so the by-path
  invariant this skill used to claim is spent. What replaces it is narrower,
  structural, and each row below is held to a test rather than to a reader's
  memory.

| # | id | Guarantee | Enforced by | Proven by |
|---|---|---|---|---|
| 1 | `by-value` | `KAGGLE_API_TOKEN` carries the token file's stripped content, never its path — the only shape the installed client authenticates | `_env_for()` | `test_the_env_value_is_the_files_stripped_content_and_never_its_path` |
| 2 | `stripped` | The newline `kaggle-accounts`' `materialize` writes never reaches the header; a newline inside a bearer header is a malformed header, not a credential | `_env_for()` | `test_the_newline_materialize_writes_never_reaches_the_header` |
| 3 | `single-reader` | No module above the adapter touches `token_path` at all, so a credential value has no route into any of them | `_env_for()`, and the absence of the attribute everywhere else | `test_no_module_above_the_adapter_can_reach_the_credential_file` |
| 4 | `fails-closed` | A credential file that cannot be read is a refusal naming the path, never a request sent without one | `_env_for()` | `test_a_credential_file_that_cannot_be_read_is_a_refusal` |
| 5 | `no-empty-bearer` | A credential file holding nothing once stripped is a refusal naming the worker — never an empty bearer header | `_env_for()` | `test_an_empty_credential_file_is_refused_rather_than_sent_as_a_bare_bearer` |
| 6 | `per-process` | Two concurrent submissions for two workers carry two distinct, uncrossed credentials: one fresh env dict per `subprocess.run`, never a shared or process-wide one | `_env_for()`, `_run()` | `test_two_concurrent_submissions_carry_two_distinct_uncrossed_credentials` |
| 7 | `really-concurrent` | The isolation above is proven under genuine overlap, not against two runs that merely happened in sequence | the falsifier's own fake `kaggle`, which records when it started and finished | `test_the_two_submissions_genuinely_overlapped_in_time` |
| 8 | `reached` | Every interception point this driver topology adds — the OUTER double (`kaggle_driver.py` faked on `PATH`) and the INNER double (a recording `requests` transport mounted on the driver's own client session) — asserts a non-zero recorded-call count before any assertion about content; a bypassed double fails rather than passing silently | `_run()`'s subprocess boundary (outer); the driver's own mounted transport in its test fixtures (inner) | `test_outer_interception_reached_count` |
| 9 | `no-sdk-above-the-driver` | `adapters/kaggle.py` names `kagglesdk` nowhere at all — text AND AST, so a live `import` and a docstring mention are both caught, not a reader's promise | `adapters/kaggle.py`'s own source (the absence of the name) | `test_driver_names_kagglesdk_nowhere_in_adapter` |
| 10 | `wire-bearer` | The prepared outbound request carries `Authorization: Bearer <the token's stripped value>`, observed below `BearerAuth.__call__` and above the socket — never a Basic header, anywhere on this path | `kaggle_driver.py`'s `_build_client()` plus the recording `requests` transport mounted on it in its own tests | `test_wire_bearer_header_carries_token_value` |
| 11 | `fetch-origin` | A per-file download sends the stored credential only to a Kaggle origin (`api.kaggle.com`, `www.kaggle.com`, `kaggle.com`, over https); any other host, a signed storage URL included, gets a bare GET, and a redirect that leaves Kaggle drops the credential for every later hop | `kaggle_driver.py`'s `_fetch_file()` | `test_fetch_sends_the_bearer_credential_only_to_kaggle_origins` |

  Rows 8-10 are new to the child-driver topology; rows 1-7 hold verbatim
  under it — the sink is still `_env_for()`, only what reads the value on
  the other end changed (the `kaggle` CLI's `authenticate()` before this
  change, `kagglesdk`'s own `_try_fill_auth()` now). Row 11 retires the
  defensive choice `fetch` used to make for the per-file download URLs
  `list_kernel_session_output` returns: it sent this session's Bearer
  credential to whatever host a URL named, and a URL in a response is no
  authority to send a credential there. Those downloads also follow
  redirects by hand (https only, at most five), give every hop a 10 s
  connect and 60 s read timeout, and stream to disk under one 20 GiB
  budget per fetch. The output listing is paged: `fetch` follows
  `next_page_token` to the last page, and refuses a repeated token or more
  than 1000 pages. Whether Kaggle's own file URLs need the credential at
  all is still unrehearsed against a live account; a rehearsal runs only
  on the user's explicit permission.

  `REQUEST_GPU = True` and `KAGGLE_MACHINE_SHAPE = "NvidiaTeslaT4"` are
  declared here, and here alone in this whole skill — a request, not a
  receipt; what a submission actually ran on is a fact the service states
  at poll/fetch time in `Status.detail`, never assumed from either constant.
  **A named accelerator now reaches every push.** The retired
  `kaggle==1.7.4.5` client could not express one at all: its
  `kernels_push()` read only `enable_gpu`/`enable_tpu`, built its request
  field by field, and the string `machine_shape` occurred nowhere in that
  package, so a `machine_shape` key silently reached nobody and every push
  this skill made before this change ran wherever the service's own
  default draw landed. `kagglesdk` (the current dependency) maps
  `machine_shape` straight onto `ApiSaveKernelRequest`, and
  `kaggle_driver.py`'s own `_METADATA_PASSTHROUGH_KEYS` now carries it
  through. PROVEN LIVE, 2026-08-24: a kernel pushed with
  `machine_shape: "NvidiaTeslaT4"` reached a Tesla T4 and completed, where
  five earlier bare-`enable_gpu` submissions all failed on a drawn P100.
  Which GPU a session receives remains the service's own choice, reported
  like every other fact this skill refuses to guess at — a named request is
  not a guaranteed receipt. `assemble_metadata`
  writes that request, and every other worker-independent field a push
  needs, into a `kernel-metadata.json` template: `machine_shape` (the named
  request), `enable_gpu: true` (kept alongside it, not in place of it — the
  service documents it DEPRECATED in favor of `machine_shape` but a reader
  unfamiliar with the newer field still expects to see it),
  `enable_internet: true` (the generated runner clones over git inside the
  kernel, and Kaggle disables internet by default), `language`,
  `kernel_type`, `is_private`, and a `title` derived from the job's own
  name. `id` (`<owner>/<kernel-slug>`) and `code_file` are written BLANK —
  no worker is assigned at `generate-job` time, and the same job folder
  pushed to five different accounts needs five different `id` values, so a
  static file written once cannot hold it. `assemble_metadata` is
  registered under `ADAPTER.register_metadata("kaggle", ...)`, the second
  registry `adapter.py` exposes. `KaggleAdapter.submit()` refuses, before
  ever shelling out to `kernels push`, when `job.run_config` is non-empty
  (a generated job) and `kernel-metadata.json` is absent beside the
  entrypoint — an empty `run_config` is the legacy shape and is never
  checked, which is what keeps the credential-sentinel test's legacy-shaped
  `cmd_submit` call passing unchanged. When the metadata file IS present,
  `submit()` completes it — filling in `id` from `job.worker` and the
  entrypoint's own slug, and `code_file` from the entrypoint's own
  basename — inside a STAGED COPY of the job folder in a temp directory,
  and pushes that copy; the versioned `kernel-metadata.json` inside the
  job folder itself is only ever read, never rewritten, so a second push
  to a second worker starts from the same pristine template. This
  completion is driven by the metadata file's own presence, not by
  `run_config`: `cmd_submit` only ever sets `run_config["mode"] = "smoke"`
  for a smoke run, so an ordinary (non-smoke) job-folder submission
  reaches `submit()` with an EMPTY `run_config`, same as the legacy shape
  — the metadata file's presence is what distinguishes them. `cancel()`
  refuses explicitly: Kaggle's own CLI documents no single-kernel cancel
  operation, and this adapter does not guess at an unofficial one.

Every `remote_cli` command a user would invoke (`submit`, `status`, `poll`,
`fetch`, `reconcile`) exists today. `submit`/`poll`/`fetch`/`reconcile` are
exercised in this skill's own test suite against both a `FakeAdapter` and
`adapters/kaggle.py` (the latter only ever against a fake `kaggle`
executable — no test in this suite reaches the network or a real account).
