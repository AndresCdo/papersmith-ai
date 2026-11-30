---
{
  "section": "problem-tree",
  "position": 4,
  "mode": {
    "value": "argument",
    "source": {
      "file": "sections/04-problem-tree.md",
      "quote": "The problem tree is the operator's approved reconstruction of the base draft's problem, its causes and their effects."
    }
  },
  "blocks": [
    {
      "id": "pt-central-problem",
      "requires_facts": [],
      "requires_declarations": [],
      "citations": "resolution",
      "produces_facts": [
        {
          "value": "problem-statement",
          "source": {
            "file": "sections/04-problem-tree.md",
            "quote": "The central problem is stated once, in the wording the operator approved."
          }
        }
      ]
    },
    {
      "id": "pt-causes-effects",
      "requires_facts": [
        {
          "value": "problem-statement",
          "source": {
            "file": "sections/04-problem-tree.md",
            "quote": "The problem tree is the operator's approved reconstruction of the base draft's problem, its causes and their effects."
          }
        }
      ],
      "requires_declarations": [],
      "citations": "resolution"
    }
  ]
}
---

# Problem tree (restructure line)

The problem tree is the operator's approved reconstruction of the base draft's problem, its causes and their effects.
Rebuild it from the draft's reconstruction (`draft-evaluation`'s `artifacts.json` under `.papersmith/revisions/draft-evaluation/`), never from memory of the draft. Every element the draft does not state stays marked `unclear` and is not invented.

**Extent** 300–600 words · one problem-tree figure · at least as many figures as tables

## Block `pt-central-problem`

State the central problem once, in the wording the operator approved. Give it a quote from the base draft that holds it. A problem the draft never states is written as `unclear`, with the missing part named.

## Block `pt-causes-effects`

The direct causes of the central problem and their effects, each with a quote from the draft or the word `unclear`. Draw them as a tree figure, not a table: the causes branch below the problem, the effects above it.

## Disqualifiers

- A cause or effect with no quote from the base draft and no `unclear` marker.
- A central problem that differs from the wording the operator approved.
- A tree drawn as a table of two columns or two rows.
