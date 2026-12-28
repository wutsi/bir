---
name: bir-ship
description: Use when the user says `bir-ship <story-id>` or `bir-ship sprint` — take groomed stories from Ready to merged, deployed and verified, and to Done when every check passed. `bir-ship <story-id>` ships one story (`--to-review` stops at the approved pull request); `bir-ship sprint` ships every story in Ready in parallel lanes (`bir-ship-sprint`), `bir-ship sprint <id> <id>…` only those.
---

# Ship

A step of the workflow: `bir-prd` → `bir-slice` → `bir-groom` → **`bir-ship`**.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
| --- | --- |
| `bir-ship <story-id>` | the steps of the `bir` agent: `~/.bir/kit/agents/bir.md` from its *Ship a story* to its end, as the `bir` agent would |
| `bir-ship <story-id> --to-review` | the same steps with `--to-review`: they stop at the approved pull request |
| `bir-ship sprint` | the `bir-ship-sprint` skill (`~/.bir/kit/skills/bir-ship-sprint/SKILL.md`), every story in Ready |
| `bir-ship sprint <id> <id>…` | the `bir-ship-sprint` skill for those stories only |
| `bir-ship sprint --resume [<sprint-id>]` | the `bir-ship-sprint` skill's re-run of that sprint, or of the newest unfinished one |

- Several story ids without `sprint` (`bir-ship 42 43`) mean the sprint for
  those ids.
- If nothing follows `bir-ship`, ask whether to ship one story or the sprint.
  Never guess.

Read the file the table names, and follow it to its end.
Pass it the arguments after `bir-ship`, or after `bir-ship sprint` for the
sprint.

The file you read owns the dispatch, the routing, the gates and the report.
This skill only chooses it.
