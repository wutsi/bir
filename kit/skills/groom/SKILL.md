---
name: groom
description: Use when the user says `groom <story-id>` — get a backlog or triaged story ready to build: acceptance criteria, an approved prototype for a UI story, and its plan, ending in Ready. The short entry point of the `story` skill's `groom` mode.
---

# Groom

A step of the workflow: `prd` → `slice` → **`groom`** → `ship`.

**Argument:** `$ARGUMENTS` is one story id (`42` or `#42`). If it is missing, ask for it; never guess the story.

A PRD or an epic id (`PRD-001`, an epic's number) is not groomed in one go yet: list the epic's stories still in
Backlog or Triaged, in the epic's order, and ask the user which one to start with. A PRD's epic is the open issue with no
parent whose body starts with a `**PRD:**` line citing `PRD-NNN`, as `slice` finds it (`~/.bir/kit/skills/slice/SKILL.md`,
*Re-run*); none, or several, is a question.

Read `~/.bir/kit/skills/story/SKILL.md` and run its `groom <story-id>` mode, to its *Done when*. That skill owns the
dispatch, the gates and the report; this one adds nothing to it but the closing line.

## Report

The story's plan, prototype and status, as the `story` skill reports them, then the next command:

```text
Next: ship <story-id>   (or groom the next story, then ship sprint)
```
