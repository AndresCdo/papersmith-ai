"""The revision cycle's objective: where a round of journal reviews has to arrive.

Held equal to the `## The objective flow` table of `SKILL.md` by `tests/test_revision_cycle_skill.py`.
The module that does the work is `skills/_core/command_center/revision_cycle.py`.
"""

OBJECTIVE_FLOW = {
    "purpose": (
        "answer every journal reviewer's observation of a round against the final judge's latest revisions, "
        "and approve an improvement plan that becomes a new iteration of the paper"),
    "stages": [
        {"stage": "ingested",
         "establishes": "each reviewer of the round has its review stored as a version, with its text extracted "
                        "or a typed status saying why it was not",
         "behindWhen": "a reviewer of the round has no stored text, or its extraction failed"},
        {"stage": "judged",
         "establishes": "every observation of the round carries a verdict from the revision-analyst, checked "
                        "against the final judge's current round, with a reason and a quote from the text",
         "behindWhen": "the verdicts do not cover every observation, or the verdict file was refused with its "
                       "problems listed"},
        {"stage": "approved",
         "establishes": "the plan answering the round is approved by the operator and archived as an iteration, "
                        "with every earlier iteration and the submission kept",
         "behindWhen": "this is the arrival; it is behind nobody"},
    ],
    "arrival": (
        "every observation of the round judged against the final judge's latest revisions, and an improvement "
        "plan the operator approved as a new iteration of the paper, the earlier iterations and the submission kept"),
    "humanStops": [
        "approving the plan, because it creates a new iteration of the paper",
        "recording the submission, which happens once and is never replaced",
    ],
}
