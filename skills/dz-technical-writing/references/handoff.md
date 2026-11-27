# Create a handoff

Use the repository's established handoff location. If none exists, propose `HANDOFF.md` at the relevant project root or return the handoff in chat when no file was requested.

Capture only resume-critical facts:

- Objective and current outcome.
- Repository, working directory, branch, commit, and dirty worktree state.
- Files intentionally changed and unrelated changes that must be preserved.
- Completed work and decisions, including rejected alternatives that may otherwise be revisited.
- Checks run, exact results, and what remains unverified.
- Current blockers, risks, secrets or access needed without recording secret values.
- External or manual actions already taken.
- Exact next safe action or command.
- Relevant local artifacts and authoritative documents.

## Mark how each next step is known

End every remaining-work item with the strongest marker this session can honestly claim. The next agent checks `(path assumed)` items first.

| The item | Marker | Meaning |
|---|---|---|
| Writes state: migration, import, sync, insert, publish, setup step | `(target state checked)` | The target's current schema or state was inspected, so repeating the step is known to be safe or unsafe. |
| | `(code read)` | The writer was read; the target was not. |
| Names a command, flag, config key or path | `(path run)` | It was executed; state the observed result, for example `exit 0` or `3 failures`. |
| | `(path read)` | The code or file was read but not executed. |
| Either kind | `(path assumed)` | Inferred without reading or running it, however confident. |

Keep the markers as these exact English tokens, even in a Spanish handoff, so they stay searchable. An item with no command, path or write needs no marker. A claim about a file's contents (counts, sections, settings) in the completed-work list must come from a read or command in this session; otherwise move it to remaining work with `(path assumed)`.

When resuming from a handoff, re-check `(path assumed)` and `(code read)` items before acting on them, and re-run any `(path run)` result that the elapsed time or later commits could have changed.

Verify volatile status immediately before finalizing the handoff. Distinguish completed, partially complete, blocked, and merely proposed work. Do not claim a deployment, migration, test, or production outcome that was not observed.

Keep the handoff concise enough to scan. Do not dump raw logs, entire diffs, credentials, cookies, certificates, personal data, or background history that does not change the next decision.

