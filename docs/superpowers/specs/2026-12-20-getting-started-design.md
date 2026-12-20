# Getting started guide — design

## Intent

A first-time user cannot get from "I have a repository" to "my first story shipped" with the current docs: the
README jumps to the install line, the prerequisites sit in `kit/WORKFLOW.md`'s *Requirements*, and nothing says to
add the `project` scope to the `gh` login, to create the board with bir's statuses, or which profile values matter on
day one. One guide fixes that, for bir as it is today.

## Goals

- One page, read top to bottom, that ends with a first story shipped.
- Every command in it checked against `gh` and `tools/bir.py` as they are.

## Non-goals

- Changing `bir init`, adding a `setup` skill or new `bir doctor` checks (parked; the guide changes when they land).
- Repeating LIFECYCLE.md or WORKFLOW.md: the guide links to them.

## Approaches

- **One root `GETTING-STARTED.md`, README links it first** — chosen: read before the install, so it does not belong
  in `kit/` (what the agents read and what `~/.bir/kit` installs).
- Grow the README's *Install* section — rejected: the README is the pitch and the map, and the steps are too long.
- A section in `kit/LIFECYCLE.md` — rejected: LIFECYCLE is the feature walkthrough, it starts after setup.

## The guide

1. **Before you start** — git, python 3.10+, npm, `gh`, Claude Code or OpenCode, model keys; `gh auth login`, then
   `gh auth refresh -s project`.
2. **Install** — the install line, what it puts where, restart the agent.
3. **Prepare GitHub** — the board and its eight Status options, the labels, push access to the `bir` branch.
4. **Set up your project** — `bir init`; the profile in two groups, *needed now* (`tracker.project`, `verify`,
   `components`) and *fine at defaults*; `PRODUCT.md`, `DESIGN.md`, `GLOSSARY.md`: what each is for, a starter, a
   missing one is skipped.
5. **Check** — `bir doctor <project>`, and what clean looks like.
6. **Your first story** — open the agent in the project, file a small issue, `groom`, `ship`, QA; then `prd`.
7. **Troubleshooting** — symptom → fix: missing scope, board not found, status mismatch, unset `${VAR}`, missing skill.

The README's *Install* shrinks to the install line and a link to the guide.

## Left to the builder

The exact wording, the starter lines for the three documents, and which troubleshooting messages to quote (taken
from the real `gh` and `bir` output).
