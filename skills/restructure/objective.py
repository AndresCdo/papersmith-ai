"""The restructure skill's objective: where a rebuilt base draft has to arrive.

Held equal to the `## The objective flow` table of `SKILL.md` by `tests/test_restructure_skill.py`.
The module that does the work is the rebuild step of `skills/_core/command_center/`.
"""

OBJECTIVE_FLOW = {
    "purpose": (
        "rebuild a base draft the operator already wrote around its problem tree, its hypotheses and its "
        "experiments, each section approved by the operator before it is written"),
    "stages": [
        {"stage": "read",
         "establishes": "the base draft and its reconstruction (artifacts.json from draft-evaluation) are read, "
                        "and every element of the reconstruction has a quote from the draft or an unclear entry",
         "behindWhen": "the reconstruction is missing, or an element has neither a quote nor an unclear entry"},
        {"stage": "rebuilt",
         "establishes": "the problem tree, the hypotheses and the experiments are written as the sections of "
                        "sections-restructure/, each element carrying its quote or its unclear marker",
         "behindWhen": "a section is missing, or the rebuild step refused an element without a quote or an "
                       "unclear entry"},
        {"stage": "approved",
         "establishes": "every rebuilt section is approved by the operator and archived, so the paper's sections "
                        "are the approved ones and nothing else",
         "behindWhen": "this is the arrival; it is behind nobody"},
    ],
    "arrival": (
        "every rebuilt section of the base draft approved by the operator, each element carrying a quote from "
        "the draft or an unclear marker, and nothing written that the operator did not approve"),
    "humanStops": [
        "approving each rebuilt section, because it becomes part of the paper",
        "launching the paper, which the operator decides under ordinary repository policy",
    ],
}
