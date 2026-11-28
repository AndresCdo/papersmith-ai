## Scope: two documents, each verified on its own terms

This skill is the SECOND host built on the shared implementation engine
(`_core/implementation/engine/implementation_engine.py`) -- the same engine
`proposal-implementation` already serves, changed by **zero bytes** to add this
domain. Everything here is a profile
(`skills/experimental-implementation/impl_profile.py`), a byte-identical
launcher copy, this doctrine, two agents, and this skill's own sealed corpus.

**Two declared documents, each with its own claim vocabulary.** `documents[0]`
is `experiments/`, label `experiments` -- the experiments document this skill
originally verified alone (change `the-second-skill-the-seam-was-for`, slice
A). `documents[1]` is `proposals/`, label `proposal` -- the mathematical
proposal this protocol answers to, added by change
`the-second-document-verified-on-its-own-terms` (slice C). Document 0 declares
no per-document overlay and keeps resolving from the top-level scalars below,
byte-identical to slice A; document 1 declares its own complete overlay (all
five leaves: `claim_key`, `locus_key`, `remedy_locus_key`, `notation_keys`,
`citation_pattern`), matching `proposal-implementation`'s own established
`equations` vocabulary for this domain -- never inheriting document 0's
`experiments` vocabulary by omission.

`verify`'s `fidelity.fidelityByDocument` now reports one independent status per
document, each derived from that document's own claim-key module scope: a
module implementing document 0's claims can drift while document 1 stays
clean, and the reverse. A finding may name either or both documents
(`"document": "experiments"`, `"document": ["experiments", "proposal"]`, ...);
each named document's citations are matched against that document's OWN
`citation_pattern`, never a pattern shared across both. Cross-document
agreement (a single verdict combining both documents) and a successor composer
remain follow-on changes (B, D), not built here.
