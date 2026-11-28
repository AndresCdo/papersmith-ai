## Other engine operations

| Operation | Use it for |
| --- | --- |
| `STATUS` | Read-only, keyless inventory of `experiments/`. Never mutates. Run it at the start of every deliberation. |
| `RESOLVE_TARGET` | Read-only locus resolution, using the exact resolver `CREATE_SUCCESSOR` uses internally. |
| `ADOPT_INITIAL_REVISION` | Makes an existing document in `experiments/` v1, or records the missing state and receipt of an old hand-adopted v1. Same gate, state and receipt as `CREATE_INITIAL_REVISION`; accepts `--dry-run`. See [usage](usage.md#adopting-an-existing-document-as-v1). |
| `CREATE_INITIAL_REVISION` | Creates v1 from your idea plus the declared sources. Only when no managed revision exists; never overwrites or duplicates one. A success leaves a permanent creation lock (`.experimental-deliberation/locks/initial-revision.lock`), so preview it first with `--dry-run` (or `"dryRun": true`): every check and the composed `markdown`, no lock, no write. See [usage](usage.md#dry-run-first-see-v1-before-it-exists). |
| `WITHDRAW_REVISION` | Withdraws one eligible managed revision, preserving an audited recovery copy. Not content deletion. |
| `RESTORE_WITHDRAWN_REVISION` | Restores a previously withdrawn revision from its audited copy. |

`CHAT_DELIBERATION`, `CLOSE_DELIBERATION` and `MAINTENANCE` are accepted by the host but outside this skill's flow. Anything else is refused by name with `UNKNOWN_OPERATION`.
