### A ladder, not a duel

Two complete methods measured against each other answer *which one wins* and cannot
answer *which piece did the work*. The second question is the one a paper has to
answer, and it costs almost nothing to ask at the same time: the arms differ from one
another by one thing at a time, and the pairs are written down before anything runs.

- **A floor for every statistical unit, not one floor.** The arm with its adaptation,
  correction or auxiliary term switched off — everything else identical — is what a
  gain is read against. When the two sides predict over different units, each family
  needs its own floor, or a gain cannot be separated from the representation that
  produced it.
- **One rung, one difference, and its reading declared.** Write what each pair is
  supposed to reveal next to the pair. A ladder whose rungs differ in two things is a
  table of numbers nobody can attribute.
- **Equalize what the arms *touch*, not only what they *compute*.** This is the
  expensive one. An arm that looks at data another arm never looks at is already
  different, even when it computes nothing from it: shared mutable state — the running
  statistics of a normalization layer, a cache, a moving estimate, how much of the
  random generator each arm consumes — is a channel through which arms differ without
  anyone declaring it. Enumerate that state and make every arm touch it identically,
  including the floors that have no use for it. Otherwise the rung credits the term
  with what the exposure did.
- **Equalize the unit of work per step.** Material per update and number of updates,
  fixed and declared. Two sides fed different amounts per step are being compared on
  their optimizer.

### Proving the comparison measures anything at all

A rung can read zero for two reasons that look identical on paper and are not: the
mechanism does nothing, or the mechanism was given no weight. Three habits keep them
apart, and each is cheap enough that skipping it is never the economical choice.

- **Refute a result with the smallest decisive experiment.** When a difference is
  credited to a mechanism, switch that mechanism off and see whether the difference
  survives. Two runs settle what an argument cannot, and the answer arrives before
  anything is written down. This is the audit's adversarial refuter, pointed at
  results instead of findings.
- **Report each declared component's share of the objective.** A term that is
  correctly implemented and multiplied by something tiny produces a table of exact
  zeros that reads like a result. Without the share, "it had no effect" and "it had no
  weight" are indistinguishable.
- **Calibrate the free scalars by measurement, not by inheritance.** A coefficient
  taken from prior work was calibrated for prior work's scale. Sweep it over decades
  on a single cell and find where the term begins to move the outcome, before the grid
  runs. It costs minutes and decides whether the whole campaign says anything.
- **A run split across machines is still one run, and only if it is declared as
  one.** When a campaign is too large for the machine in front of you, it gets
  divided — and the division is a choice with a wrong answer. `verify` reports
  `distribution`: the `axis` a shard is a subset of, which measurements are
  `poolable`, which are `perEnvironment`, which vary `perRun`, and what must be
  `identicalAcrossShards`.

  **The axis may be anything except a comparison.** Divide by repetition, by
  subject, by fold, by whatever a repetition is made of here — but never by arm.
  Every rung of the ladder subtracts two arms, so splitting there puts that
  subtraction across a hardware boundary, and the rung then credits a mechanism
  with what the machine did. That is the one split no care afterwards can undo,
  and it is the only one this refuses; what the axis *is* instead is the
  repository's business, and a skill that required a particular one would work
  for the repository it was written against and no other.

  **A measurement describes whichever machine produced it.** Accuracy is a
  property of the method and pools freely; wall time and peak memory are
  properties of the machine, and averaging them across two of them yields a
  number that describes neither. A measurement that varies from one run to the
  next even holding everything else fixed belongs to neither: it is `perRun`,
  and reading it one machine at a time would claim a stability across runs that
  was never measured. So every declared dimension belongs to exactly one of the
  three. In none, and it is silently dropped — a column nobody notices is gone.
  In more than one, and there are two answers to one question. Which is which
  the repository says; nothing here learns what a dimension measures.

  **Requesting hardware and receiving it are two obligations.** A service
  allocates by availability, so a shard can ask for one class and land on
  another without a word. Pin it where the launching lives, and stamp what
  arrived where the measuring lives; group cost by the stamp and never by the
  request. A stamp that cannot tell two accelerators apart is a label that lies,
  and grouping by it is worse than not grouping at all.

  **Shards agree on what they said had to agree, or the merge refuses.** Not
  averages — refuses. A different epoch count is a different experiment rather
  than different hardware, and one table drawn over both is a table nobody can
  attribute.

  **`verify --shards <dir>` is what produces that refusal**, and it is the only
  way to. Give it the directory the returned shards landed in — one
  subdirectory per shard, each holding its own `shard.json` stamp — and
  `distribution.shardsDisagree` names every `identicalAcrossShards` field the
  stamps disagree on, while `distribution.shardsArrived` lists the shards that
  were actually read. `distribution.runtimeWarnings` flags, without refusing,
  shards whose stamp `runtime` block names different hosts (`kind:
  "cross-host"`) or thread settings (`kind: "thread-settings"`), each with the
  `shards` compared and the distinct `values`; shards without a `runtime`
  block are skipped, the warning moves neither `status` nor
  `shardsDisagree`, and the key is absent when nothing differs. Omit the flag
  and the other two are empty and the warnings absent, which means nothing was
  checked rather than nothing was wrong: a refusal nobody attempted reads
  exactly like a merge nobody objected to, and that is what this flag exists to
  separate.

  **Arrival is not evidence that a shard reports on the code you are running.**
  A shard folder is a file left behind by whatever ran; its presence says
  nothing about which code wrote it, and ticking a step because a directory
  exists is an attribution nobody measured. The declaration may name where a
  shard records its own code identity — `currentWhen`, an optional dotted path
  into the `shard.json` stamp, e.g. `"currentWhen": "evidence.sourcesDigest"` —
  and then a shard counts only while the value there still matches the code as
  it stands; one that arrived from code the repository has moved past reads as
  unmeasured, never as a step reached and never as a step that never started.
  Declare nothing and arrival alone decides, exactly as before. Which field
  holds that identity is the repository's to say: the forge only compares, the
  same division `identicalAcrossShards` already keeps.

  **`gate`, `close`, `discuss` and `probe` carry no `--shards` flag of their
  own, so a `@shard` witness ticked by `position --shards <dir>` used to read
  `unmeasured` at every one of them forever — permanently, since none of them
  has a flag to re-supply the evidence `position` already looked at once.**
  The declaration may name where returned shards land — `shardsRoot`, a
  sibling optional key to `currentWhen`, e.g. `"shardsRoot": "<Name>/Results/
  shards"` — and every command that reads a position section resolves that
  same directory automatically, exactly as if `--shards <dir>` had been given
  to it. A tick written from real evidence stays checkable everywhere that
  evidence is read, not only at the one command that happened to carry the
  flag. Declare nothing and a `@shard` tick still reads `unmeasured`
  everywhere, exactly as before this key existed — but `gate` and `close`
  now refuse it with `POSITION_SHARDS_UNDECLARED`, not `POSITION_UNBACKED`:
  the tick was never told where to look, which is a different, narrower fact
  than "looked, and found silent". `verify`'s own `--shards` stays
  explicit-only, deliberately: it reports over whichever directory an
  operator names, not a gate the declaration should widen on its own.

  **What refuses here and what averages is a division of labour, not an
  oversight.** This skill refuses and stops. It never averages, pools or merges
  a shard result, because a refusal is general — it needs only the fields the
  declaration marked identical — and an average is not: what may legitimately
  be pooled, and how, is the repository's own question, answered in its own
  harness with its own vocabulary. A forge that averaged would have to learn
  what a cell means, which is exactly the knowledge it may not have.

  And scale is recomputed from what came back, never from what was asked for.
  Three shards planned and two returned is a smaller campaign, not a failed one,
  and the record says which repetitions the verdict actually rests on.

  No service is named here, and none should be. Where the work goes is the
  repository's decision, declared as a backend and a capacity; the launcher
  that knows about it is general machinery, identical for every
  implementation, and now lives in the forge's `remote-execution` skill,
  with service knowledge confined to a single adapter file there.

  This revokes only half of what this rule used to say. The sentence above —
  no service is named here, and none should be — governs what the RECORD
  names, and nothing about it moved: `DISTRIBUTION_DECLARATION` and
  `distribution_state` still name none, and the leak test still holds them
  to it. What is revoked is the half that governed where the launcher's CODE
  lives. A reader who meets that placement quoted elsewhere should read it
  as retired; the sentence beside it never was.
- **And a search is an experiment, declared as one.** The moment a value is chosen
  by looking at outcomes, the thing that chose it needs everything a run needs, and
  three of those are invisible until somebody walks into them. `verify` reports
  `search`: what is being chosen, its `requiredScale`, its `role`, its `tieRule`,
  and — optional, and the one every later reading hangs off — its `record`.

  **Its own scale, declared apart from the one it is running at.** Lowering a
  search to test the pipeline cheaply writes a value found in a landscape nothing
  else trains in, and every later run consumes it without a word. Without both
  numbers the record and the configuration agree with each other and it all reads
  as finished — the same failure the pilot stamp exists to prevent, one experiment
  over.

  **Its own material role, disjoint from the verdict's.** Choosing by outcome on
  the material the verdict rests on makes the verdict report a decision it already
  made, by an amount nobody can subtract afterwards. Carve the role, and fund it
  from material the verdict does not lose — the arithmetic of what the verdict must
  resolve does not bend to make room for a search.

  **A tie rule that was written, not inherited.** `max` leaves the first element
  winning by accident, and where the objective is flat the accident is what
  chooses — which is exactly the stretch where a term is inert and every candidate
  scores the same. Write which way ties go and why.

  No tool is named here and none should be. Which search a problem wants depends on
  the problem: an adaptive sampler returns unequally sampled points, and this skill
  asks afterwards for the whole landscape to support a claim about scale, so
  recommending one would be pushing an output shape that contradicts its own
  reporting rules. What the skill asks is that whatever was used declares itself.

  Declaring a search is optional, because most repositories search nothing. What
  makes it bite is `undeclaredRecords`: a search leaves an artefact where the
  records live, so it has to be named there, and naming it is the moment somebody
  has to say what the thing is.

  The limit, stated rather than papered over: nothing here can check that the role
  is disjoint from the verdict's, because it does not know the material. It can
  only require that the role be named, which is what puts the question in front of
  whoever writes it.

### The pilot, and never launching the long run blind

A campaign that takes a day to run has to be wrong cheaply first. The pilot is not a
rehearsal of the campaign — it *is* the campaign, at a scale small enough to be wrong
in ten minutes.

**What a pilot is, said plainly, because everything below assumes it.** The pilot is
the declared flow walked with the declared notebooks, at whatever reduced scale the
target declares, so that the artefacts that will later be sent have been executed and
read first. Both halves are the definition. A run at a small scale that never opened
the notebooks is not a pilot of the thing that gets sent: it validates one path while
the artefact somebody will hand to a worker — or hand to a reader — is the other, and
nobody finds out until the expensive run comes back wrong. Measured, on a real
repository: of ten declared steps six executed a notebook and four computed by calling
the library directly, and the notebooks those four own, one of them the very file a
remote worker would have been given, were never executed by the flow at all.

- **Two knobs separate the pilot from the full run, and nothing else does.** Every
  number that defines the experiment lives in one configuration; the pilot is that
  configuration with the repetition count and the length lowered. If the pilot is a
  different program it proves nothing about the program that matters.
- **The configuration declares the scale the verdict requires, not only the scale
  running now.** Without both, a record of the pilot and the configuration agree with
  each other and everything looks finished.
- **Time one cell before committing the grid.** An estimate of the cost is cheaper
  than the cost, and it belongs as the notebook's first step rather than as a sentence
  in conversation. Report the measured figure, never the guessed one.
- **Repetitions go in the outermost loop**, so a repetition varies the material it
  draws and not merely the initialization.
- **Every change is exercised at pilot scale.** Adding an arm, adding a test, moving a
  proportion: change it, run it short, look, change it again. That cycle is what the
  pilot exists for.
- **After a revision changes, the short run comes back before the long one.** The arms
  may have moved with the mathematics, and the temptation once the code is adjusted is
  to release the whole thing.
- **Nothing releases the full run except an explicit authorization.** Not a clean
  verification, not a green pilot, not the agent concluding it is ready. Green is not
  permission.

While a run stands at pilot scale, its numbers are never quoted as results — not in
the report, not in the summary, not in conversation.

### The partition, when the comparison trains

This section is about training, so it says the ordinary thing plainly rather than
leaving it to be rediscovered: **propose a training / selection / evaluation split, by
name, in the first draft.** Whatever is fitted learns from the first; anything chosen
by looking at outcomes — a coefficient, a stopping point, a threshold — is chosen on
the second; the verdict is read only from the third. They are disjoint, and nothing
from the third is seen before the verdict.

The general rule this instantiates is in
[Design — a conversation](#design--a-conversation-and-one-question-at-the-end-of-it):
roles kept disjoint, sizes derived from what the measurement must resolve rather than
copied from convention, composition stated and not only size. Here that means: say the
proportions and where they came from, say how each part is drawn, and say what happens
to any part you would carve and not use — if nothing is chosen by looking, the middle
one is not needed and taking it costs material for nothing.

When there are two sides being compared, the split is the same for both and drawn
once. A comparison whose sides saw different material is not measuring the method.

Four things decide whether the numbers mean anything:

- **It is bounded, not shrunk.** The scale comes from what the verdict has to resolve,
  so what it answers, it answers — but it answers one question. A setting sized to
  separate a three-point gap says nothing about an advantage that only appears further
  up, and a number read without its bounds beside it will be taken for more than it
  is. Print them together, every time.
- **Speed buys repetition.** Several seeds on a small setting beat one slow run,
  because one run cannot separate a difference from its own noise. Report dispersion,
  never a bare mean.
- **The slice is stratified, not random.** The proposal requires every class to be
  present in the source collection the local correspondence uses; a random slice can
  drop one, leaving that correspondence undefined. The failure would look like a
  defect of the method and be a defect of the sampling. `benchmark.py` enforces this
  and raises rather than returning a quietly smaller slice.
- **The reduction is identical for both, and the baseline is never edited to fit it.**
  It is the user's prior work. If it cannot be driven into the common setting as it
  stands, pass `None` as its builder: the run records `not applicable` with the reason.

### One table, two settings, and a winner per row

Both settings answer the same question — where does each implementation hold — so
they share one shape and one set of rules, in `verdict.py`. The synthetic sweep is
fast and unit-free; the trained run swaps in a real model over real data. Same table,
different instrument.

Every row declares which direction wins it, and **a verdict is only granted when the
means differ by more than their combined standard error.** Anything closer is
`indistinguishable`. That threshold is the whole reason several seeds are run:
comparing two bare means always produces a winner, because every measurement differs
from every other at enough decimal places, and reporting that is reading noise out
loud. A dimension with no better direction — a parameter count — is reported and not
contested.

**And the threshold needs a floor under it, because below one it inverts.** With a
single repetition the dispersion is zero, so the combined standard error is zero, so
*every* row declares a winner from a bare difference — the rule turns into its own
opposite exactly where the protection was most needed. Declare a minimum number of
repetitions; below it, grant no verdicts, stamp the reason in the header and in the
record, and print the table anyway. Suppressing it would make the pilot a different
program from the campaign, which is the one thing the pilot may not be.

Four more things separate a table that informs from one that flatters:

- **When a claim can be satisfied by degenerating, measure the complement.** A
  distance that falls may be alignment or collapse, and the first number alone calls
  both a success. The measurement that tells them apart is reported beside it, always,
  and neither is reported alone.
- **Report the observed range and how it varies across settings, not only the mean.**
  A claim about scale — that a quantity stays bounded, that it behaves the same
  everywhere — is only a claim until its range is printed. The variation across
  settings is the sharper half: a common scale means the same quantity lands in the
  same range whichever configuration it is measuring.
- **Use paired differences when no single setting resolves anything.** Averaging raw
  values across settings folds each setting's difficulty into the dispersion and
  drowns the effect. The difference between two arms measured within the same setting
  cancels that difficulty, and agreement across settings is what carries a reading
  that no single setting could support.
- **Keep the median artefact, never the best.** Whatever is saved for later inspection
  represents the method only if it is typical. The best of thirty is an extreme of
  thirty draws, and what gets inspected afterwards describes the luckiest run.

Dimensions come from what the proposal claims to improve, not from a generic
checklist. Cost — wall time, peak memory — compares cleanly even when the two predict
on different statistical units. Accuracy needs a metric both sides can carry: the
existing probe in this lineage used a unit-free separation statistic precisely so it
could compare across units, which is worth reaching for before declaring anything
incomparable. Where no such metric exists, the row is `not applicable` with its
reason. **`not applicable` is a legitimate cell; filling it with a number is not.**

Close with the tally: where the new implementation wins, where the baseline does,
what was indistinguishable, and what could not be compared. The reader should not
have to count rows to learn the answer.

6. **Report the layout, never gate on it.** `structure` is part of the answer in
   step 2, so drift is always visible. But it does not stop the flow and it is not
   asked about again: that question belongs to the first pass, and it was answered
   there — including when the answer was "no".
