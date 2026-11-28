### The remote-execution seam — which subcommand answers which reported state

This flow reports remote-execution states and runs none of the commands that
resolve them. That is the right division — `probe` and `verify` read and never
send — but it left a reader told to wait, or told a ledger had drifted, with no
name to type. The commands belong to the forge's `remote-execution` skill; what
belongs here is which reported state routes to which one:

| Subcommand | The reported state that routes here | Applicable flags | Where the flags are documented |
| --- | --- | --- | --- |
| `submit` | None. This flow offers a campaign to a human and never sends one itself | `--backend`, `--entrypoint`, `--target` | the `remote-execution` skill |
| `status` | `remoteExecution` on any target: it folds the same ledger `probe` reports, for when you want it fresher than the last read | `--entrypoint`, `--target` | the `remote-execution` skill |
| `poll` | `nextStep: "poll-first"` — a submission is out and its answer has not come back | `--backend`, `--submission-id` | the `remote-execution` skill |
| `fetch` | A submission the ledger calls returned whose result is not on disk yet | `--backend`, `--entrypoint`, `--submission-id`, `--target` | the `remote-execution` skill |
| `reconcile` | `remoteExecution` reporting `drift` or `unreliable`: the ledger and the service disagree, or a line of the log could not be read | `--backend`, `--entrypoint`, `--target`, `--worker` | the `remote-execution` skill |
| `generate-job` | No job folder for the campaign about to be offered — `remoteExecution.jobs` empty, or naming none that matches | `--job-name`, `--product`, `--repo-ref`, `--repo-url`, `--service`, `--target` | the `remote-execution` skill |
| `generate-job` | A job folder exists and its declared pin no longer matches what the clone paths hold — `staleness` reports `drift`: regenerate (`--regenerate`) rather than offer a run against a repository that has moved | `--job-name`, `--product`, `--repo-ref`, `--repo-url`, `--service`, `--target` | the `remote-execution` skill |
| `distribute` | A campaign whose units outnumber what one account can hold at once: it reports which account each unit would go to and which ones do not fit, and sends nothing | `--backend`, `--entrypoint`, `--target`, `--unit` | the `remote-execution` skill |
| `remaining` | A campaign whose session was cut, or that came back with only part of its units: it reports which declared units have no complete result yet, the only ones the next campaign sends; it asks no backend and records nothing | `--entrypoint`, `--target`, `--unit` | the `remote-execution` skill |
| `smoke record` | `smokeReady: false` for a job that has rehearsed and whose verdict was never written down | `--from-artifact`, `--job-dir`, `--worker` | the `remote-execution` skill |
| `readiness` | `smokeReady` itself: it is the function `probe` calls to compute that fact, and asking it directly is how you see the reason | `--job-dir`, `--worker` | the `remote-execution` skill |
| `generate-jobs` | The product declares several remote steps and none (or a stale set) has a job folder: it generates every remote step's job in one call from `__steps__` (and a `schedule` output) and prints the one `preflight` to run next | `--product`, `--target` | the `remote-execution` skill |
| `preflight` | A job folder exists and no rehearsal has been asked for yet, or the job was just re-pinned: it checks locally everything a first remote rehearsal used to find, and is run before the operator is asked to authorize one | `--entrypoint`, `--target` | the `remote-execution` skill |
| `prune-caches` | A product whose `.remote-execution/**/clone/` folders hold dataset caches, bytecode, virtual environments or VCS metadata an older fetch brought back: it lists them, and removes them only with `--apply`; results, models, logs and rehearsal evidence stay | `--product` | the `remote-execution` skill |

Column one is read by the suite against that CLI's own parser, so a subcommand
added there fails the tests until this table says which state sends a reader to
it. Column three — applicable flags — is read from the same parser, narrowed to
what each subcommand marks `required=True`: the shape a reader actually has to
match, which is exactly where `readiness` (`--job-dir`/`--worker`) stopped being
`--target`/`--entrypoint` shaped the way every neighbouring row here is, and
following the table as if it were would refuse on a usage error rather than
route anywhere. The full flag lists are still deliberately not restated: two
copies of a flag list is the drift this table exists to remove, and
`references/usage.md` shows the shape of three invocations and points at the
owning skill for the rest.

**A job folder that exists is not the same defect as one that is absent.**
`generate-job`'s first row above covers `remoteExecution.jobs` naming none —
there is nothing on disk yet. A job folder can also exist and be pinned to a
commit the repository has since moved past: `staleness` reports that as
`drift`, distinct from the absent-folder case and from `reconcile`'s ledger/
service disagreement, and it maps to the second `generate-job` row — the same
command, run with `--regenerate` against the existing folder rather than a
fresh one.
