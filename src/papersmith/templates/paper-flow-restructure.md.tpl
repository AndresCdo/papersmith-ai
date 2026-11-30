## Paper construction flow (restructure line)

This workspace rebuilds a base draft the operator already wrote: its problem
tree, its hypotheses and its experiments become the paper's sections, each
approved by the operator before it is written. It was created with
`smith init --kind restructure` (`paper_kind: "restructure"` in
`.papersmith/config.json`). The draft is reconstructed by `draft-evaluation`
under `.papersmith/revisions/draft-evaluation/` (`artifacts.json`); the line's
rebuild step reads it and refuses any element that has no quote and no
`unclear` entry. Its sections live in `sections-restructure/`, and the command
center (`smith ui`) shows these steps as its phases, each locked until the one
before it passes, with the operator's section approvals as gates.

1. **Harness**: `smith status .` and `smith audit . --check-drift`;
   `/upgrade-project` when the workspace runs an older release.
2. **Reading the base draft**: the draft and its reconstruction are read; every
   element the draft does not state is recorded as `unclear`, never invented.
3. **Problem tree**: the central problem, its causes and their effects, each
   with a quote from the draft or the `unclear` marker. The operator approves
   the tree before the hypotheses.
4. **Hypotheses**: one per branch of the tree, each with the observable that
   would refute it. The operator approves them before the experiments.
5. **Experiments**: the experiments that test each hypothesis, their data and
   their comparisons. Only the experiments the operator approves are described.
6. **Section approval**: each rebuilt section (problem tree, hypotheses,
   experiments) is approved by the operator before it is written. A section the
   operator has not approved is not written.
7. **Scaffolding, declarations and writing**: `/paper-writing` opens the
   `paper/` tree from the restructure section contracts in `sections/` and
   `sections-restructure/`, and writes one approved block at a time. Every claim
   needs a source that holds it.
8. **Figures**: `/figure-review <figure id>` checks a compiled
   `paper/Figures/<id>.pdf`.
9. **Paper**: compile `paper/main.tex` to `paper/main.pdf`.
10. **Audit** (transversal): `smith audit .`. Audits report; they never repair.

The human gates are the approval of each rebuilt section and the launch
decision. An agent never passes a gate on the operator's behalf.
