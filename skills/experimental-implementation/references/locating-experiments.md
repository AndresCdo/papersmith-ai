## How an experiment is located: one convention, shared

`verify`'s per-section drift (`fidelity.drift[].changedSections`) speaks in
experiment ids too: an experiment heading's `[exp:<id>]` is its section label
(`documents[0].section_heading.marker` in this skill's profile), and a legacy `## N`
heading reads through the engine's shared section-label convention
(`skills/_core/conventions/sections.json`). Inside a legacy block both ids
move together (`## 1` wrapping `[exp:E1]` reports `1` and `E1`). A module's
`__provenance__["sections"]` names those ids.

`experimental-deliberation` writes the experiments document, and this skill
reads it, so both read the same convention from one file:
`skills/_core/conventions/experiments.json` (the identifier class, the
declaration marker `exp`, the citation marker `tests`, and the prose form
`(Exp. <id>)`). Edit it there, never in either skill.

- **Canonical form.** An experiment is a heading of any level carrying its
  declaration, `## Experiment [exp:E1] — labelled-budget sweep`. Its block runs
  to the next heading of the same or a higher level, so `### Protocol` under
  it belongs to it. A finding names it as `"experiments": ["E1"]`; `compose`
  replaces exactly that block.
- **Legacy forms, still read.** Before 0.14.0 this skill knew only a bare
  `## N` heading, so published revisions carry either `## N` alone or `## N`
  wrapping a `### Experiment [exp:EN]` heading. Both keep reading; no managed
  revision is rewritten. A legacy `## N` block declares `N` and every
  `[exp:<id>]` nested in it, and the two ids name the same experiment
  (`block_locator.block_aliases`): a finding citing `1` and one citing `E1`
  reach the same block, and `compose` accepts a replacement carrying both. A
  replacement carrying two separate experiments still refuses
  `AMBIGUOUS_REMEDY_TAG`.
- **Crossings into the proposal are a separate form.** `[claims:N]` cites
  the proposal's `\tag{N}` and is resolved by `agree`'s crossing check
  against the proposal, never against this document's own experiments.

## Sharing `__implementation__` with `proposal-implementation`

On a target both implementation skills work on, `src/<Package>/__init__.py`
holds one `__implementation__`, and its `revision` names one revision per
document label: `{"proposal": "r03.md", "experiments": "experiments-<slug>-v02.md"}`.
This skill reads only `experiments` (its document 0); the sibling reads only
`proposal`. A bare string still means this skill's experiments revision,
exactly as before 0.14.0. Bound to a single proposal filename, this skill's
`verify` used to look for that family under `experiments/`, find nothing and
report `fidelity: unknown`. A mapping with no `experiments` entry reads as an
unanswered revision, never as the proposal's name. The details, and the
`undeclared` cases, are in `proposal-implementation`'s
`references/conversion-benchmark.md` under "The implementation declaration".

Under the keyed form, a module bound to the proposal's lineage is the sibling's
to judge: `verify` lists it in `fidelity.otherLineageModules` and keeps it out
of `staleModules` and the headline `fidelity.status`, while
`fidelityByDocument` still judges it under `proposal`. Before 0.14.0 it read
"bound to an older revision" here, so the headline drifted while every entry of
`fidelityByDocument` read `ok`.

## `Data/` is demandable, per product folder

`documents[0]`'s own `dataset_marker` leaf (`**Dataset:**`) makes a
declared dataset demandable: when the bound experiments revision carries
a line-leading `**Dataset:** ...` declaration -- the same marker
`experimental-deliberation`'s own preservation rule already enforces on
this domain's documents -- `verify` reports `{Name}/Data` in
`missingDirs` until that folder exists, exactly as it already does for
`Notebooks/`, `Results/` and `Models/`. Presence only: which files
constitute the dataset is out of scope, matching the other three
categories.

The demand is **per product folder, never at the repository root**, for
three reasons:

1. A run binds to **one method** -- `--name` already carries that
   binding, and the data is the data that method's own experiments use.
2. The same repository's data may not apply to a **different method**
   living beside it under the same clone.
3. A later paper may move the repository to a **different area
   entirely**, whose data is not this one's.

A document declaring no dataset (`dataset_marker: None`, as `documents[1]`
-- the mathematical proposal -- always does) changes nothing: `Data/`
stays undemanded for that document, exactly as before this capability
existed.
