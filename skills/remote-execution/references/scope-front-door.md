Three modules exist so far, each service-blind and stdlib-only:

- `scripts/ledger.py` — `append(path, event)` appends one JSON-encoded event
  as a single line to `<target>/<Name>/.remote-execution/ledger.jsonl`. The
  file is opened `O_APPEND`; a line, once written, is never rewritten or
  deleted (see below for why an append can be trusted at all).
  `fold(lines, live_digest)` derives current per-entrypoint state from that
  log — `pending | returned | errored`, whether a pending submission is
  `staleInFlight`, and which `returned` results are `fromStaleSubmission` —
  the currency rule that tells a fresh result from a stale one.
  `submitted_event(...)`, `returned_event(...)`, `errored_event(...)` build
  the three event kinds this ledger records, with the field names and
  truncation rules this schema fixes (see below). The fold keys each
  submission by `lane_key()`: `(entrypoint, worker)`, or `(entrypoint,
  "<worker>#slot<n>")` for a campaign's slot `n >= 2` on that worker, so
  two concurrent slots of one campaign are two independent "latest" facts
  that neither supersede nor quarantine each other. `pending_for(worker)`
  counts every lane whose event names that worker.
- `scripts/adapter.py` — the `Adapter` ABC every backend-specific module
  must satisfy in full (exactly six operations), the frozen data shapes
  that cross the seam (`Worker`, `Job`, `Submission`, `Status`, `Fetched`),
  and a name-to-class registry a caller can select a backend by without
  importing it directly. `Job.run_config` is an opaque
  `Mapping[str, object]` — normalized in `__post_init__` to a
  `MappingProxyType` over a private copy, so mutating it (or mutating the
  caller's own original dict afterward) is structurally refused. The
  packer and the ledger never read or branch on a key inside it; an empty
  `run_config` is the legacy shape every existing caller uses, a non-empty
  one is what a generated job carries. A second, separate registry,
  `register_metadata`/`resolve_metadata`, maps a name to a
  `fn(run_config) -> (filename, text)` callable — kept off the ABC
  entirely so a backend needing a service-specific metadata file (an
  accelerator request, say) never forces every other backend to grow a
  method it does not need. `adapters/kaggle.py` is the one concrete
  backend this skill ships; its own test suite also stands a `FakeAdapter`
  in for a second one, to prove the seam generalizes.
- `scripts/packer.py` — `plan(...)` clamps a repository's declared
  per-worker request to the cap the adapter states through `workers()`,
  deducting what is already committed (from the ledger's fold, refined by
  `list_active()` when the adapter answers). The clamp is never a silent
  minimum: `plan()` returns `requested`, `cap`, `inFlight` and `granted` as
  four separate numbers, plus `inFlightSource` recording whether `inFlight`
  came from the live service or fell back to the ledger. `plan()` never
  swallows `ADAPTER.WorkerUnauthorized` — every OTHER `list_active()`
  failure still degrades to the ledger count, but a refused credential is
  a decision-bearing fact, not a mere unreachable one, and propagates.
  `select(...)` picks a worker for a caller who names none: it walks
  `adapter.workers()` in declared order and returns the first one whose
  `plan()` both answered from the live service (`inFlightSource ==
  "list_active"`, never a ledger fallback — a worker this call could not
  actually confirm is never counted healthy) and still has capacity
  granted; naming no healthy worker at all is a refusal listing every
  account tried and the remedy, never a silent pass or an arbitrary pick.
  `distribute(...)` reads the same clamp across EVERY worker at once,
  never a fourth kind of number invented for it: it calls `plan()` for
  each one (through the same private triage step `select()` uses, so the
  two never drift onto two different health rules), sums whatever every
  healthy account actually grants into one `places` total, and spreads a
  caller's own work units across that total round-robin, ragged rows and
  all. Every unit is placed: unit `i` takes place `i mod places`, so the
  units beyond the total join the places' queues, balanced by count and
  never handed to two places (slot queues). Only a campaign no worker
  granted a single place names its units in `unplaced`, by identity,
  never silently dropped or folded into a boolean. A `unit`
  is an opaque `str` end to end: `distribute()` inspects nothing about
  its contents, sorts nothing, splits nothing, and the CLI surface below
  never imposes a separator on one either — `--unit` is repeatable
  precisely so a unit containing its own comma, slash, or space still
  survives untouched from the command line through to `assignments`.
- `scripts/remote_cli.py` — the CLI front door: the submission and status
  commands (`submit`, `status`, `poll`, `fetch`, `reconcile`), the
  read-only `distribute`, and `generate-job`, `smoke record` and
  `readiness` (see "Smoke" below).
  - `submit`'s `--worker` is OPTIONAL: naming one keeps today's behavior
    exactly (an unhealthy named account refuses, never silently reroutes
    — switching accounts on a caller's behalf would spend a different
    account's quota than the one asked for); omitting it hands the choice
    to `packer.select()` above. `reconcile`, `smoke record` and
    `readiness` keep `--worker` REQUIRED — each already names one
    account's own local state (its ledger, its evidence, its capacity),
    never a fresh submission decision, so there is no fork for automatic
    selection to remove there.
  - `submit` guards the entrypoint, resolves the product via
    `product_for()` (the SAME function `status`, `fetch` and `reconcile`
    call — never an inline `parts[0]` derivation of its own), computes a
    fresh `source_digest()`, calls `packer.plan()` (a named worker) or
    `packer.select()` (none named), hands the job to a registered
    adapter's `submit()`, and appends the resulting `submitted`
    event to the ledger — in that order. A job-folder submission whose
    product cannot be resolved (no `--product`, no `product` declared in
    its own `run-config.json`) is refused right there, before the digest,
    the plan or the adapter ever run — never silently recorded under
    `tools`. `--product` is `submit`'s own CLI flag reaching `product_for`'s
    `explicit` argument, its highest-priority resolution step; `status`,
    `fetch` and `reconcile` do not yet expose an equivalent flag, since each
    reads an already-generated job folder whose own `run-config.json`
    already declares its product. The `entrypoint` field a `submitted`
    event records is the resolved entrypoint's path relative to the
    resolved product directory for the legacy shape (`Notebooks/a.ipynb`);
    for the job-folder shape, whose product directory is never an ancestor
    of the entrypoint at all, it falls back to the path relative to
    `target` instead (`tools/<service>/<job-name>/runner.ipynb`) — both
    stay unique per submission, and neither pretends a containment
    relationship the job-folder shape does not have. `guard_entrypoint()` is
    the ONLY place in this whole
    skill that holds an opinion about what KIND of file may run remotely:
    `Path.resolve()` first, then refuse anything whose resolved path does
    not match one of exactly two admitted shapes and end `.ipynb`:
    `<target>/<Name>/Notebooks/**.ipynb` (the legacy shape) or
    `<target>/tools/<service>/<job-name>/*.ipynb` (the job-folder shape,
    exactly four path components past `target` — not "at least four").
    `TOOLS_DIRNAME` ("tools") is a forge-layout constant, never a service
    name, and it is excluded from this module's own no-service source
    scan for exactly that reason. Everything below the guard
    (`Job.entrypoint`, the ledger's `entrypoint` field, the fold's indices)
    stays deliberately blind to that question; widening this one guard,
    not reworking any of those, is how a future non-notebook workload
    becomes admissible. One narrower case gets its own message before
    either shape's generic refusal (Finding 4 case B): a path that IS the
    job-folder DIRECTORY itself (exactly three components past `target`,
    first `TOOLS_DIRNAME`, actually holding both `run-config.json` and
    `runner.ipynb`) is one level above the answer, not a path in the
    wrong location — the generic "does not stay under ... nor under ..."
    message read like a location problem and sent the caller to
    regenerate a job that was already sound. The dedicated message says a
    file was expected, not a directory, and names exactly where the
    notebook is. `--smoke` sets `run_config["mode"] = "smoke"` on
    the `Job` handed to the adapter, and routes the resulting `submitted`
    event to `smoke.jsonl` instead of `ledger.jsonl` (see "Smoke" below) —
    both together, never one without the other.
  - `submit --unit` (repeatable, the exact same flag `distribute` declares)
    switches into CAMPAIGN mode (Finding 2; Decisions 6, 7): `--worker` is
    refused together with it (campaign mode spreads itself; there is no
    single named account for `--worker` to select), and
    `packer.distribute()` replaces `packer.select()`/`packer.plan()`
    entirely — the guarantee is EVERY healthy account, never the first
    one. `cmd_distribute`'s own read-only report used to be the only
    consumer of that spread; `submit --unit` is the write path that
    actually issues it. **One `adapter.submit()` and one ledger event per
    granted slot** (S1, parallel campaigns): `packer.slot_shares()` splits
    each assignment's units round-robin into `min(granted, len(units))`
    shares, and each share is its own job (`run_config["units"]` = that
    share), its own submission id and its own `submitted` event — a worker
    granted two slots (Kaggle's cap) runs two jobs side by side instead of
    one job running its units in sequence. Slot 1 is shaped exactly as a
    one-slot worker's single job always was; slots `n >= 2` add
    `run_config["slot"] = n` (the adapter gives each its own remote
    identity — Kaggle suffixes the kernel title/slug `-slot-<n>`) and a
    `slot` field on the event (its own ledger lane). `poll`, `fetch`,
    `status` and `reconcile` work per submission id unchanged. A backend
    that answers two slots with the same id is refused
    `DUPLICATE_SUBMISSION_ID` before the repeat is recorded. A worker
    granted one slot behaves exactly as before. An assignment a healthy account was granted but
    had no units left to receive (`packer.Assignment`'s own documented
    "had room, didn't need it" case) submits nothing and reports
    `submissionId: null` — capacity with nothing to spend is never turned
    into a fabricated job. The result mirrors `packer.Distribution` field
    for field: `assignments[]` (worker, its whole `Plan`, its units,
    `submissionId` — slot 1's — and `submissions[]`, one `{slot, units,
    submissionId}` per slot), `unplaced[]` (units that did not fit, by identity),
    and `skipped[]` (`worker -> Skip.reason`, unprefixed) — an excluded
    account is always named with its reason, never silently dropped.
    Single-unit `submit` (no `--unit` at all) is untouched: today's
    `select()`/`plan()` path, byte-identical.
  - **Slot queues.** A campaign with more units than granted slots is
    launched whole, never left partly `unplaced`: each slot's share is a
    queue, and its one job carries the whole queue in
    `run_config["units"]` (`FORGE_RUN_UNITS`), which the target runs in
    order. `distribute` and `submit` then add `queues` (one `{worker,
    slot, units, sessions, minutes, chained}` per slot, in launch order)
    and `sessionFit`. With a timing record (`--timing`, default
    `<target>/<product>/Results/timing.json`, at `--stage`, default
    `full`) and a declared session limit, `sessionFit` holds one unit's
    work at the stage's upper bound over the campaign's units (the rows
    `preflight`'s `session-fit` row reads, by `schedule`'s rule), the
    record's setup paid once per session, the usable 80% of the limit,
    `unitsPerSession` and `makespanMinutes`; each queue's `sessions` cuts
    it, in order, into the chained sessions that run it on the
    same account, and `minutes` is their busy time. `remote-parallelism`
    `schedule` and `plan` report the same `queues` and makespan. The first
    session's deadline stops the run with `partial.json`, and `remaining`
    lists what the next session of that queue sends, as for any share. Without a record, `sessionFit` says
    `measured: false` with the reason and `sessions` is `null`: the queues
    are balanced by count and their fit is unknown. A unit over the session
    margin is listed in each of the chained sessions it runs (`sessions`
    `[["u0"], ["u0"], ["u0"]]` for a 180-minute unit against 72 minutes of
    work per session, `chained: true`). The consent token of such a
    campaign has two parts, `<campaign>.<placement>`. The campaign part is
    the 0.39.0 token (pin, entrypoint, ordered units), and `submit` checks
    it where 0.39.0 checked the whole token: before the digest and before
    any backend call, so a forged token is refused `ConsentError` with no
    live read at all, whatever shape the campaign takes. The launch
    authorization (`gate`) runs next, also before any backend call. Only
    the placement part (each slot's `{worker, slot, units}`, plus `done`
    and `inFlight`) needs a live read: it is checked right after the
    read-only distribution and before anything is sent, and `submit`
    refuses `PLACEMENT_NOT_CONSENTED` when the slots granted at launch
    differ from the ones `distribute` showed. A unit whose share
    already returned complete -- one `remaining` lists under `complete` --
    is never placed again: both commands report it under `done` and place
    the rest, so the campaign's full unit list can be passed every time.
    A unit whose share was submitted and has not returned -- one
    `remaining` lists under `inFlight` -- is never placed again either:
    both commands report it under `inFlight`, so no running unit is sent
    twice. A unit whose returned result is no longer on disk (`unknown`)
    stays placeable. The token then binds `done`, `inFlight` and the
    placement of the rest, and a launch or a return after `distribute` ran
    refuses the launch `PLACEMENT_NOT_CONSENTED`, naming the units left
    out. The `gate` record still binds the unit list the invocation names.
    A campaign with no more units than slots and nothing done or in flight
    reports, mints and records exactly what 0.39.0 did.
  - **Lanes of concurrent shares.** Each campaign share takes the lowest
    slot that no in-flight submission of the same entrypoint holds on its
    worker (in the main or the rehearsal ledger, at any source digest), and
    records it (`run_config["slot"]`, the event's `slot`, `queues`). A
    worker running one share in slot 1 therefore gets the next one in slot 2,
    with its own ledger lane and, on a backend that names its remote object
    by slot, its own `-slot-2` object. Before this, the new share took
    slot 1 again: it shared the running share's lane, and when the running
    share returned its genuine result was folded `fromStaleSubmission` and
    quarantined. With nothing in flight the slots are 1..k, as before.
    **Recovering a result quarantined by that collision** (ledgers written
    by 0.39.0): there is no release command yet. The result is kept under
    `.remote-execution/quarantine/`, never deleted. Treat it as complete
    only when the evidence holds: its `submitted` event's `sourceDigest`
    equals the live digest (`status`), the event's `units` are the units
    the quarantined bytes report finishing (its `runs.jsonl` or
    `partial.json`), and a later `submitted` event in the same lane, with
    other units, was recorded while it was still in flight. Then leave
    those units out of the next campaign's `--unit` list rather than
    re-running them. `remaining` keeps listing them, because it never reads
    a quarantined result.
  - **Diagram validation, every launch**: when the resolved product holds
    `AGREED.md` (proof of concept) or `Experimental_AGREED.md` (full
    experiments), `submit` — `--smoke` included — refuses
    `DIAGRAM_NOT_VALIDATED` until the operator has validated that kind's
    experiment diagram -- in the dashboard's Experimentos tab ("Validar
    diagrama") or by approving it explicitly in the agent chat, which runs
    `experiment-diagrams validate` with the operator's words -- naming each open kind and its state (`absent`, `pending`,
    `stale`). It runs before the consent gate, so a refusal costs nothing. A
    product with neither marker is not gated. See `skills/experiment-diagrams`.
  - **Consent gate, every launch** (Finding 3; Decisions 4, 5 — corrected
    in a later pass): `submit` refuses without an explicit `--consent
    <token>` — the "nothing is launched without explicit permission"
    rule, held until now only in agent instructions where a fresh session
    invoking `submit` would meet nothing that asks.

    **This gate is unconditional, not a campaign-only case.** The first
    pass gated campaign mode (`--unit`) alone, which left a plain `submit
    --target X --entrypoint Y --backend Z` — and equally `submit --smoke`
    — reaching the adapter with nobody asked: a single rehearsal, not a
    campaign, is the exact launch the complaint that produced this gate
    named. The fix is not a second case bolted onto the first; it is the
    same check, called unconditionally: nothing reaches
    `packer.select()`/`packer.plan()`/`packer.distribute()`, and
    therefore never `adapter.submit()`, without a token that matches what
    is being sent. Campaign mode is scoped **per campaign, not per
    shard**: one approval, carried by one invocation, covers every unit
    that invocation submits — thirty shards, one prompt. A single send is
    scoped **per launch**: one approval per `submit` invocation. A CLI
    cannot prompt on its own, so the gate refuses by default and is
    released by a token, deliberately never a `--yes` boolean: a boolean
    satisfies "not persisted" on paper and reproduces this exact defect
    the moment it lands in a wrapper script.

    The token is **derived**, not issued: `sha256(pin commit, relative
    entrypoint, ordered unit list)`, computed by
    `campaign_consent_token()` — ONE function, ONE shape, for both modes.
    An empty ordered unit list is a legitimate input for a single send,
    never a reason to invent a second derivation. For a campaign,
    `distribute` mints and prints it (in `consentToken`) ahead of time —
    already read-only, already computing the spread, already handing it
    to nobody, so printing the token adds no new write. **A single send
    has no equivalent minting command** — there is no `distribute` for
    one entrypoint — so `submit` itself mints the expected token and
    prints it **inside its own refusal** on the first, consent-less call.
    That is safe only because the refusing call never gets past the
    gate: no plan, no adapter call, no ledger line — nothing was
    launched by the run that named the token, so the printed token can
    never BE the approval it names, only something a second, deliberate
    invocation that passes it back into `--consent` can be. The worker is
    never part of what either token binds: with no `--worker`, the
    account is chosen by `packer.select()` AFTER consent would be given,
    so binding it would make the token unmintable in advance; with
    `--worker` named, the account is the caller's own explicit,
    already-honest choice.

    It expires **by construction**, not by policy: a pin that moves, an
    entrypoint that changes, or a unit added, removed or reordered all
    change the payload and therefore the digest, so a stale or
    cross-launch token simply stops matching — there is no separate
    staleness check to remember to run. Live worker health is
    deliberately NOT bound into the token: a flapping account would
    otherwise revoke an approval that was legitimately given.

    Three things make non-persistence structural, not merely asserted:
    consent is read **only from parsed argv** (never a config key, an
    environment variable, or a ledger line); a whole-tree hash snapshot
    across two invocations proves nothing under `target` records it; and
    a token minted for a different pin, entrypoint, or unit set refuses —
    including a single-send token minted for one entrypoint, which does
    not authorize submitting a different one.

    **The honest limit, stated rather than implied: no gate can prove a
    human was present at the keyboard.** It proves only that the launch
    was deliberate (a token had to be minted first, by a caller who
    already knew the exact pin and entrypoint), bound (to exactly that
    launch), and unstored (nothing here ever carries it forward to a
    later invocation).
  - **Launch authorization, a SECOND and INDEPENDENT precondition**
    (design §4, `the-position-nobody-holds`): the consent gate above
    refuses correctly, but its own single-send refusal safely PRINTS the
    token it needs — safe only because `campaign_consent_token()` is a
    sha256 over this invocation's OWN public argv, so any caller who can
    run `submit` can already compute it. That is not a flaw in the token;
    it is what a public digest can never be — an authorization. Editing
    that payload to add readiness or a justification would not close the
    gap, it would only give the printed refusal one more field to echo
    back, and it repeats the exact defect class already recorded above
    (F2: a real field left out of the digest once let three different
    accounts mint an identical token).

    `_verify_launch_authorization()` reads a DIFFERENT record instead: a
    `gate` transition, written by `implementation_cli gate` — a separate
    command, run beforehand, by a separate invocation — into
    `<target>/<product>/.implementation/position.jsonl`
    (`proposal-implementation`'s own append-only ledger, folded through
    `_core/implementation/impl_position.py`, never re-derived here). A
    non-rehearsal `submit` now refuses unless the newest `gate` event
    matches this invocation's own pin, relative entrypoint, ordered unit
    list and named worker (or its absence), and carries a non-blank
    justification.

    **Readiness is the un-forgeable half.** `gate` only ever appends its
    record after `readiness` (above) reads `True` for that job at its
    CURRENT pin — a fact only a real rehearsal, actually run and recorded,
    can produce; no caller can type it into existence. **Justification is
    legible, not verified** — `gate` requires one be present, but nothing
    here checks who wrote it or whether a human read it. What this DOES
    make true, honestly: the approval is a distinct recorded act, and
    re-running the identical refused `submit` invocation, any number of
    times, never substitutes for it.

    Scoped deliberately, not universally: a rehearsal (`--smoke`) is
    exempt — gating it would deadlock the very mechanism that makes
    readiness measurable. The legacy `<Name>/Notebooks/**.ipynb` shape is
    exempt — it has no job folder, so nothing ever promised a runner a
    commit and no `@rehearsal` witness could ever name one. Both exemptions
    are structural: readiness cannot exist before a rehearsal has run, and
    a shape with no job folder has nothing for `gate` to bind to.

    **Campaign mode (`--unit`) is NOT exempt** — a design revision on top
    of what shipped first (`the-position-nobody-holds` PR8). The original
    reasoning here claimed `gate`'s own CLI took no `--unit` flag, so a
    campaign launch could never be matched by any `gate` record; requiring
    one would make it permanently unauthorizable rather than an adoption
    cost. That premise was wrong, and the consequence inverted this whole
    mechanism's purpose: the single send ended up gated and the campaign —
    the full-scale, multi-worker, hours-long launch this change exists to
    gate in the first place — did not. `gate` now takes the identical
    repeatable `--unit` `distribute`/`submit` already declare, and binds
    the SAME three facts `campaign_consent_token()` binds for consent: pin,
    relative entrypoint, and the exact ordered unit list, computed from the
    caller's own argv before `packer.distribute()` ever runs — never the
    per-worker assignment `distribute()` computes later, which
    `_verify_launch_authorization()` never sees at all. A campaign
    authorization's `worker` field is always `None`, matching what a
    campaign `submit` invocation's own binding always is (`cmd_submit`'s
    own `--worker`/`--unit` mutual exclusivity, mirrored by `cmd_gate`'s
    own refusal on the same conflict).

    **Readiness per assigned worker, campaign only** (S2, parallel
    campaigns): because a campaign `gate` record binds no worker, a
    non-rehearsal campaign `submit` checks, once `packer.distribute()` has
    named the accounts and before the first `adapter.submit()`, that every
    worker assigned units reads ready on `readiness` (its own passing
    rehearsal at the job's current pin). Otherwise it refuses
    `CAMPAIGN_WORKERS_NOT_READY`, naming every worker that still needs a
    rehearsal; nothing is submitted. A worker granted capacity but no
    units needs none. The consent token is unchanged (pin, entrypoint,
    ordered units — never workers): readiness is a recorded fact checked
    here, not something the token could bind. A single send keeps its
    current check (its `gate` record names its worker); `--smoke` and the
    legacy no-job-folder shape are exempt, as they are from the gate.

    Fail-closed for everything else, on purpose: a job-folder product with
    no `.implementation/position.jsonl` at all refuses exactly like one
    with events but no match — the one-time adoption cost this accepts
    rather than reproduce today's hole for every target that never adopts
    the position mechanism. The refusal names the exact `gate` invocation
    that pays it.
  - `status` folds the ledger and reports per-entrypoint state, what is
    `staleInFlight`, what is quarantined, and `unreadableLines`. It accepts
    no `adapter` parameter at all — a structural fact, not a convention —
    so it reports and never resolves anything.
  - `poll` asks the adapter for one submission's status and refuses a
    `Status.state` outside the seam's own five-value vocabulary itself,
    rather than trusting every adapter to have gone through
    `ADAPTER.Status.__post_init__`'s own validation.
  - `fetch` materializes into `<dest>.partial/` and renames into place only
    on `Fetched.complete == True`; only a completed rename appends a
    `returned` event, so a crash mid-fetch leaves the submission `pending`
    — retryable, never a false `returned`. `LEDGER.currency_verdict()` (the
    same rule `fold()` itself uses) is evaluated before the rename: a
    `fromStaleSubmission` result overrides the caller's requested `dest`
    entirely and is fetched into
    `<target>/<Name>/.remote-execution/quarantine/<submissionId>/` instead
    — structurally outside `Results/shards/`, so it is parked and
    auditable, never merged. `fetch --smoke` computes its own destination
    the same way, into `<target>/<Name>/.remote-execution/rehearsal/
    <submissionId>/` — `--dest` is refused (not merely unused) under
    `--smoke`, and a real fetch with no `--dest` is refused symmetrically;
    both directions closed by one pure-argv pairing check, above every
    filesystem call. Every `returned` event also carries
    `observedConcurrency`: `LedgerState.pending_for(worker)` read from the
    ledger state at the top of the call, so a service throttling below the
    packer's own grant becomes a visible, different number instead of an
    assumed one.
  - `reconcile` compares `adapter.list_active(worker)` against the ledger's
    own pending set for that worker, in both directions, and only ever
    reports the difference. An id the service has that the ledger lacks is
    `orphanRemote` — reported, never auto-cancelled and never auto-adopted,
    because adopting would fabricate a `submitted` line with no digest, and
    the digest is the entire basis a later result is judged current by. A
    `pending` ledger submission the service no longer lists is
    `orphanLocal` — reported, and `--resolve` (human-invoked only, default
    `False`) is the one path that appends `errored(reason="not-found-at-service")`
    for it.

    **Its one remote call degrades rather than crashing, and says which
    happened.** `adapter.list_active()` failing — unreachable, refusing,
    timing out — returns `remote: {"status": "unavailable", "reason": …}`
    with both orphan tuples empty and `--resolve` appending nothing at all,
    instead of killing the one command an operator runs precisely because
    something has already gone wrong. The empty tuples alone would have
    said the OPPOSITE of the truth — `orphanLocal: []` from a service that
    answered is the strongest all-clear this command can give — so the
    status field carries the difference and the payload's emptiness never
    does, exactly as `packer.plan()` reports `in_flight_source` rather than
    a bare number, and as `prior_work_state()` reports `recordStatus` so an
    unreadable record cannot pass for a clean one. A service that answered
    reports `remote: {"status": "read", "reason": null}`.
    `WorkerUnauthorized` is the one `list_active()` failure that still
    refuses, re-raised untouched: a revoked credential is a
    decision-bearing fact, and `plan()` re-raises it out of the identical
    call for the same reason. Everything outside that single call — an
    absent `--target`, an unresolved product, an unreadable ledger — still
    refuses exactly as before, because none of it ever reached the service.
  - `product_for(target, entrypoint, explicit=None, *, command=None)` resolves
    which product's ledger an entrypoint belongs to — explicit, never guessed.
    Replaces the narrower `name_for()`: an explicit `--product` wins over
    everything; else, for the job-folder shape, the `product` field
    declared in that job's own `run-config.json` (read beside the
    entrypoint, if present); else, for the legacy shape, `<Name>` — the
    first path component past `target`, exactly as `name_for()` always
    derived it; else the call is refused, never silently mapped to a
    guess. Whatever step resolves a product, it must name an existing
    directory directly under `target` and must not be `TOOLS_DIRNAME`
    itself. `status`, `fetch`'s quarantine path and `reconcile`'s ledger
    selection all call this SAME function, so none of them can grow a
    second copy that quietly disagrees with another.

    **Refusal messages are parser-derived, never hand-written prose.**
    `command` names the calling subcommand (`submit`, `status`,
    `distribute`, `fetch`, `reconcile`), and the unresolved-product refusal
    names `--product` as a remedy only when `command`'s OWN
    `_build_parser()` subparser actually declares that flag — checked at
    the call, never assumed. Only `submit` (and `generate-job`, which
    never calls this function) declares `--product`; `status`,
    `distribute`, `fetch` and `reconcile` do not, so their refusal never
    cites it. A remedy the caller cannot perform is worse than a refusal
    that names nothing: it costs them the attempt.
