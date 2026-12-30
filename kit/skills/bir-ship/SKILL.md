---
name: bir-ship
description: Use when the user says `bir-ship <story-id>` — take one groomed story from Ready to merged, deployed and verified, and to Done when every check passed. `--to-review` stops at the approved pull request. Ships one story only: for a sprint, or several story ids, the user asks the `bir` agent.
---

# Ship

A step of the workflow: `bir-prd` → `bir-slice` → `bir-groom` → **`bir-ship`**.

**Before a ship**, the *Ship a story* steps run the environment preflight:
`python3 ~/.bir/kit/scripts/preflight.py <story-id>`.
It reads the readiness `bir doctor <project>` reports.
When the environment is not ready, they name the missing variables and ask the
user whether to stop or continue.
A story whose every criterion is covered by tests, and that is not a bug,
needs no environment and skips the check.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
| --- | --- |
| `bir-ship <story-id>` | the steps of the `bir` agent: `~/.bir/kit/agents/bir.md` from its *Ship a story* to its end, as the `bir` agent would |
| `bir-ship <story-id> --to-review` | the same steps with `--to-review`: they stop at the approved pull request |
| `bir-ship sprint`, or several story ids | nothing. Answer that this skill ships one story, and that a sprint is shipped from OpenCode: ask the `bir` agent there to ship the sprint, or those stories |

If nothing follows `bir-ship`, ask which story to ship.
Never guess.

For one story, read the file the table names, and follow it to its end.
Pass it the arguments after `bir-ship`.

The file you read owns the dispatch, the routing, the gates and the report.
This skill only chooses it.
