# Ship sprint: the events log

Every event of a run, written with `sprint-log.sh`, for the sprint's retro.
Read at the start of a run: you log as you go.
Section names are `SKILL.md`'s.

In the sprint folder, beside the run file, keep the events log,
`.bir/sprints/<id>/events.log`.
It has one line per event.
A retro reads from it how long each story took, and where the time went.
The time goes to the agents' work, your gates, a held lock or the merge queue.

Write every line with the script, never by hand or with an editor:

```bash
bash ~/.bir/kit/scripts/sprint-log.sh .bir/sprints/<id> <event> <#id|-> [key=value ...]
```

It appends one line per event.
The line starts with the UTC time, which the script stamps itself.
Then comes every field as `key="value"`:

- the event;
- the story (absent for a run-level event);
- the keys you pass.

```
2026-12-19T10:58:21Z event="phase.start" story="42" lane="A" agent="reviewer" session="s-3c4d" phase="review" round="1"
```

Every value is quoted. The script escapes what would break it:

| Character | Written as |
|---|---|
| `"` | `\"` |
| `\` | `\\` |
| a line break | `\n` |
| a carriage return | `\r` |
| a tab | `\t` |

Pass the raw value. Never escape or quote it yourself.

## The rules

- **Only append.** Never edit, reorder or delete a line. Never rewrite the file
  on a re-run: a re-run appends to it.
  The run file holds the current state. The log holds the history.
- **Log before you act.** Write the line, then dispatch, ask or stop. Why: a run
  that stops right after leaves the line behind. Log a report the moment you
  read it, before you route it.
- **Only the events below, and only their keys** (and `resume=yes`, below).
  - Keep a value to one short clause. The full text stays in the report and the
    run file.
  - `session` is the session id you keep for the phase.
  - `-` stands for no story.

## The events

| Event | Story | When | Keys |
|---|---|---|---|
| `run.start` | `-` | the run file is written, before the first dispatch | `lanes`, `cap`, `queued` |
| `run.resume` | `-` | a re-run has read the run file | `running`, `gated`, `merges` (counts) |
| `run.wakeup` | `-` | a wake-up found a phase past its deadline that finished without a report, or is stuck (not on a quiet sweep) | `recovered`, `stuck` (the story ids) |
| `run.stop` | `-` | before stopping on a block every lane shares, a disagreement or a stop and ask | `reason` |
| `run.end` | `-` | *Done when* is met | `shipped`, `dropped`, `skipped`, `left` (counts) |
| `story.queued` | `#id` | the queue is built, one per queued story, in queue order; or the user adds a story to the running sprint (`reason=added`) | `position`, `reason`, `components` |
| `story.skipped` | `#id` | an epic, a story already shipped, or a start point that stops; a story the user adds that is not in Ready or is behind a blocker | `reason` |
| `story.wait` | `#id` | the first time a free lane passes the story over, per cause | `on` (`lock:<name>` or `#<blocker>`) |
| `lane.assign` | `#id` | the story takes a lane — first, or again after a gate — and its locks | `lane`, `locks` |
| `lane.free` | `#id` | the story gives its lane back, and its locks: staged, dropped, gated, or sent back to the queue for a lock | `lane`, `reason` (`staged`, `dropped`, `gated`, `requeued`) |
| `phase.start` | `#id` | before each dispatch or resume of a phase agent | `agent`, `session`, `phase`, `lane` (`-` for a gated phase resumed with every lane full), `round` (a review), `pr` |
| `phase.end` | `#id` | its report is read | `agent`, `session`, `outcome`, `gate`, `approval`, `next`, `pr`, `findings` (the report's `FINDINGS`) |
| `phase.note` | `#id` | right after its `phase.end`, one per `FRICTION` or `OFF_PLAN` entry of the report (none when it is `-`) | `agent`, `session`, `kind` (a `FRICTION` entry's kind, `off-plan` for an `OFF_PLAN` one), `text` (a `FRICTION` entry after its kind, an `OFF_PLAN` entry whole) |
| `plan.drift` | `#id` | *Plan drift* found commits on the plan's paths since its base, before the revise or, when every commit was expected, the developer | `base`, `commits` (count), `expected` (the count from a `**Builds on:**` blocker merged on its plan), `revise` (`yes`, or `no` when every commit was expected), `paths` (the paths they touched) |
| `gate.open` | `#id` | before you show a gate's `NOTES` | `agent`, `session`, `type` (the report's `GATE`) |
| `gate.answer` | `#id` | the answer goes back to the session, or the plan defect to the analyst | `decision` (`answered`, `revise`, `approved`, `drop`, or `assumed`: the timer took the recommendations) |
| `merge.staged` | `#id` | the pull request joins the merge queue | `pr`, `position` |
| `merge.handoff` | `#id` | a deployer hands the pull request back: a conflict, or a head no review approved | `pr`, `kind` (`mechanical`, `semantic` for a conflict or a version collision, or `unapproved`), `next` |
| `story.shipped` | `#id` | the deployer's `done` with the story in `tracker.statuses.in_testing` | `pr`, `qa_left` (the unticked QA items) |
| `story.verified` | `#id` | the tester's `done` | `env` (`test`, `sandbox`, or `none` when every criterion is covered by tests), `pass`, `fail`, `not_verified` (counts), `qa_left` (the unticked QA items) |
| `story.dropped` | `#id` | the story is dropped: blocked itself, waiting on a dropped story, or a stuck phase the user dropped (`reason=stuck`) | `reason`, `blocked_by`, `unblock` (the command) |

A `phase.start` that resumes a session carries `resume=yes`.
That is after a gate's answer, a plan revision, a prototype or a wake-up.

After a wake-up there is no `phase.end` before it, because the report was lost.
The retro counts it as the same phase.

| Agent | Phase |
|---|---|
| developer | `implement` |
| reviewer | `review` |
| deployer | `merge` |
| tester | `verify` |
| analyst | `revise` |
| designer | `prototype` |
