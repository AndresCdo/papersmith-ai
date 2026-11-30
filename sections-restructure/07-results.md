---
{
  "section": "results",
  "position": 7,
  "mode": {
    "value": "argument",
    "source": {
      "file": "sections/07-results.md",
      "quote": "Every number comes from the experiment records; a result the records do not hold is not reported."
    }
  },
  "blocks": [
    {
      "id": "r-findings-per-hypothesis",
      "requires_facts": [
        {
          "value": "problem-statement",
          "source": {
            "file": "sections/07-results.md",
            "quote": "Every number comes from the experiment records; a result the records do not hold is not reported."
          }
        }
      ],
      "requires_declarations": [],
      "citations": "none",
      "figure": {
        "ordered": true,
        "excludes": [
          "hypothesis wording"
        ],
        "caption_enumerates": false,
        "caption_decodes": true,
        "mandatory": false
      }
    },
    {
      "id": "r-verdicts",
      "requires_facts": [],
      "requires_declarations": [],
      "citations": "none"
    }
  ]
}
---

# Results (restructure line)

Every number comes from the experiment records; a result the records do not hold is not reported.

**Extent** 500–1000 words · one figure per hypothesis · at least as many figures as tables

Figures over tables. In Methods and Results, present comparisons, distributions, trends, effects with their intervals and time series as data figures (line, bar, dot-and-whisker or forest, violin or box plots, heat maps) or diagrams. Keep a table only for values a reader must look up exactly (settings, hyperparameters, dataset, participant or hardware characteristics, metadata) or when the venue requires one. Among the floats of Methods and Results, aim at about 60 % figures and 40 % tables.

A figure or table caption is at most four lines: a title that says what the float shows, plus the one definition a reader needs to read it. Notation and further definitions go in a table note below the table or in the text.

## Block `r-findings-per-hypothesis`

For each hypothesis, in the order of the methods, the measured result of its experiment, with its interval where one exists. Results are shown as data figures (dot-and-whisker, bar or line), not as tables, except for values a reader must look up exactly.

## Block `r-verdicts`

One verdict per hypothesis: confirmed, refuted or inconclusive, each with the observable that decided it.

## Disqualifiers

- A number that does not come from the experiment records.
- A verdict with no observable behind it.
- A hypothesis left without a verdict.
