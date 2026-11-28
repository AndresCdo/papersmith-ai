## Flow B — every later pass

1. Read `src/` and take `latest` from `STATUS`.
2. **Run the suite with the target interpreter, then `verify --revision <latest>`.**
   Both, and in that order — they answer different questions and neither substitutes
   for the other.

   `verify` **reads**: it checks the layout, that every module still declares the
   revision it was written against, that every invariant it names has a matching
   test, that no assertion is one that cannot fail, and that the notebook was
   actually executed. What it cannot tell you is whether any of those tests pass.
   Running the suite is what proves the code *does* what it says; `verify` proves it
   *says* what it should.

   Skipping the run is how a repository reaches a benchmark while an invariant is
   broken: every provenance intact, every id matched, `fidelity` clean, and a claim
   failing underneath. That gap is widest right after a change of backend, which
   rewrites how every number is computed while leaving every declaration untouched.

   **A module's revision binding is by name, not by content.** `verify` marks a
   module `stale` only when its own declared `revision` names a file other than
   `latest` — `__provenance__` carries a filename, never a content hash. Editing
   `latest` itself in place, while every module still names it correctly, passes
   the suite and `verify` clean: nothing this step reads compares the file's
   current bytes against anything. That edit is invisible here, not fixed here —
   it surfaces later, at `gate`/`close`, as `POSITION_STALE` (the position
   section's own header carries a `sha256` of the revision it was measured
   against, and re-checks it there): a refusal, not an overwrite. Nothing already
   recorded is touched; the old evidence stays on disk and simply stops counting
   until `position` is run again to rebind it. A green suite and a clean `verify`
   at THIS step are never proof that `latest`'s bytes are the ones any earlier
   position was measured against.
3. **Suite green and no differences** → report both, then run `probe --revision <latest>`
   before asking anything and follow its `nextStep`. See
   [Conversion, then benchmark](#conversion-then-benchmark). On `nothing-to-compare`
   or `already-benchmarked`, **ask the user what they want to do next** and invent
   no work.

   **Nothing to compare does not hide the declared flow.** A target with no
   prior-work package under `src/` (its comparison arms may live inside
   `<Package>` itself) still owes its pilot and its per-step decisions:
   `probe` answers `pilot-first` while a declared step is short at pilot, and
   `pilot-decisions` once the pilot is complete and a step is undecided, and
   only then `nothing-to-compare`.

   **`piloted` is its own state and never reads as finished.** A record whose scale
   sits below the one the protocol declares is neither absent nor done. Report it
   precisely — how many repetitions and how long it ran, what the protocol asks for,
   what the full run costs from the measured time, and what the configuration declares
   but has never exercised — and then leave the question open. Not a menu: the pilot
   exists to be the place where somebody looks, adds a test, moves a proportion, and
   runs it short again, and a list of three buttons closes exactly the door it was
   built to hold open. The decision to release the full run appears only after the user
   says there is nothing left to change.
4. **A failing test** → that is the finding, before any question about fidelity. Report
   which claim broke and stop; a red suite is not a state to compare from.
5. **Differences in fidelity** → **[GATE] ask whether the user made those changes.**

   Read `drift` before saying anything: it crosses the sections that actually differ
   between the revision a module declares and the current one with the sections that
   module declares. A module bound to an older revision whose own sections never moved
   needs re-binding, not rewriting — bookkeeping, not mathematics — and saying "nine
   modules are stale" when one equation changed tells the reader there is work and
   nothing about where. `benchmark` answers the same question for the bench: which
   arms a changed section reaches, so the experiment is re-run because something it
   depends on moved rather than because a string did.

   A section is a heading whose first token is a label: a number (`## 3. Formulation`,
   `## 3`), a dotted number (`### 3.1`), or an identifier (`### O1. Objective`), closed
   by an optional `.`, `)` or `:`. The grammar lives once, in
   `skills/_core/conventions/sections.json`. A labelled heading nested under another
   is its own section and still part of its parent, so a change inside `3.1` reports
   both `3` and `3.1`; an unlabelled heading belongs to the section around it. A
   module's `__provenance__["sections"]` names those labels exactly as the headings
   spell them. A revision whose headings carry no label yields no sections, and only
   the file-level revision drift (`staleModules`) is reported for it.
   - **They did** → the code is ahead of the proposal. Remind them to update the
     mathematics and hand them the prompt that does it. Do not edit their code to
     match an older proposal.
   - **They did not** → the code has drifted. Correct it and re-run the validations,
     bounded by the same three passes as Flow A step 16.
6. **A target declaring `__steps__` can run one of them, isolated, under its own
   venv:** `step --target <repo> --name <Name> --step <name> --session <your-session-id>`.
   This is the executor for the isolation rule stated at the top of this file
   ("Non-negotiable isolation") — a `PATH` prefixed by the target's own `.venv/bin`
   so a notebook's kernelspec resolves the right interpreter rather than a bare
   `python` off whatever launched it. Refuses `DIRTY_WORKTREE` before anything
   runs (a step mutates the target, same as `plan`/`apply`), `STEPS_UNDECLARED`/
   `STEP_UNKNOWN`/`STEP_MALFORMED` when the name does not resolve statically, and
   `STEP_MODULE_MISSING`/`STEP_FUNCTION_MISSING`/`STEP_NOT_CALLABLE`/
   `INTERPRETER_ABSENT` when it does not resolve inside the venv. Every resolved
   run — pass or fail — appends one `kind: "step"` event; it never sequences,
   never dispatches `probe`'s `nextStep`, and it neither reads nor writes a
   `gate` event.
7. **Run `offer`** once the position sequence exists: `offer --target <repo>
   --name <Name> --session <your-session-id> --revision <latest> --answer
   yes|no` on EVERY call (answering: continue the flow as it stands, or
   change the experiment contract first?) — required every time, never read
   back from a prior call. It refuses `OFFER_UNANSWERED` whenever `--answer`
   is omitted, then publishes a closed action set — one `launch` per job the
   shared availability rule already says `gate` would not refuse, plus
   `run-step` or `expand-contract` depending on the answer just supplied.
   Present it as a menu; nothing here runs on its own.
8. **Once a `discuss` question is answered, place it — do not hand-edit
   `AGREED.md`.** `settle --target <repo> --name <Name> --session
   <your-session-id> --about <ordinal|witness> --text "<what was settled>"
   --under "<exact heading>"` writes exactly one `- [ ] <text>` line,
   verbatim, after the last item under that heading (items read oldest
   first; the position block is never entered, so `--under "## Ladder"` works
   on the holder `position` creates). It refuses `SETTLE_NOT_DISCUSSED` /
   `SETTLE_DISCUSSION_UNANSWERED` unless an answered `discuss` event already
   names the identical witness, and `SETTLE_COLLIDES_UNNAMED` when the same
   thing already appears to be on record — name the item it supersedes with
   `--supersedes "<exact existing text>"` to proceed. This is the mechanical
   half of the doctrine above ("What happens to an agreement after it is
   made"): the tool never authors the sentence and never ticks the box —
   both are still yours — it only performs the write once you have decided
   what to write and confirmed it was discussed.
