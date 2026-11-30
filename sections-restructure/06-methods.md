---
{
  "section": "methods",
  "position": 6,
  "mode": {
    "value": "transposition",
    "source": {
      "file": "sections/06-methods.md",
      "quote": "The experiments are the ones the operator approved; each one tests the hypothesis it names and no other."
    }
  },
  "blocks": [
    {
      "id": "m-experiments",
      "requires_facts": [
        {
          "value": "problem-statement",
          "source": {
            "file": "sections/06-methods.md",
            "quote": "The experiments are the ones the operator approved; each one tests the hypothesis it names and no other."
          }
        }
      ],
      "requires_declarations": [],
      "citations": "resolution",
      "figure": {
        "ordered": true,
        "excludes": [
          "measured result"
        ],
        "caption_enumerates": true,
        "caption_decodes": true,
        "mandatory": false
      }
    },
    {
      "id": "m-approval-record",
      "requires_facts": [],
      "requires_declarations": [],
      "citations": "none"
    }
  ]
}
---

# Methods (restructure line)

The experiments are the ones the operator approved; each one tests the hypothesis it names and no other.
Open with one sentence saying which approved hypotheses the experiments test.

**Extent** 500–1000 words · one experiment-design diagram · at least as many figures as tables

Figures over tables. In Methods and Results, present comparisons, distributions, trends, effects with their intervals and time series as data figures (line, bar, dot-and-whisker or forest, violin or box plots, heat maps) or diagrams. Keep a table only for values a reader must look up exactly (settings, hyperparameters, dataset, participant or hardware characteristics, metadata) or when the venue requires one. Among the floats of Methods and Results, aim at about 60 % figures and 40 % tables.

A figure or table caption is at most four lines: a title that says what the float shows, plus the one definition a reader needs to read it. Notation and further definitions go in a table note below the table or in the text.

## Block `m-experiments`

Each experiment in the order of its hypothesis: what it manipulates or measures, the data it uses, the comparison it makes, and the observable that refutes its hypothesis. Describe only the experiments the operator approved in the section approval; a proposed experiment that was not approved is not described.

The design is drawn as a diagram: experiments as ordered nodes, each linked to its hypothesis. The caption enumerates the experiments in order and decodes each shape in two to four words, within four lines.

## Block `m-approval-record`

Record, from the section-approval step, which experiments and which hypotheses the operator approved and when. The record is the source for the approval the other blocks depend on.

## Disqualifiers

- An experiment with no hypothesis it tests.
- An experiment the operator did not approve.
- A design described as a table where the order of the steps matters.
