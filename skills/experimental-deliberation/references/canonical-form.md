### The verification-tag convention

Every external URL in the document carries exactly one of two tags, **immediately after it, on the same line**:

- `[pending-verification]` — nobody has reached this URL yet.
- `[verified: YYYY-MM-DD]` — a search in the run of that date reached it.

**The absence of a tag is itself the violation** (`url-without-verification-marker`). That is the entire point of the convention: the bytes cannot know whether a search ran, so "did not come from a search" is only decidable if silence is the failure. A URL a model invented from memory cannot be published by saying nothing about it.

The details, all of them tested:

- The date must be a full `YYYY-MM-DD`. `[verified: 2026]` does not satisfy the rule — a bare year is not a run.
- `[checked]`, `[ok]`, or any other spelling does not satisfy it. Exactly those two forms.
- "Immediately after" is load-bearing. A tag further along the line does not vouch for an earlier URL, and a tag written *before* the URL vouches for nothing. Otherwise one verified link would cover an unverified neighbour.
- The only bytes allowed between the URL and its tag are what the URL was wrapped in or ended by: a closing paren and ordinary sentence punctuation. So `[the repository](https://example.org/alpha-net) [pending-verification]` is the normal, correct way to cite one.
- Sentence punctuation is not part of the URL: `…/alpha-net.` cites `…/alpha-net`, and the stripped period lands in the trailing text where it correctly fails the tag rule.

A `[verified: …]` date also makes staleness visible instead of permanent. When you re-verify in a later run, update the date.

### No fabricated value in a report table

In a report table's body, every cell past column one must contain no digit (`report-table-fabricated-value`). A report table is a **promise about a future run**: its body cells are slots, and a number in one is a result nobody measured.

Three exemptions, and the distinction between them is the rule:

- **Column one is exempt.** It is the row *label* — what is being reported on, not a reported value. `| Adapted (k=3) | | |` is a name, not a result.
- **Baselines tables are exempt entirely.** A baselines table is a **reference**, not a promise: a venue year, a parameter count, a published figure all legitimately belong in its cells.
- **Parameters tables are exempt entirely.** A parameters table is a **declaration** of settings the plan fixes now — a learning rate, a batch size, a seed list — not a slot a run fills, so its numbers are decided rather than measured.

What declares either kind is one thing and one thing only: the table's **first header cell**, read whole and case-insensitively. `Baseline` or `Baselines` makes a baselines table; `Parameter`, `Parameters`, `Hyperparameter` or `Hyperparameters` makes a parameters table. Nothing else distinguishes them: a first header cell that merely contains the word (`Parameter count`), or the word in any other column, leaves the table a report table under the rule. So if you want an exemption, spell the header that way; if you do not want it, do not — and never put a result in a parameters table to get past the rule, because a measured value there is exactly the fabrication the rule exists to refuse.

Numbers in prose, outside any table, are never touched by this rule. A learning rate, a seed count, a split year in a protocol paragraph are all fine.

### A baseline owes a reader two things

Every body row of a baselines table whose first cell is non-empty must carry:

- a repository URL (`baseline-missing-repository-url`), and
- a venue year — a four-digit year in the 1900s or 2000s (`baseline-missing-venue-year`).

The check strips verification tags before looking for the year, so a freshly `[verified: 2026-09-08]` URL never stands in for a venue the row does not name. An empty first cell is not a baseline, so a spacer row raises nothing.

### The two declarations a plan owes

Two more labels, matched anywhere in the bytes (no named section required), using the same bold shape `**Success criterion:**` already uses:

- **`**Dataset:** <name and split>`, exactly once** (`dataset-declaration-missing` / `dataset-declaration-repeated`). Zero and two-or-more are both refused — two lines are an ambiguity about which dataset the plan uses, and the engine will not pick one silently. A value that reduces to a placeholder (`TBD`, `n/a`, `pending`, …) is refused exactly like an empty label: a presence rule alone guarantees the line exists, not that it says anything.
- **`**Validation scheme:** <test, seeds, repetitions>`, exactly once** (`validation-scheme-declaration-missing` / `-repeated`). The value must also name a statistical test, its seeds and its repetitions, or it is refused: naming no test (`validation-scheme-without-test`), no seeds clause (`validation-scheme-without-seeds`), or no repetitions clause (`validation-scheme-without-repetitions`). There is no closed vocabulary of test names — a legitimate test never seen before is accepted, and a denylisted placeholder or a bare statistical output (`p-value`, `significance`) alongside a real test does not block it. A seeds clause accepts `seeds`, `semillas`, `initialisations`, `initializations` or `runs`, each still paired with its own digit in the same clause.

Both rules are hard blocks, at the same severity as the four above: never an acknowledged loss, always a refusal. The dataset also becomes a preservation atom (below); the validation scheme does not — a presence rule guarantees a dataset line exists in every published version, but not that it is the *same* one, and a silent swap between versions invalidates everything the `validated` stage searched.
