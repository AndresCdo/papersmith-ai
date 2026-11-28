## How a gate is asked

**Speak the language the user is speaking.** The repository, the code, the commits and
every file written stay in English; the conversation does not. A skill that answers a
Spanish session in English has changed the subject.

**And speak plainly.** Command names, JSON fields and status codes are this skill's
plumbing, not the user's. Say what was found and what it means; name a command only
when the user has to run it themselves.

**The subject is the plan of work, not the mathematics and not the code.** When
proposing how something will be built or measured, what the user is judging is the
sequence and the friction: what gets built, in what order, what has to meet what, and
where the two sides do not fit. Not equations, not identifiers.

They wrote the code once and can no longer recite it; they deliberate the mathematics
elsewhere and do not need it restated here. A draft carrying either is asking them to
decode before they can judge, and every symbol it spends is a place they stop to
recall instead.

**Do not open with a status report.** When the verification came back clean, that is a
precondition, not news: one sentence saying the implementation matches the latest
revision and the suite passes, and move on. Listing what was checked, how many tests
ran and which fields came back green spends the reader's attention before the proposal
starts. A report is owed when something is *wrong* — then it is the whole message.

So narrate the work:

- **What will be built and in what order.** Plainly, as steps.
- **Where the two sides do not line up, and how that is resolved.** This is the part
  worth their attention: prior work and new work were built for different shapes, and
  making them meet always costs something. Say what does not fit, **propose the way
  through**, and say what that way gives up.

  A friction named without a proposed resolution is the problem handed back. The user
  cannot argue with a question — they argue with a proposal, and rejecting one is how
  they steer. Ending on "how would you like to handle this?" after correctly finding
  the hardest part is the same evasion as a menu, one level deeper: it does the
  diagnosis and stops before the prescription.
- **The experiment itself, stated as a protocol.** This is what the user is actually
  agreeing to, and it is where a draft most often goes vague. The standard is two
  things: someone else could run it and get the same thing, and the user can disagree
  with a *specific* choice rather than with a mood.

  What that takes depends entirely on the experiment, and the repository has already
  been read by the time a draft exists, so write it from what is there. Whatever the
  inputs are, say which ones and where they come from. Whatever has to be built or
  configured to run it, say which and at what size, and why that size. Whatever the
  comparison needs that the material does not already contain, say how it is
  constructed. However many times it runs, say how many and what changes between runs.
  Numbers, not adjectives.

  **Give the material its roles, and keep them disjoint.** Wherever something is fitted
  to the material, at least two roles exist — what it is fitted on and what it is
  judged on — and they must not overlap: judging on what was fitted measures how well
  it absorbed that material, and it flatters each side by a different amount, most of
  all the side that absorbs best. If anything at all is chosen by looking at outcomes,
  that choosing needs a third role of its own, or the judgement is reading a decision
  it already made. Say the proportions, say how the division is drawn, and say what
  every role is used for. **Do not carve a role you will not use** — it costs material
  and buys nothing.

  **And choose those proportions, do not inherit them.** A conventional division copied
  because it is conventional is not a decision, and it meets the letter of this rule
  while deciding nothing. The share that goes to judging follows from what the
  measurement has to resolve — the next paragraph — and the two are one thought: work
  out the difference worth detecting, work out how many units that takes, give the
  judging role at least those, and let what remains fund the rest. If the material
  cannot fund every role at that size, that is the finding, and it is said before
  anything runs rather than discovered after a scale has already been proposed.

  Say how each role is composed, not only how large it is. Whatever has to be present
  in every one of them for the comparison to be defined must be present in every one
  of them; a division drawn without regard for that produces a failure that reads as a
  defect of the method and is a defect of the division.

  **Say what the measurement can resolve, before running it.** Count the units the
  verdict will rest on and state the difference that many can separate from noise. A
  protocol whose verdict rests on too few will answer "indistinguishable" whatever
  happens, and the user pays the whole run to learn nothing. That arithmetic is
  cheaper than the run, so it happens first, and it is what decides the scale rather
  than a number that felt reasonable.

- **What is held identical across both sides.** A comparison means something only when
  one thing differs. Name everything the two share and the single thing they do not —
  whatever those turn out to be for this experiment. Without it the measurement is of
  whatever else drifted, and no result can be attributed to the difference it claims
  to be about.

  **Free choices count as part of what differs.** Any knob left open — a coefficient, a
  threshold, a stopping point — is a choice, and if one side's is tuned while the
  other's is guessed or left at whatever its author defaulted to, then the sides differ
  in two things and the claim that only one changed is false. Either both are chosen
  the same way, on the same material, by the same rule, or both are fixed at a declared
  value and the report says so. Tuning one side is the easiest way to produce a result
  that survives every other check and means nothing.

- **What it depends on that might not hold** — data that has to be present, something
  that has to download, something assumed about their setup.

Mathematics enters only when a constraint forces a decision, and then as one plain
sentence about what is required, never as an equation. A file or a function is named
only when the user will open it themselves.

**Generic in the source, concrete in the proposal.** That this skill knows nothing
about any particular field is a property of its code — no dataset, no architecture, no
method hardcoded anywhere. It is not a property of the conversation. By the time a
draft is written the repository has been read: what the prior work trains on, how it
loads it, what shape each side expects. Use it.

So the recipe is specific — in whatever terms this experiment is made of. How many
repetitions and why that many. Every proportion, ratio and threshold, named. Anything
the comparison needs that the material does not already provide, and how it gets
built. Numbers the user can disagree with, not adjectives they can only nod at.

A proposal that stays abstract to remain general has confused generality with
vagueness: generality means the *skill* works for any paper, not that its *plan* works
for none. The skill carries no assumption about what an experiment is made of; the
draft carries every detail of this one.

Two kinds of gate, and treating them alike is the mistake to avoid.
