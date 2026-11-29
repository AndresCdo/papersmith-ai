"""The draft-evaluation objective: where a base draft's judgement has to arrive.

Held equal to the `## The objective flow` table of `SKILL.md` by `tests/test_draft_evaluation_skill.py`.
The module that does the work is `skills/_core/command_center/draft_judgment.py`.
"""

OBJECTIVE_FLOW = {
    "purpose": (
        "judge an uploaded base draft on its style, its AI use and its approval chances, with a final verdict "
        "and the improvements the operator approves"),
    "stages": [
        {"stage": "read",
         "establishes": "the draft's text is extracted and its structure recorded, so every judgement has the "
                        "text in front of it",
         "behindWhen": "the draft has no extracted text, or its extraction failed"},
        {"stage": "judged",
         "establishes": "style, AI use and approval are each judged with a score, a reason and a quote the draft "
                        "contains, and a final verdict is recorded",
         "behindWhen": "a judgement is missing, or the scores were refused with their problems listed"},
        {"stage": "reconstructed",
         "establishes": "the problem tree and the hypotheses the draft states are recovered, each with a quote, and "
                        "every part it leaves out is named as unclear with a reason",
         "behindWhen": "a recovered element has no quote from the draft, or a part the draft lacks is not named as unclear"},
        {"stage": "planned",
         "establishes": "the improvements the judges name are in the revision plan, where the operator approves "
                        "them with the rest",
         "behindWhen": "this is the arrival; it is behind nobody"},
    ],
    "arrival": (
        "the base draft judged on style, AI use and approval with a final verdict, and its improvements in the "
        "plan the operator approves"),
    "humanStops": [
        "approving the plan, which decides what changes in the paper",
        "acting on the final verdict, which is the operator's call",
    ],
}
