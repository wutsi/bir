---
name: ship
description: Use when the user says `ship <story-id>` or `ship sprint` — take groomed stories from Ready to merged, deployed and verified, and to Done when every check passed. `ship <story-id>` ships one story (the `story` skill's `ship` mode, `--to-review` stops at the approved pull request); `ship sprint` ships every story in Ready in parallel lanes (`ship-sprint`), `ship sprint <id> <id>…` only those.
---

# Ship

A step of the workflow: `prd` → `slice` → `groom` → **`ship`**.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
| --- | --- |
| `ship <story-id>` | the `story` skill's `ship <story-id>` mode (`~/.bir/kit/skills/story/SKILL.md`) |
| `ship <story-id> --to-review` | the same mode with `--to-review`: it stops at the approved pull request |
| `ship sprint` | the `ship-sprint` skill (`~/.bir/kit/skills/ship-sprint/SKILL.md`), every story in Ready |
| `ship sprint <id> <id>…` | the `ship-sprint` skill for those stories only |
| `ship sprint --resume [<sprint-id>]` | the `ship-sprint` skill's re-run of that sprint, or of the newest unfinished one |

- Several story ids without `sprint` (`ship 42 43`) mean the sprint for those
  ids.
- If nothing follows `ship`, ask whether to ship one story or the sprint. Never
  guess.

Read the skill the table names, and follow it to its *Done when*.
Pass it the arguments after `ship`, or after `ship sprint` for the sprint.

The skill you read owns the dispatch, the routing, the gates and the report.
This skill only chooses it.

## Report

1. What the skill reports.
2. For each story, its verdicts, the tester's comment and its status.
3. For each story in Testing, what is left for the user:
   - the unticked QA items left in its `## QA` checklist (the story skill's
     *Your QA*);
   - the plan's **QA:** link;
   - where the story is deployed.
4. A story still in Testing waits for the user's QA, and for the user's move to
   Done. A QA failure is a bug the user files and grooms.
