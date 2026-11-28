## Hard Rules

- **Reply in the language the user is writing in.** Every artifact stays English --
  code, comments, commit messages, reports, every file written. The conversation
  does not. This rule is stated here, first, because it is broken by drift rather
  than by decision: this file is two thousand lines of English procedure, and
  reading it is not an instruction to speak it. It is also restated under `## How a
  gate is asked`, where it reads as being about gate questions; it is not. It
  governs every reply.
- Bind to the revision `proposal-deliberation`'s `STATUS` reports as `latest`. Never
  guess the base and never read `proposals/` by hand.
- Never write implementation code before the user approves the mapping from
  mathematical object to module.
- Dirty target worktree → stop and report. Never mutate an unclean repository.
- Migration is `git mv` in its own separate commit, before any new code.
- Never flatten an organized subtree. A product folder with the right shape and
  the wrong name is one rename, not one move per file.
- A migration is not finished until the references move with it. Moves break
  paths exactly as renames do. Present `referenceUpdates` alongside the moves
  and never apply one without the other.
- Rewrite only what is unambiguous; report the rest. A path the skill cannot
  remap safely belongs in `staleReferences`, not in a guessed substitution.
- Clone with `GIT_LFS_SKIP_SMUDGE=1` **and** persist the skip in the clone's
  local config. Pointers are enough to reorganize; the env var only covers the
  clone, so any later checkout or reset re-downloads gigabytes and burns the
  LFS quota.
- **And then say which files are placeholders, and what they would cost.** `env`
  reports them right after the clone — precisely when a repository full of pointers
  looks complete — and `verify` repeats it on every later pass, because the one thing
  worse than not knowing is forgetting. Each pointer states the real file's size, so
  the report carries a total rather than a warning. Treat every one as missing
  material: nothing in the flow reads them, no test or notebook is written against
  them, and a failure to load one is reported as an absent file rather than a corrupt
  one, because the error it actually raises names the file format and never the
  reason.
- **There is no free route, and saying otherwise is worse than the cost.** Every
  download counts against the repository owner's bandwidth — the command, the web
  interface's download button, even a source archive that happens to contain those
  objects. Clicking download in a browser costs exactly what fetching them costs.
  Report that plainly whenever the subject comes up, because the belief that the
  browser is free is the one that gets a month's allowance spent by accident.
  **Fetching is the user's decision and is never taken for them**: the command is
  printed, never run.
- **Before spending it, say where the material might come from instead.** `probe`
  already reads how the repository gets hold of what it works on — a download, a
  clone, an archive, a mounted directory. Material the repository fetches by itself
  costs nothing, and anything training produced can be produced again. A quota is
  spent only on what genuinely exists nowhere else.
- Every test of the implementation lives in the target repository and nowhere
  else. The forge's own `tests/` cover the forge's tooling — the deliberation
  engine, the ingestion helpers — and never the materialized proposal. Deleting
  the target deletes its tests, and the next implementation starts without any:
  that is the intended consequence, not an accident.
- `tests/*.py` is the source of truth and is fail-closed. The notebook is the
  executed report, never the only place a claim is checked.
- A green result means something only when red was reachable. Two ways it is
  not: an assertion that cannot fail — never compare an expression with itself,
  in an assert or in the counter feeding one, and never assert a constant — and
  a remedy test that measures its own proposal without ever exercising the
  declared formulation it corrects. `verify` reports them as
  `trivialAssertions` and `remediesWithoutControl`.
- Every remedy test carries both poles: the remedy satisfies the criterion AND
  the declared formulation fails it. One pole alone cannot distinguish an
  improvement from a measurement that would have passed anything.
- When probing a guard adversarially, assert that the fixture actually changed
  before believing the result. A negative test whose mutation silently failed
  reports success while testing nothing.
- Check that a thing works, not that it is there. A notebook that exists but was
  never run is a claim, not a report; `verify` reads its `execution_count` and
  its error outputs and says `stale`, `errored` or `executed`.
- `verify` reads; it never executes a test. It proves the code *says* what it
  should — the revision it is bound to, an invariant declared for every claim, a
  matching test for every invariant, no assertion that cannot fail. Only running
  the suite proves the code *does* it. Never treat a clean `verify` as a green
  repository, and never compare, benchmark or publish from one that was not run.
- Every module under `src/<Name>/` declares `__provenance__`; every id in its
  `invariants` has a matching `test_<id>`. No provenance, no merge. The one
  exception is the kit's own seal, `src/<Package>/report_digest.py`: it
  implements no claim, so `verify` does not list it under `missingProvenance`
  while its bytes are still the kit's (today's kit source, or the bytes the
  scaffold receipt recorded writing). A modified copy is read like any other
  module and reported. Never stamp a provenance on it.
- Never fabricate mathematics. A test whose claim is not traceable to the
  proposal does not belong in the suite.
- **A sentence ages without anything failing.** Every other check here reads a
  declaration or a file; the docstrings and comments that say what the code does
  are read by nobody, so a rename leaves the old symbol named in the paragraph
  beside it and a new revision leaves the old one in a heading that still says
  which revision was verified. `verify` reports `prose` with the two that can be
  settled without interpreting anyone: `staleRevisions`, a managed revision named
  in prose that is not the current one — the pattern derived from the revision
  handed in, never from a naming convention this skill would have to know — and
  `unresolvedSymbols`, a token shaped like a symbol that resolves to nothing under
  `src/`. In a checklist holder (this skill's and every sibling skill's declared
  filename) neither check reads what the engine wrote: the position block's
  opener and closer lines, the `` `test_<id>` `` witness token `settle` puts at the
  end of an agreement line, and the append-only `## Reversed` section. An
  agreement's own text and every other line of the holder are still read.

  **Both are reported and neither drifts a status.** A historical mention is
  legitimate and common: *"the bound r16 adopted"* is a fact about when, not a
  claim gone stale. A configuration key quoted like a symbol is not a defect
  either. Telling those apart is a reading, and a check that guessed would spend
  its credibility on the wrong ones — so it hands over the list and the reader
  judges.

  What neither can do is judge a claim about behaviour. *"Nothing here is
  modified"* ages exactly the same way and would need an assertion parsed out of a
  sentence, in whichever language its author wrote it. That one is caught by
  reading, and saying so is better than a check that pretends otherwise.
- **Never assert an absence you did not go looking for.** "There is no bootstrap",
  "that cannot be obtained", "the prior work has no data layer" are claims about the
  whole repository, and a reading that stopped at one file cannot support any of them.
  Before saying something is missing, look where it would live — and if the answer
  still is nothing, say where you looked, so the user can point at the place you did
  not. A plausible reason invented to explain what you failed to find is worse than
  saying you did not find it: it sounds like a finding and gets acted on like one.
- Audit the mathematics, not the code. A finding is an ill-formed term, a claim
  stated more strongly than the construction supports, a missing complement, or
  a constant that does not hold up.
- No finding without a remedy, and no remedy without validation. Both are
  measured over the same randomized sweep of 200 configurations.
- Classify every finding. `theorem` demands the full sweep; `tendency` must
  declare its measured rate and must never be asserted as a law.
- Rule on admissibility BEFORE measuring efficacy, never after. Run `admit`
  first: every equation a remedy cites must exist in the revision, and every
  symbol it relies on must be declared in `uses` and present there. Measuring a
  remedy that fails this produces numbers that read as evidence and lend the
  sweep's rigour to something that should never have reached the bench. The
  remedy suite refuses to run without the ruling.
- Notation the remedy would add goes in `introduces`. A non-empty `introduces`
  is admissible but makes the audit `needs-deliberation` — never `ok`. Adding
  notation is the deliberation's decision, not this skill's.
- Remedies live in `tests/`, never in `src/`. Establishing that a correction is
  sound is not the same as adopting it.
- This skill proposes; `proposal-deliberation` decides and publishes. Never
  write to `proposals/`. `handoff` hands the open findings over sized by their
  reach into the document: a remedy touching one equation, adding no notation
  and cited nowhere else settles inline; anything wider comes back as a prompt
  for a session of its own, because a change with implications deserves
  unhurried deliberation rather than a decision taken in passing.
- A remedy settles inline only if the finding declares `remedy_block`: the
  corrected equation written out, with the same `\tag{n}`. Prose is not a
  correction. Without it the reach may be local but the handoff still defers —
  writing the mathematics is the work, and nothing here paraphrases a
  description into a document. `verify` lists these under
  `audit.localRemediesNotWritten` so the omission is a decision, not a silence.
- A defect that lives in the prose rather than in a numbered equation (an
  overstated sentence, a term used before it is defined) is still a finding:
  declare `"remedy_in_prose": True` with `remedy_equations` left empty and no
  `remedy_block`. There is no `\tag{n}` to substitute at, so `verify` never
  lists it under `localRemediesNotWritten`, it never settles inline, and
  `handoff` defers it as `prose-remedy` to a deliberation session of its own,
  where the new wording is decided. It still owes `uses`, `adoption`, its
  `test_finding_<id>` and its `test_remedy_<id>`; `admit` rules it
  inadmissible if it also names remedy equations, or if the flag is anything
  but `True`. Without the flag an empty `remedy_equations` reads as before
  (`remedy-locus-missing`) and fails the kit's `test_audit.py`.
- To settle one inline, drive `proposal-deliberation` with the item's
  `deliberation` payload: `RESOLVE_TARGET` with its `selectedEntryId` returns
  the entry's `text`; pipe that text into `implementation_cli.py compose
  --finding <id> --entry-text -`; send the returned `replacementText` as a
  `replace` decision to `CREATE_SUCCESSOR`. Composition substitutes inside the
  entry rather than handing back the bare block, because an entry usually holds
  more than the one equation and replacing it wholesale would delete the rest.
- Adoption is read from the published revision, never assumed. The reliable
  signal is that the text the remedy replaces is gone; if nothing recognizable
  took its place the state is `changed-unrecognized` and a human confirms.
- An adopted remedy stops being a proposal and becomes the formulation, so it
  moves: its remedy test retires, its claim lands in the invariant suite as
  `test_<becomes_invariant>`, and the module implementing it declares that
  invariant. Until it does, `audit` stays `incomplete` — leaving it in the
  remedy suite would keep reporting a defect the revision no longer has, and
  would keep its claim outside the contract every other claim is held to.
- Adoption is terminal, and every reader agrees on it. An adopted finding stays
  in `tests/findings.py` with its `test_finding_<id>` as evidence; it is never
  listed in `remediesWithoutValidation`, never counts as introducing notation,
  and `admit --revision <successor>` rules it admissible with an `adopted`
  verdict naming the revision. What it still owes is only the move above, so
  the audit reaches `ok` without deleting anything. `changed-unrecognized` is
  not adoption: `admit` keeps it inadmissible until a human confirms.
- Comparison against a baseline happens only after the implementation is faithful
  and only through `probe`, never improvised mid-implementation. It reports
  `nextStep` and that order is binding: an implementation computing with numpy
  cannot be trained at all, so the PyTorch conversion is settled before a
  comparison is discussed. See [Conversion, then benchmark](#conversion-then-benchmark).
- A result is never reported as more than the bounds it was obtained under, and a
  winner is never declared from two bare means. Both settings — the fast unit-free
  sweep and the trained run over real material — carry those bounds beside their
  numbers and grant a verdict only past the combined standard error.
- **And below a declared floor of repetitions, no verdict at all.** With one
  repetition the dispersion is zero and the threshold is zero, so the rule that
  exists to suppress noise declares a winner on every row instead. Stamp the reason
  and print the table; never suppress it, because the pilot has to run the same code
  the campaign will.
- **Every rule that governs a measurement governs every statement derived from
  it.** A number is checked and then a sentence is written about it, and the
  sentence is where the rules quietly stop being applied — the same pooling that
  would be caught in a table passes unnoticed inside the line that summarizes it.
  Whatever is computed from a measurement is bound by the measurement's rules: its
  bounds, its dispersion, its pairing, its floor. A derived statement that breaks
  one of them is worse than no statement, because it arrives with the authority of
  the measurement it contradicts.
- **Every aggregation names the axis it collapses, and collapses one.** Folding a
  second axis without saying so produces something that reads like the first:
  repetitions laid end to end read as one long run, settings averaged together read
  as one setting, instances pooled read as subjects. The failure is silent by
  construction — the output has the right shape and the wrong meaning — so the axis
  is declared where the aggregation happens, and anything that would flatten two is
  refused rather than explained afterwards.
- **Equalize what is drawn, not only what the arms touch.** Panels that differ in
  how many points they carry differ in something nobody declared, and the eye reads
  density as coverage. Two arms measured in different statistical units do not
  become comparable by being placed side by side; either the figure puts them in a
  space they both have, or it does not put them together.
- **When a figure's composition rests on a claim about the data, the code that
  draws it measures that claim.** "These two panels would show the same thing" and
  "this column is redundant" are measurements wearing the clothes of a design
  decision. Left as beliefs they are never revisited and quietly stop being true;
  measured by the drawing code, the figure adjusts itself and says why.
- **A finding is explained in the language the user is speaking**, in a neutral
  professional register. Identifiers, equation numbers, record keys and code stay
  as they are — they are a data contract. What is being handed over is a judgement
  about their mathematics, and a judgement nobody can read has not been handed over.
- The benchmark lives in its own package beside the method's, never inside it. A
  harness declares no `__provenance__` because it implements no equation, and
  stamping one on it to satisfy the check empties the check.
- **An arm calls the method's modules; it never reimplements them.** The harness
  implements no equation, so every equation it exercises comes from `src/<Package>/`
  — and the arm that writes the term inline instead has silently forked the
  formulation. The fork is invisible to everything else here: the module still
  declares its sections, the arm still declares the same ones, and the two documents
  are read separately and both come back clean. `verify` crosses that join and reports
  `unreachedModules`; `probe` answers `wiring-first` rather than offering the run.

  It goes wrong quietly and in one direction. The inline version starts as a
  defensible simplification — a stabilizer dropped, a constant folded away, a
  reduction that was equivalent at the time — and it is written down as a description
  rather than as a finding. Then the revision moves, the module moves with it, and the
  arm does not. What was a rounding difference becomes the whole term, and every
  number in the campaign was measured on mathematics the proposal no longer states.
- **The baseline is used as it is; the method is used as its proposal states.** These
  are not in tension and must not be traded against each other. Prior work is never
  edited to fit the comparison, and the new method is never held to the prior work's
  simplifications to keep the two looking alike. Where computing each side as stated
  makes something the arms share stop lining up, that is a real consequence to be
  measured and declared — never a reason to compute the method differently from its
  own formulation, because what the proposal adds is often exactly what the comparison
  exists to show, and dropping it to keep the sides symmetric deletes the result.
- **And a rule nothing verifies is a rule that quietly stops holding.** Prior work
  sits under `src/` beside the method, and every other check walked past it: not the
  structure, not the provenance, not the stamp that ties a report to its code. So it
  could be edited in any session and the next one would open a repository that says
  nothing happened. `priorWork` reports what changed, and reports it whatever the
  answer, because a check that speaks only on failure teaches nobody what it watches.

  **Report the fact, then say whether it reaches the run.** "Prior work changed" on
  its own goes red for good in a repository that legitimately evolves, and a check
  that is always red is one nobody reads. `reaching` is the half that decides
  whether anyone must act: the benchmark imports from prior work — that is what
  makes it a comparison — so a change to a module an arm imports moves what that arm
  computes and the record is stale, while a change to a training loop the benchmark
  never calls moves nothing here and may still matter to prior work's own notebooks.

  **What is there comes from the disk; only what is *recorded* comes from Git.**
  `modules` and `imported` are enumerated from the filesystem, because *does this
  exist* and *does an arm import it* are the filesystem's questions and answering
  them from the index makes an ignored-but-used module vanish — Git says nothing
  about an ignored path, so a prior-work module that runs on every call would be
  reported as absent and the whole check would come back clean. Git answers the one
  question only it can, and `recordStatus` says whether it could answer at all, so
  an unreadable record reports `unknown` and never passes for a clean one.

  `untrackedImported` is what falls out of asking both: a module present on this
  disk, imported by an arm, and outside the record. Whether it is ignored or merely
  never added is the ignore rules' business; what matters is that an arm computes
  with something nobody else receives, so the comparison cannot be reproduced from
  what was committed.

  Correcting prior work is a session of its own. This says the boundary was crossed;
  it never crosses it.

  **`priorWork` and the report's stamp will disagree, and the pairing is declared
  rather than a defect.** The stamp covers all of `src/` on purpose: it is computed
  twice, once by the notebook and once by the verification, and any rule subtler
  than a directory is a rule two implementations can drift apart on — and a stamp
  whose halves disagree protects nothing. So a change to prior work the benchmark
  never imports marks every report stale while `reaching` stays empty. Both are
  true and they answer different questions. Say the combination out loud: nothing
  an arm computes moved, the numbers still stand, and the stamp needs a re-run to
  agree with the tree. Left unsaid, somebody spends a campaign on a comment.
- Two arms differ in what they compute **and in everything they touch**. Shared
  mutable state — running statistics, caches, how much of the generator each
  consumes — is a difference nobody declared, and a rung that ignores it credits a
  term with what the exposure did.
- **Never credit a mechanism without trying to take the credit away.** When a
  difference is attributed to something, switch that something off and re-run. Two
  runs settle what an argument cannot, and they happen before the claim is written
  down, not after somebody doubts it.
- A run below the scale the protocol declares is a **pilot**, and its numbers are
  never quoted as results — not in the report, not in the summary, not in
  conversation. Only an explicit authorization releases the full run: not a clean
  verification, not a green pilot, not the agent's own conclusion that it is ready.
  Green is not permission.
- **The checklist is made of the agreements, not of the plan of work.** Every design
  decision reached in conversation becomes an item that gets ticked off. A checklist
  derived from how the agent intends to build can be completed in full while an
  agreement never reaches the code, and nothing anywhere will say so — the omission
  arrives as a silence, and silences are not read.
- **A decision already agreed is never re-decided while implementing.** When the work
  runs into something that makes it awkward — a dependency that is not installed, a
  thing easier to print than to draw, an interface that does not fit — that is not a
  detail to resolve in passing. Say it plainly: this was agreed, this is what blocks
  it, this is what I would put in its place, this is what the substitution costs. Then
  wait. A change mentioned inside a progress report reads as housekeeping and gets
  nodded through, and afterwards nobody decided it.
- **And when something agreed turns out to be missing, find out when it went missing
  before explaining why.** A reconstruction that sounds coherent is worse than "I have
  not checked yet": it lands as a finding and gets acted on like one. The rule against
  asserting an absence nobody looked for applies to the session's own history exactly
  as it applies to a repository.
- **When a rule joins two ends — something writes, something reads — the check has to
  cross the join.** Testing each side against a fixture you wrote yourself verifies
  both halves and never the connection, which is the only thing the rule was about.
  The fixture always passes: the same hand wrote it and reads it. Run the thing, then
  ask the tool what it sees.
- **Revision drift is sized by reach, not only located.** Some changes are local — an
  equation gains a stabilizer, a constant moves — and the implementation adjusts.
  Others change what the experiment *is*: what is predicted, over which statistical
  unit, what counts as correct. Those do not oblige an adjustment, they oblige a new
  protocol, and every result, checkpoint and dimension stops meaning anything rather
  than merely going stale. Never adjust the code and re-run without ruling on which of
  the two it is; a table of the old metric computed over the new formulation is
  arithmetically correct and answers a question that no longer exists.
- **Saved models are verified like everything else.** They carry the revision they
  were trained under in their manifest, so it gets read. A checkpoint from an earlier
  revision is named as such and never analysed silently beside current ones.
- **The inspection enumerates from the disk, not from the index.** *Does this exist*
  is the filesystem's question; *is this part of the record* is the ignore rules'.
  Answering both with the list of committed files makes "not added yet" mean the same
  as "deliberately excluded", and a misplaced module then gets reported after it has
  entered the history instead of before. Both sources are local: no inspection has any
  business depending on a remote, and none does.
