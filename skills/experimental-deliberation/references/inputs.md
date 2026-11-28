## Inputs, and what bounds what

The profile declares three sources (`profile.ts`, `sources`). Two are required; a required source whose directory is absent blocks `CREATE_INITIAL_REVISION` with `REQUIRED_SOURCE_MISSING` rather than rendering v1 silently.

| Source | Path | Required | What it is |
| --- | --- | --- | --- |
| Data paper / dataset guidance | `guidance/data-paper` | yes | The **upper limit** on what may be claimed. A claim the data cannot support is not an experiment. |
| The managed proposal | `proposals` | yes | Where the claims come from. `proposal-deliberation`'s own managed directory, read here and never written. |
| The paper guide | `guidance/paper-guide` | no | The methodological / style references, shared with `proposal-deliberation`. When absent or empty the document states its own shape, which is weaker but legal. |

**A required source is required for its CONTENT, not for its name.** A declared
`required: true` directory that is absent refuses `REQUIRED_SOURCE_MISSING`; one
that exists and holds no Markdown document at all refuses `REQUIRED_SOURCE_EMPTY`
and names both shapes that would answer it. Creating the empty directory does not
satisfy the declaration — that was the older behaviour, and it let `v1` render
against nothing.

How the engine actually reads these, worth knowing before you rely on it (`proposal-workspace.ts`, `loadSourceWindow`):

- **Two shapes per source, nested first.** In each source directory the loader reads every `<folder>/<folder>.md` (one level down, the file named after its folder), then every `*.md` sitting directly in the directory, each group in name order. A data paper ingested as `guidance/data-paper/<name>/<name>.md` is picked up, and so is a managed revision, which is a flat file in `proposals/`. Any other layout (a file two levels down, a Markdown file not named after its folder) is not read.
- **Sources are read in declaration order: the data paper first, then `proposals/`, then the paper guide.** That order decides what survives the window below.
- **The source window: 4000 bytes in total, by default.** The loader stops once 4000 bytes have been read across all sources together. The document that crosses the limit is cut at it (truncated, not summarized) and every document after it is not read at all — so a data paper over 4000 bytes leaves the proposal out of v1 entirely. `CREATE_INITIAL_REVISION` reports what happened in `sourceWindow` (`limitBytes`, `loadedBytes`, and one `{path, bytes, loadedBytes, status}` per document, `status` being `loaded`, `truncated` or `not-loaded`) and adds a `SOURCE_WINDOW_TRUNCATED` warning naming every document it cut or left out. Pass `sourceWindowBytes` (an integer from 1 to 262144) to widen the window for that one creation; anything else is refused `SOURCE_WINDOW_INVALID`, and the field on any other operation is refused `SOURCE_WINDOW_UNSUPPORTED`. Run it with `--dry-run` first to read the report before anything is written. A deliberation chat's first turn reads the same sources through a fixed 4000-byte window.
- **Reserved markers are neutralised on the way in.** Every published proposal revision opens with the engine's reserved artifact marker line, and it belongs to that document, not to v1. The loader removes each reserved marker comment line from what it reads, turns any other occurrence of a reserved marker name into plain text, and drops NUL bytes; the document entry in `sourceWindow` then carries `reservedMarkersRemoved: <count>`. Before 0.14.0 the markers were pasted verbatim, so v1 was refused `INITIAL_REVISION_CANDIDATE_VALIDATION_FAILED` (`initial-candidate-limit`) whenever a proposal fitted in the window, and earlier still the v1 was written but could never take a successor. For such a v1 see [usage](usage.md#a-v1-created-before-0140-that-carries-copied-markers).
- **A source's own headings are pasted as text, never as headings.** Every line of a fragment that opens with `#` to `######` (inside a code fence too, since the structural index reads those as headings) gets a backslash before the marker, `\# Title`, and a setext underline under a paragraph line gets one too; a Markdown reader prints both as the literal text, and `atx-heading-standalone` reads an escaped marker as text. So v1 has exactly one level-1 heading, every heading in it is one the engine wrote, and `## Reference Sources` ends where `## Changes` begins. The document entry in `sourceWindow` carries `headingsNeutralized: <count>`. A v1 rendered before this rule may carry a source's `#` title more than once; for repairing it see [usage](usage.md#a-v1-that-pasted-its-sources-own-headings).
- Whatever the window leaves out still reaches the document only because *you* carry it there, in the idea text you send and in the deliberation that follows.
