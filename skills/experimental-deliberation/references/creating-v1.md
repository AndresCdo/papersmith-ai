When `STATUS` reports zero managed revisions, create v1 explicitly with `CREATE_INITIAL_REVISION` (see [usage examples](usage.md)). The engine loads the declared sources for this one call and composes v1 from your idea text plus those source fragments, included **verbatim** under a `## Reference Sources` heading, one `### <path>` subsection per fragment (`initial-revision-renderer.ts`, `renderFromIdea`) — verbatim except for each fragment's own headings, which are escaped into plain text (see below).

**v1 is checked, not exempt.** `initial-revision-creation.ts` imports `violations` from the canonical-form gate and runs it against the composed v1 markdown before any write: a candidate that fails [The canonical form](#the-canonical-form) is refused with `status: 'blocked'`, `code: 'INITIAL_REVISION_CANONICAL_FORM_VIOLATION'`, and nothing is written. This is the same `violations()` check the successor path runs — not a second gate, the identical one. The composed v1 also runs the structural pre-publish validation every later accept turn runs over the whole document (size and reserved bytes, well-formed display blocks, standalone ATX headings): a failure is refused with `code: 'INITIAL_REVISION_CANDIDATE_VALIDATION_FAILED'`, its message naming the rule (for example `atx-heading-standalone`) and the offending line, and nothing is written. Without it, a v1 carrying a heading fused into prose would publish and then block every successor.

So the concrete consequence: because v1 has no skeleton and injects no placeholder, **both of this domain's declared labels must already exist in your idea text or in a required source** (`proposals/`, `guidance/data-paper/`) before `CREATE_INITIAL_REVISION` can succeed at all — a `**Validation scheme:** TBD` skeleton would block every v1 forever, since the denylist refuses it too. The same discipline applies to a filled results table pasted verbatim from the area benchmark's guide: it fails `report-table-fabricated-value` at v1 exactly as it would on any successor. Strip it to headers with empty cells, or cite the source instead of pasting it. The same applies to any URL arriving from a source without a verification tag.

**Your idea needs at least two sentences.** The engine derives the document's
title from the first sentence and its section heading from the second, each
without its terminal `.`, `!` or `?`, and then writes the whole idea verbatim
as that section's body: the headings are labels, the body keeps your full text. With no
second sentence both resolve to the same text, `# X` and `## X` come out
byte-identical, and every later attempt to name a place in that document is
ambiguous. `CREATE_INITIAL_REVISION` refuses that outright --
`code: 'INITIAL_IDEA_SINGLE_SENTENCE'`, nothing written -- rather than
publishing a v1 that cannot be edited afterwards. A sentence ends with `.`,
`!` or `?`: a line break is not a sentence boundary, so an idea laid out over
several lines still counts as one until it is punctuated.
