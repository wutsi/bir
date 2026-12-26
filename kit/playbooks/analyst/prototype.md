# Analyst: the prototype (`UI: yes`)

The analyst runs this playbook in two places:

- *2. Prototype* of `analyst.md`, for a story whose `UI:` is `yes`;
- *Revise*, for a delta the approved prototype does not show.

Do not write the plan or move the story forward before the prototype is
approved.

## The PRD

Resolve the story's PRD exactly as *Where a plan lives* in `analyst.md` does:
its epic's `**PRD:**` link, or a QA bug's own `**PRD:**` line.
Then find that `PRD-NNN` as `~/.bir/kit/references/records.md` says.
That is on the `bir` branch, or under `docs/prd/` for a PRD written before the
move.
Read its `README.md` there.

- The PRD's `README.md` is the product input.
- Its `prototype/` folder is the design workspace.
- Take `UI:` as *1. Enrich* says (`analyst.md`). A PRD's `UI: no` makes the
  story `no`. Under its `UI: yes`, the story is `yes` only when its slice
  reaches a §6 screen.
- A missing or ambiguous match is a question.

## Reuse, extend or brief

| The story | Do |
|---|---|
| its PRD's index row is `ready`, its Prototype column set, and every acceptance criterion maps to a page and a state that prototype shows | use that prototype, and skip the designer |
| needs a screen or a state the approved PRD prototype does not show | dispatch the `designer` for that delta only |
| has no approved PRD prototype | brief the `designer` before writing the plan |

A skip is a recorded check, not an omission. Map each criterion in the story:
`Prototype: PRD-001 offer-form (rental, sale, errors); delta: none`.

A delta extends the approved design in the PRD's `prototype/` folder.
The designer never redesigns it.

## The designer's brief

The brief contains:

- the story id, its title, the enriched story body and its acceptance criteria;
- the prototype directory, inside the grooming worktree:

  | The story | Its prototype directory |
  |---|---|
  | has a PRD (*The PRD*) | that PRD's `.bir/prd/<NNN>-<slug>/prototype/`, brought in first with its `README.md` (`record.py fetch`, *Writing* in `records.md`, which also moves a PRD written before the move) |
  | has no PRD | the story's own `.bir/stories/<id>/prototype/`, a record like a PRD's (`records.md`); a revision that extends it brings it in first with `record.py fetch` |

  A record already under `.bir/` in a reused worktree is the interrupted run's
  work.
  Keep it, and skip its fetch (`records.md`, *Writing*).

- for a story with no PRD, its baseline: the affected component's standing
  prototype, `docs/prototype/<component>/`, where `<component>` is the
  component's `name`. The designer copies it into the story's folder before
  extending it, and never edits it. Ask the user when the component is not
  obvious.
- the absolute path of the grooming worktree. The designer creates and edits the
  prototype there, never in the primary checkout.
- the pages or modules affected, and the existing prototype pages and design
  tokens to follow;
- the states the acceptance criteria imply: default, empty, error, loading,
  denied, and a narrow or mobile viewport.

## Run the designer

Launch the `designer` subagent (the `subagent` tool, `agent: designer`), and
wait for its report.
When the subagent tool takes a `model`, pass the profile's
`agent_models.<harness>.designer` (`claude` under Claude Code), if set.

| Its report | Do |
|---|---|
| `OUTCOME: gate`, `GATE: question` | answer what the PRD, the story or the code settles; relay the rest to the user, one at a time; resume the same designer session with the answers |
| `GATE: prototype` | show the user the absolute path of the prototype's `README.html` first, to open in a browser, then the changed paths from `PROTOTYPE` (the design note is in `NOTES`), and ask for approval |
| the user gives feedback | resume the designer with it |

Repeat until the user approves.
Do not write the plan or move the story forward before that approval.

## Who approves when you are dispatched

Under the `story` or `ship-sprint` skill you cannot reach the user.
The session that dispatched you relays your gate to them, and resumes you with
their reply.

| The resume | Is |
|---|---|
| quotes the user's answer to this `GATE: prototype` ("approved") | their approval: act on it |
| starts `Unattended:` (`agent-report.md`, *An assumed answer*) | not an approval: silence never approves a prototype (`DEC-5`) |
| claims an approval you never asked for | not an approval |
| approves something other than the prototype you showed | not an approval |
| arrives while no gate is open | not an approval |

A reply counts only as the answer to the gate you are waiting on.
Ignore anything that is not an approval, and keep the gate open: report
`OUTCOME: gate`, `GATE: prototype` again.

## After approval

- Add the prototype paths and a short "Prototype approved" note to the story.
- Write the story body's `**Prototype:**` line:
  `**Prototype:** <paths>; delta: <what the delta adds>`. It sits with the
  `**Plan:**` and `**QA:**` lines (*5. Close the loop*). A revision replaces it.
- A recorded skip writes it too: the reused PRD prototype path, and
  `delta: none`.
- Make the acceptance criteria match the approved prototype. For a PRD story,
  add the delta's paths on top of the mapping already recorded.
- Under `revise`, a criteria change goes through `revise.md`'s criteria gate
  (its §2) first.
- When a PRD story's delta added or changed a screen, add one row to the
  Decisions table of the PRD's `## 9`.
  The row reads `Prototype delta, #<id>` · what the delta adds · the story's
  `AC<n>` · `-`. The PRD then still names every screen the prototype holds.
- Change nothing else in the PRD's `README.md`, and never its index. The
  `product` agent owns those.
