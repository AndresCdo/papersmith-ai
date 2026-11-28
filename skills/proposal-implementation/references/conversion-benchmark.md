## Conversion, then benchmark

Run `probe --revision <latest>` and follow its `nextStep`. The order it reports is
not a preference.

**A baseline is asked about first.** Without one there is nothing to compare, and
then the backend is nobody's business: numpy is where the mathematics is proved —
no autograd, no device, no optimizer to mask a wrong formula — and for a proposal
nobody is going to train, that is where it belongs and where it can stay. Demanding a
conversion there would ask for work with no purpose and make a finished
implementation read as unfinished.

**With a baseline, the conversion comes before the comparison**, because an
implementation computing with numpy cannot be trained at all. Proposing a benchmark
first would ask the user to approve a run that cannot happen.

The verification before all of this does not care which backend it finds. It is a
static reading — the revision each module is bound to, an invariant for every claim,
a test for every invariant, no assertion that cannot fail — and the suite is run with
whatever interpreter the target has. Both work the same whether the implementation
computes with arrays or with tensors, because which one is right depends on the stage
the proposal is at, not on this skill's preference.

### The implementation declaration: `revision` and `premises`

`src/<Package>/__init__.py` carries `__implementation__` — one literal, two
blocks, `{"revision": "", "premises": {}}` — beside the target's own
`__levels__`/`__steps__`/`__records__`. These are facts about the METHOD, not
about the comparison, so they live in the method's own package rather than in
`src/<Package>_Benchmark/`, which is the comparison's own file:

    __implementation__ = {
        "revision": "r01.md",
        "premises": {
            "prediction": "a class label per subject",
            "statisticalUnit": "subject",
            "metric": "balancedAccuracy",
            "direction": "higher",
        },
    }

**`revision` and `premises` are asked by this flow, never invented.** `revision`
names the managed revision this declaration is bound to — a filename under
`proposals/`, not a value `materialize.py` or any other tool fabricates.
`premises` says what kind of prediction the protocol assumes, over which
statistical unit, by which metric and in which direction it is judged;
nothing downstream validates its content — it is written for a person
reading a drift report beside changed sections, not for a check to parse.
This is Flow A's ask for `revision` and `premises`, at step 8, above.

**One package, two skills: key `revision` by document label.** When
`experimental-implementation` works on the same target it reads the same
`src/<Package>/__init__.py`, and a single name cannot be both a proposal
revision and an experiments revision: each skill would read the other's name
as its own (`verify` then discovers nothing for that skill and reports
`fidelity: unknown`). Name one revision per document label instead; each
skill reads only its own document's label (`proposal` here, `experiments`
there) and neither goes stale because the other moved:

    __implementation__ = {
        "revision": {"proposal": "r03.md", "experiments": "experiments-<slug>-v02.md"},
        "premises": {...},
    }

A bare string keeps its old meaning (this skill's own document), so existing
targets read exactly as before and nothing rewrites them; switch to the keyed
form by hand when a second skill starts binding the package. A mapping with no
entry under this skill's label leaves its revision unanswered: with empty
`premises` the declaration is `undeclared` and its detail names the missing
label; with `premises` answered, `materialize --stage objects` refuses
`OBJECT_MAP_NOT_APPROVED` naming `revision`. Any other lineage's name is never
read here. A value under the label that is not a string makes
the declaration `undeclared`. `verify` and `probe` read the narrowed name; the
full mapping travels as `revisionByDocument` on the reader's contract.

Under the keyed form, a module whose `__provenance__` revision belongs to
another label's lineage (the same filename family as that label's mapped name,
digits aside, so an older revision of it counts too) is the other skill's to
judge: `verify` lists it in `fidelity.otherLineageModules` (`{module, label,
revision}`) and keeps it out of `staleModules`, `drift` and the headline
`fidelity.status`. Before 0.14.0 it read "bound to an older revision" and
drifted the headline of both skills on every shared target. A module of this
skill's own lineage goes stale exactly as before, and a bare string binds no
other lineage, so every module is judged here.

| Literal | Filled by | When |
| --- | --- | --- |
| `revision` | Flow A step 8 | Proposed as step 1's `latest` and confirmed inside the authorization approval, before any code that approval authorized is written |
| `premises` | Flow A step 8 | Carried across from the protocol the gate was granted on, field for field, in the same approval |

The other three declarations beside it — `__levels__`, `__steps__`,
`__records__` — are the target's own first-flow declarations, filled in as
that flow is walked, never by this skill's own object-map gate. `authored_package_init`
prefills all four empty, with guidance comments, the moment
`src/<Package>/__init__.py` is scaffolded.

### The benchmark declaration, and its five blocks

`src/<Package>_Benchmark/__init__.py` carries one literal, `__benchmark__`, and
every check downstream of it — `search`, `distribution`, `report`, the wiring
crossing behind `wiring-first`, `probe`'s whole ladder — reads that one dict
and nothing else. It is a **harness** destination, not a scaffold one: the
kit ships it with all five top-level blocks present and empty
(`assets/kit/src_benchmark/__init__.py`), but `materialize --stage harness`
writes it only once a comparison has been accepted (see
[`nextStep: "benchmark"`](next-step-benchmark.md#nextstep-benchmark--propose-the-wiring-then-train-both-and-measure)) —
never at scaffold time, and never for a target whose comparison was declined
or whose acid test was run instead. Before acceptance there is no file at
all; once it is materialized, what it does not yet have is anything written
into it:

    __benchmark__ = {
        "arms": {
            "baseline": {"sections": ["3.1"]},
            "proposed": {"sections": ["3.1", "3.4"]},
        },
        "search": {
            "what": "the regularization weight",
            "requiredScale": {"epochs": 20, "seeds": 3},
            "role": "validation split",
            "tieRule": "smallest value within one standard error of the best",
        },
        "report": {
            "renderers": ["tables.render"],
            "conclusions": ["tables.conclusion"],
            "figures": ["figures.curves"],
            "dimensions": {"accuracy": "higher", "seconds": "lower"},
        },
        "entry": {
            "module": "Example_Method_Benchmark.benchmark",
            "function": "run",
        },
        "distribution": {
            "axis": "seed",
            "poolable": ["accuracy"],
            "perEnvironment": [],
            "perRun": [],
            "identicalAcrossShards": ["datasetSize"],
        },
    }

Which step fills which block, so that "somebody fills it in as the work happens"
names a somebody:

| Block | Filled by | When |
| --- | --- | --- |
| `arms` | Flow B's `wiring-first` rung | Once an arm is wired and the sections it exercises are known |
| `search` | Flow B's `search-first` rung | Once a search is actually run and has a scale and a tie rule of its own |
| `report` | Flow B's `report-first` rung | Once the renderers and conclusions exist to name |
| `distribution` | Flow B's shard work | Once a run is actually split across machines |
| `entry` | Flow B's harness placement | Once the harness module exists and its own entry point is known |

Every row is the same rule: a block is written when the work it describes has
happened, and never before.

**`arms`, `search`, `report` and `distribution` are never invented.** Each is
read off the work as it happens — an arm's sections once it is wired, a
search's own scale and tie rule once one is run, a report's renderers once
they are written, a distribution's axis and partition once a run is actually
split across machines. Flow A stops at the empty container for every one of
them; filling them in is what the later steps of this skill are for.

**Emptiness means something different at the block level than inside one.** A
container that has been written into can legitimately stay empty —
`perRun: []` is a declared, measured fact about a run that never divides per
repetition, and `distribution` reports it as answered, not missing. A whole
block still at its scaffolded empty value is not that: no repository ever
means "I measured that `distribution` is empty" before a single shard has
run. `declare-first`, below, is what tells the two apart.

**`undeclared` covers a blank declaration, not only a missing one.** Both a
target with no `src/<Package>_Benchmark/` directory at all (`absent`) and one
whose `__init__.py` parses but leaves every block at its scaffolded, empty
value (`undeclared`) are read the same way by `search`, `distribution` and
`report` — as nothing yet said, not as a finished declaration that happens to
say little. `probe`'s `declare-first` is narrower than that (D4): it fires
only on `undeclared`, never on `absent` — a target with no benchmark package
at all is the ordinary pre-acceptance state and falls through to the
comparison offer or the decline pair instead, never to "declare" a file that
deliberately does not exist yet. Once any one block is answered, the
declaration is `declared`, and each block reports its own state independently
from there.
