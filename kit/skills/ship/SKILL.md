---
name: ship
description: Use when the user says `ship <story-id>` or `ship sprint` — take groomed stories from Ready to merged, deployed and QA'd, waiting for the user's move to Done. `ship <story-id>` ships one story (the `story` skill's `ship` mode, `--to-review` stops at the approved pull request); `ship sprint` ships every story in Ready in parallel lanes (`ship-sprint`), `ship sprint <id> <id>…` only those.
---

# Ship

Step 4 of the workflow: `prd` → `slice` → `groom` → **`ship`**.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
| --- | --- |
| `ship <story-id>` | the `story` skill's `ship <story-id>` mode (`~/.bir/kit/skills/story/SKILL.md`) |
| `ship <story-id> --to-review` | the same mode with `--to-review`: it stops at the approved pull request |
| `ship sprint` | the `ship-sprint` skill (`~/.bir/kit/skills/ship-sprint/SKILL.md`), every story in Ready |
| `ship sprint <id> <id>…` | the `ship-sprint` skill for those stories only |

Several story ids without `sprint` (`ship 42 43`) mean the sprint for those ids. Nothing after `ship` means: ask
whether to ship one story or the sprint; never guess.

Read the skill the table names and follow it to its *Done when*, with the arguments after `ship` (after `ship sprint`
for the sprint). That skill owns the dispatch, the routing, the gates and the report; this one only chooses it.

## Report

What the skill reports (with the stories it dropped, skipped or only staged, each with its unblock or resume command), then what is left for the user, for each story in Testing: its QA verdict and report link, and
any QA bug to groom; or "QA manual" with the reason QA was skipped, and where the story is deployed. Then the move to
Done.
