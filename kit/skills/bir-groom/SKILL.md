---
name: bir-groom
description: Use when the user says `bir-groom <story-id>` — get a backlog or triaged story ready to build: acceptance criteria, an approved prototype for a UI story, and its plan, ending in Ready. The short entry point of the `bir-story` skill's `groom` mode.
---

# Groom

A step of the workflow: `bir-prd` → `bir-slice` → **`bir-groom`** → `bir-ship`.

**Argument:** `$ARGUMENTS` is one story id (`42` or `#42`).
If it is missing, ask for it.
Never guess the story.

**A PRD or an epic id** (`PRD-001`, an epic's number) is not groomed in one go
yet.

1. List the epic's stories still in Backlog or Triaged, in the epic's order.
2. Ask the user which one to start with.

Find a PRD's epic as `~/.bir/kit/skills/bir-slice/SKILL.md`, *Re-run*, says.
If you find none, or several, ask the user.

Read `~/.bir/kit/skills/bir-story/SKILL.md`, and run its `groom <story-id>` mode
to its *Done when*.

The `bir-story` skill owns the dispatch, the gates and the report.
This skill adds only the closing line.

## Report

The story's plan, prototype and status, as the `bir-story` skill reports them.
Then the next command:

```text
Next: bir-ship <story-id>   (or groom the next story, then bir-ship sprint)
```
