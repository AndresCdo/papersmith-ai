### Move 0, in detail

Enumerate the closed set from the running code and from the documentation, as
two independent derivations, before forming any opinion about either. Treat
every enumeration produced by reading as a **candidate** until something
executes. Move 0 also compares any unhedged numeral in the subject's prose
against the enumeration that immediately follows it.

A guarded vocabulary is a closed set too, so its **reach** is Move 0's
subject as well, via `roster`'s optional `guardReach` recipe block. For every
member the block's own driven `producer` derives, `identifier_variants`
derives that member's plural, underscore-joined, and case-joined forms --
never a claim about correct English pluralisation, only a probe for shapes a
word-boundary matcher can measurably fail to reach, since `_` is itself a
word character in that pattern language. The guard is then driven for real
with each form, never matched against a recipe-declared pattern compiled
with `re`, which would be a hand-copy of the subject's own source living
beside it, free to drift. A control runs first: the bare guarded member
itself MUST be reached, or the finding is `kind=guard-never-fires` once, not
one `kind=guard-unreachable-variant` per identifier form. A subject exposing
no driveable guard for a declared `guardReach` block is `kind=no-driveable-
guard`, the `no-closed-roster` idiom reused verbatim -- reported, never a
silently empty roster.

The same drive answers a second, narrower question: whether the guard's
verdict is measuring identity or content. Substitute the guarded member with
a neutral token nothing could collide with and drive the guard again; if it
now passes, the guard's verdict moved when the identifier moved and the
content did not, and the result is `identity-measured`. If it still refuses,
the probe could not determine that, and the result is `not-determined` --
`IDENTITY_MEASURED` is a closed two-value roster with no third value ever
meaning "the content is specific," because that would be a reading, not a
measurement. Every such payload also carries the `READING_DIFF_LIMIT`
sentence, regardless of verdict: a rename-insensitive guard proves its own
matcher tests identity, and proves nothing whatever about whether the
content behind it is still specific.

### Move 1, in detail

Construct what the documentation says the producer should emit, from the
documentation alone, and diff it against what the producer actually emits. This
is the only move that catches the document and the producer drifting apart while
each stays internally consistent. It is only sound under the conditions below.

`structure`'s `fromZero` side now drives a real external `claude -p` process
through a `driver` step. The three tests that exercise this for real
(`FrozenPayloadTests.test_structure_payload_carries_frozen`,
`StructureSelfProbeTests.test_the_shipped_recipe_drives_a_real_external_process`
and
`NothingWasRepairedTests.test_a_structure_run_leaves_the_subject_and_its_ground_untouched`)
default to skipped and opt in only with `SKILL_AUDIT_LIVE_DRIVER=1`. Before
any change to `run_box_step`, `BOX_STEP_KINDS`, `DRIVER_ENV_ALLOWLIST`, or the
shipped recipe's `driver` step, run
`SKILL_AUDIT_LIVE_DRIVER=1 .venv/bin/python -m unittest tests.test_skill_audit.FrozenPayloadTests.test_structure_payload_carries_frozen tests.test_skill_audit.StructureSelfProbeTests.test_the_shipped_recipe_drives_a_real_external_process tests.test_skill_audit.NothingWasRepairedTests.test_a_structure_run_leaves_the_subject_and_its_ground_untouched`
so the change is proven against the real driver mechanism, not only against
its default-skipped shadow.

The gate is not a convenience. `subprocess.run`'s own timeout reaches the
agent it started and nothing the agent started in turn: those children are
reparented and keep working long after the driver step has been recorded as
timed out. They work inside `implementations/`, which is also where this
suite's own throwaway boxes live and what several of its assertions compare
before against after. An ungated site therefore does not merely cost time --
it injects a nondeterministic writer into the directory the rest of the suite
is measuring, and the failures land on whichever unrelated test is running
when it writes.

### The constructed child environment

`constructed_child_env` is the one place a driver-kind child environment is
built, shared by `run_box_step`'s `driver` step-kind and
`run_sensitivity_drive`'s producer drive. `PYTHONDONTWRITEBYTECODE=1` is
injected into every such environment **unconditionally** -- never inherited
from the parent process, and never satisfiable by declaring it in a
recipe's `env` list. The name stays out of `DRIVER_ENV_ALLOWLIST` **on
purpose**: a recipe naming it explicitly is refused `Unprobeable`,
deliberately, not an oversight. Widening the allowlist to admit it would
turn the purge into a value a recipe could opt out of, and a same-size
mutation could then execute a cached `.pyc` again -- the exact trap this
paragraph exists to keep shut.

### Move 6, in detail

Invert every lock the audit leans on, and watch it fire, through the
`inversion` subcommand. The mutation sweep is bounded, not exhaustive: a
**guarded fact** is the `(file, line, literal)` triple a named test asserts
on, sourced **only** from the invoking probe recipe's own declared
`mutations` block -- never listed by hand, and never derived from the
subject's own lock roster in v1. Facts the sweep did not reach are named in
`## Unchecked`, never silently dropped.

The observing run each guarded fact declares is driven once, unmutated,
before the first byte is touched: a subject whose observing run is already
red is refused `Unprobeable` `kind=baseline-not-green`, with no file mutated
and no finding emitted -- against an already-red suite, every guarded fact
would report `fires`, having proven nothing.

One subprocess test-run per guarded fact, serial, each restored before the
next. **Hard cap: eight guarded facts per run**, plus this subcommand's own
`--timeout`, applied to each observing run; overflow lands in `##
Unchecked`. A wall-clock budget was considered and rejected: it would make a
report's contents depend on the machine that produced it, so two runs of the
same audit on different machines could disagree about what was checked --
the same class of defect as "green by accident of the machine." A count cap
is deterministic and travels with the report.

Restore discipline, inherited from the table below: `sha256` before, write
the mutation, run, apply the **inverse patch**, re-`sha256`, assert equality.
Never `git checkout --`. A restore that does not reproduce the digest halts
the sweep as `Unprobeable` -- a damaged tree is an inability to look, and the
sweep must not keep mutating. Invert the effect the guard asserts, not the
comparison around it: flipping `==` to `!=` only changes which subset is
excluded and yields a different wrong answer, never the absence of the fact.

A guarded fact whose mutation leaves the suite green is **not** simply an
obsolete guard: condition 2 proves the bytes moved, and nothing proves
behaviour moved along with them. The cause may equally be an **equivalent
mutant** (the bytes changed, the behaviour did not) or a **degenerate
fixture** (the fixture's own correct answer already equals the mutant's
output) -- both measured defects from the source session, not hypothetical.
Every such finding is adjudicated `not adjudicable`, sitting under `##
Not adjudicable` with the rest of that verdict's findings, and its own
remedy is a three-way verdict, never build-or-delete: `- Remedy: delete`
when the guarded fact no longer exists; `- Remedy: update` when the fact
exists but moved, or the test measures it wrongly; `- Remedy: undecided:
<reason>` when the split itself cannot be made, and that reason MUST name
one of `obsolete guard`, `equivalent mutant`, or `degenerate fixture`, or
state that none could be determined -- defaulting to `obsolete guard`
when the cause is undistinguished is the exact overclaim this paragraph
now refuses. **v1 ships no delete-versus-update classifier.** A prior
draft of this doctrine named `check_citations.py`'s `symbols_in`/
`repo_symbols` as the precedent for deciding that split by AST existence-
checking; that tool **does not exist in this repository**, so v1 cannot
reuse it and does not imitate it either. Every v1 not-adjudicable finding
therefore carries `- Remedy: undecided: <reason>` only -- `delete` and
`update` remain in the validator's own accepted vocabulary, for a
human-authored report, but v1's own emitter never produces either until a
later change ships that classifier. **The auditor still never deletes a
test.** It reports, in the three rosters at the top of `## Not adjudicable`,
and the finding still gets its own `## Repair units` row with a
changed-line forecast, so the next change picks it up as a work item.

Every Move-6 finding, whatever its verdict, also carries `- Reachability:
fires: <what this does not prove>` or `- Reachability: silent: <what this
does not prove>`. A red mutation proves the guarded fact's lock **fires**;
it never proves every consumer of that fact was exercised, which needs
Move 0's own enumeration over every field a producer emits, not a single
substitution. Stating reachability rather than coverage is what keeps a
passing inversion sweep from being read as a stronger claim than it is.

### Move 8, in detail

Every earlier move probes one closed surface in isolation. This one drives the
documented flow itself, step by step, against a real shared box, and asks
whether each step's own declared expectation still holds once it actually
runs. A step matching its own expectation is `passed`, whatever its exit code
— a documented refusal is a pass. The first step whose observation
contradicts what it declared is the stall, named by its index; every gate at
or after that index is `unreached`, and the report carries it under
`## Unchecked`, never under clean. A step declaring no expectation at all is
refused before it runs: a gate that asserts nothing is not a gate.

A step that reports success is not a step that produced. `walkthrough` takes
a digest of the shared **box** -- never the subject -- before and after each
driven step, and grades what actually changed against that one step's own
declarations: a step not declared `readOnly` that leaves the box
byte-identical is reported as having produced nothing, whatever it exited; a
step declaring `roots` is measured against them, and a change wholly or
partly outside its declared `roots` is reported as writing into a tree it
does not own; a step declared `readOnly` is exempt outright. The digest
covers the box, not the subject, because every step already runs with its
`cwd` inside the box -- digesting the subject would fire on every step of
every correct flow. Separately, and independently of any one step's own
grading, the subject tree is digested once before the whole flow and once
after: `walkthrough` never writes into the subject at all, so any change
there halts the sweep `Unprobeable kind=step-escaped-the-box` -- an
inability to look, never a finding, the same reach `structure`'s own
from-zero build already had and `walkthrough` did not.

### Move 9, in detail

Every earlier move derives at least one side of a comparison from a real
process or a real table. This one takes both sides as given -- two supplied
readings of one prose surface -- and asks only whether they agree, never
whether either is right. Two readers agreeing proves the prose has **one
reading**, never that it is closed, and `comparison` stays the literal
`not-run` for a surface compared this way, permanently. Four independent
barriers hold this: an AST lock proving the subcommand never calls
`doctrine_side`, `probe_code_side`, or `finish`; a structural lock proving
`closed_seen` is assigned `True` at exactly one site, inside `run_roster`,
fed only by a `doctrine_side` status; the literal `not-run` comparison, held
as a constant rather than a computed value; and a behavioural lock proving a
reading naming more than a real code side never yields an `unregistered`
key at all. A supplied reading may propose a candidate for a later gate; it
may never itself close a comparison.

### Move 10, in detail

Every earlier move asks whether a documented set and a running set agree.
This one asks a different question of a single reported value: was it
computed, or was it typed in? Materialize the subject into a copy -- `##
Frozen` pins the real subject's digest for the whole report, so the real
subject is never touched -- then remove one declared input at a time from
that copy, re-drive the subject's own declared producer, and re-read the
declared results site. A declared value that never moves across every
input it was checked against, up to a bounded cap, is `not adjudicable`:
a fact with no computation traceable to it. The candidate `(output,
input)` pairs are never listed by hand; they come from the subject's own
declared results table, the same `declared` site grammar `structure`
already uses.

An inverted control runs first, exactly as it does before the real
ignorant drive: every declared input is removed **at once**, and the
producer is proven to notice -- either by refusing, or by the declared
values changing from what the freshly-copied box already held before
anything ran. Without that proof, the sweep stalls rather than accusing a
producer it never reached: it cannot tell "never read the box" from
"every value is typed in", and guessing would make those two
indistinguishable forever. Only once the control passes does a per-input
`unchanged` cell mean anything.

The baseline drive, with every declared input present, must then exit
`0`. A producer that refuses even with its box intact passes the control
and fills every cell with `producer-refused`, so the sweep stalls
(`kind=sensitivity-baseline-refused`) rather than report a matrix measured
against values the producer never computed.

**Hard cap: four declared inputs varied per run**, sorted-first-four for
determinism -- overflow lands in `## Unchecked`, naming the total. A count
cap, never a wall-clock budget, for the same reason Move 6's own cap is
one: a time budget would make a report's contents depend on the machine
that produced it. Restore discipline is inherited from Move 6 verbatim:
`sha256` before, remove, drive, write the exact bytes back, `sha256`
again, assert equality -- never `git checkout --`, which has no target
here at all, since the copy is not tracked by git.

### Move 11, in detail

The ten earlier moves all ask whether the subject is correct. None asks
whether the subject lets its operator out. Measured on a sibling skill: of
51 reported keys naming a state a human must act on, eight had a mechanical
exit and none published it -- getting out of one required reading the
skill's own documentation, finding a payload's shape by grepping its test
suite, and rebuilding an input by hand.

Per state a recipe declares: a state the recipe or subject marks a human
judgement is `judgement`, reported and never a finding -- publishing a
command for a judgement would be worse than the silence. A state with no
such declaration is searched, through the recipe's own declared `site` and
`extract`, for a published act; none found is `unstated`, a finding,
reported with the driveable range that was searched. The audit does not
guess at an unpublished exit's identity: locating one would mean searching
the subject's surface for an act that would clear a named state, and any
name-similarity heuristic is a guess this skill refuses everywhere else.

A found act passes an admission gate before any process starts: split into
a list of strings, refused if that split is empty; refused if it carries a
shell metacharacter (`;`, `|`, `&`, `$`, `>`, `<`, a backtick, or a
newline), because this tool never sets `shell=True` and passing one through
literally would misreport a shell command as broken; and its `argv[0]`
resolved under `--subject`, under `--repo-root`, or named in the recipe's
own declared interpreter allowlist -- the `DRIVER_ENV_ALLOWLIST` precedent,
applied to an operator-authored act. Anything else is
`published-but-unparseable`.

An admitted act then runs for real, inside `materialize_subject_copy`'s own
copy so an exit that repairs repairs only that copy, through
`constructed_child_env` for its environment and this subcommand's own
`--timeout`. **`published-and-ran` deliberately does not read the act's own
exit code** -- the requirement is that the act can be reached, not that it
succeeds; an act that runs and refuses has been published and can be run,
and judging whether its refusal was correct is a different question this
probe does not ask. A missing binary is `published-but-not-executable`; a
hang is `published-but-timed-out`.

The real subject is digested before and after the whole sweep, exactly like
every other box-owning move: a change reaching it is
`Unprobeable kind=exit-escaped-the-box`, the sweep halts, and `erase_box`
still runs in a `finally`.

### Move 12, in detail

Move 0 enumerates a closed surface from both sides and is correct to do so.
This asks a narrower question of one side alone: for a check the subject
declares complete over a set, is its own iteration source *derived* from
the subject, or *bounded* -- a literal collection, a single module's
namespace, or a subset filtered before the assertion runs. Measured, four
times in one session: an enumerator of refusal codes walking one
function-name prefix inside one file, invisible to 42 codes raised
elsewhere; a check documented as "enumerated from the signature" that
skipped any function without a particular parameter; a helper collecting
"the notebooks the steps run" by matching any string literal with that
suffix, so a mutation replacing the call while leaving the literal survived
it; and a check hand-listing four names that lagged reality by two.

`probe_code_side`'s whole argument is that no source of the subject is
parsed, so the subject may be written in any language. Move 12 does the
opposite on purpose, on a **check's own source**, never the subject's, and
so cannot live inside `roster` without forking a second code-side
derivation there -- `ast` is the one new stdlib import this move admits, and
`enumeration-reach` is its own subcommand for exactly that reason. A
check's own name and docstring are its stated claim, read and reported
verbatim; the tool never adjudicates whether that claim is universal, only
what the check's own iteration source actually is. A check whose site does
not end `.py`, or whose source does not parse as Python, is
`unreachable-for-this-language`, never guessed at.

**A check that says it derives and enumerates by hand is worse than no
check**, because nobody looks at it again -- the whole finding, and the
reason a derived enumeration is reported plainly, never escalated: it is
not a finding, it is the check working as documented.
