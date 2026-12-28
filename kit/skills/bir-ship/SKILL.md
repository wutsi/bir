---
name: bir-ship
description: Use when the user says `bir-ship <story-id>` or `bir-ship sprint` — take groomed stories from Ready to merged, deployed and verified, and to Done when every check passed. `bir-ship <story-id>` ships one story (the `bir-story` skill's `ship` mode, `--to-review` stops at the approved pull request); `bir-ship sprint` ships every story in Ready in parallel lanes (`bir-ship-sprint`), `bir-ship sprint <id> <id>…` only those.
---

# Ship

A step of the workflow: `bir-prd` → `bir-slice` → `bir-groom` → **`bir-ship`**.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
| --- | --- |
| `bir-ship <story-id>` | the `bir-story` skill's `ship <story-id>` mode (`~/.bir/kit/skills/bir-story/SKILL.md`) |
| `bir-ship <story-id> --to-review` | the same mode with `--to-review`: it stops at the approved pull request |
| `bir-ship sprint` | the `bir-ship-sprint` skill (`~/.bir/kit/skills/bir-ship-sprint/SKILL.md`), every story in Ready |
| `bir-ship sprint <id> <id>…` | the `bir-ship-sprint` skill for those stories only |
| `bir-ship sprint --resume [<sprint-id>]` | the `bir-ship-sprint` skill's re-run of that sprint, or of the newest unfinished one |

- Several story ids without `sprint` (`bir-ship 42 43`) mean the sprint for
  those ids.
- If nothing follows `bir-ship`, ask whether to ship one story or the sprint.
  Never guess.

Read the skill the table names, and follow it to its *Done when*.
Pass it the arguments after `bir-ship`, or after `bir-ship sprint` for the
sprint.

The skill you read owns the dispatch, the routing, the gates and the report.
This skill only chooses it.

## Report

1. What the skill reports.
2. For each story, its verdicts, the tester's comment and its status.
3. For each story in Testing, what is left for the user:
   - the unticked QA items left in its `## QA` checklist (the bir-story skill's
     *Your QA*);
   - the plan's **QA:** link;
   - where the story is deployed.
4. A story still in Testing waits for the user's QA, and for the user's move to
   Done. A QA failure is a bug the user files and grooms.
