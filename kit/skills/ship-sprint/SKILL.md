---
name: ship-sprint
description: Use when asked to ship a whole sprint — every story in Ready, several lanes in parallel with merges serialized — e.g. "ship the sprint", "ship all ready stories", "run the sprint", "ship-sprint". Not for one story (use `story`'s `ship`).
---

# Ship sprint

You ship the stories in `tracker.statuses.ready`, in up to `sprint.lanes` parallel lanes (four when the profile has
no such value).

A lane is one story going from `ready` to an approved pull request. You run the `story` skill's
`ship <id> --to-review` chain for it yourself. You dispatch its developer and reviewer one phase at a time, and the
analyst's `revise` on a plan gate.

You merge the approved pull requests one at a time, each through a deployer.

Your work:

- compute the queue;
- fill the lanes under the resource locks;
- dispatch the phase agents;
- route their reports;
- relay gates;
- record progress.

You never code, review, merge, push or edit the board yourself. The one push that is yours is the sprint record, and
only through `record.py` (*Run file*).

There is one level of orchestration. You dispatch every phase agent directly. Each may dispatch its own helpers: the
developer's implementation agents, the analyst's designer. The nesting is the same as the `story` skill's.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
|---|---|
| `ship-sprint` | a new run on every story in Ready |
| `ship-sprint 360 375` | a new run on those story ids |
| `ship-sprint --resume <sprint-id>` | a re-run of that sprint |
| `ship-sprint --resume` | a re-run of the newest unfinished sprint |

- Without ids, the queue takes every story in Ready.
- An id that is not in Ready is not added.
- The exception is a re-run. It queues again the stories its run file names as waiting, running, gated, staged or
  dropped, whatever their status. Each resumes from the start-point table (*Run file*).
- A re-run keeps the explicit ids its run file records.

**An unfinished sprint** is a sprint folder whose `events.log` has no `run.end`. Look for one locally and on the `bir`
branch (`record.py list`, *Run file*).

- `--resume` without an id takes the newest unfinished sprint. If there is none, stop and ask.
- On a plain `ship-sprint` while an unfinished sprint exists, ask the user whether to resume it. Never guess.

**Read first:**

- the repository's agent instructions (`AGENTS.md`);
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it read from the environment;
- the reference documents the profile lists under `references`, resolved as `~/.bir/kit/references/README.md` says,
  notably the GitHub API budget (`GHB-*`) and the harnesses;
- the `story` skill (`~/.bir/kit/skills/story/SKILL.md`).

The `story` skill's *Dispatch*, and its *Ship* start-point table and routing (`~/.bir/kit/skills/story/ship.md`),
apply here too. When *Dispatch*, *Before each dispatch* or *Reports* in this file says otherwise, follow this file.

The profile supplies `tracker.project`, `tracker.statuses.*`, `repository.story_ref`,
`repository.default_branch` and `components`. It also supplies, optionally:

| Value | When absent |
|---|---|
| `locks` | none |
| `agent_models` | no model passed |
| `sprint.lanes` | 4 |
| `sprint.watchdog` | 15 |
| `sprint.gate_timeout` | 30 |

If the profile is missing, or its `platform` is not `github`, stop and ask.

## Preconditions

- **Nesting.** The harness must allow a subagent to dispatch its own. The phase agents' helpers are one level below
  them, as under the `story` skill (`~/.bir/kit/references/harnesses.md`, *Nesting*). When a phase
  agent reports the nesting limit, the run is blocked. Report the harness setting it names, and stop.
- **Background.** The harness must run subagents in the background. These are the run's only background dispatches,
  besides the wake-up alarm and the gates' timers:
  - up to `sprint.lanes` phase agents;
  - one agent in the merge slot (the deployer, or with `demo.auto` the presenter before it);
  - an `analyst revise` per plan-gated story;
  - the gated phases resumed while every lane is full.

  Each phase agent dispatches its own helpers in the foreground, so it cannot end its turn with a helper still
  running.
  - When the harness cannot run them in the background, run one lane, and say so in the report.
  - When it can run fewer at once, run as many as it can, and say so.
- **No guess.** Never guess a story, a blocker or a pull request. When a value is ambiguous, stop and ask.

## Snapshot

Take the board snapshot, and enrich the Ready items, as `~/.bir/kit/skills/ship-sprint/snapshot.md` says:

- one board snapshot, reused while it holds (GHB-1);
- one GraphQL call per story, for its blockers, sub-issues and Priority;
- never a truncated page.

An agent's board write clears the snapshot (GHB-5). Then `gh-board.sh status` fails with `no board snapshot`.

- Take one `snapshot <tracker.project> --refresh` before the next `status`.
- Never take more than one per cleared snapshot.

## Queue

Build the queue once, at the start. A story joins it later only when the user adds it (*Adding a story to a running
sprint*). Build it in this order:

1. **Keep the explicit ids**, when given: intersect them with the Ready items. A story that is not Ready is not added,
   except on a re-run (*Arguments*).
2. **Drop a story already shipped**: `tracker.statuses.in_testing` or `tracker.statuses.done`. This comes before the
   epic check, because a shipped story's open sub-issue is a QA bug filed under it, not a child story.
3. **Drop an epic.** An item with at least one open sub-issue is a parent, never queued.
   - Report it as `#<id> — <closed>/<total> children closed`.
   - Its own status is irrelevant: a child ships while its parent is in `tracker.statuses.backlog`.
4. **Check the blockers.** Every `blockedBy` node must be closed.
   - The deployer closes a story when it ships, at `tracker.statuses.in_testing`. Its pending manual QA does not gate
     a dependent.
   - A blocker in the queue is ordered before its dependent.
   - When a blocker is neither closed nor in the queue, drop the story before the first dispatch. Drop its waiting
     dependents too (*A blocked story is dropped*, below). Record in the run file `blocked by #<blocker>`, and the
     `ship <blocker>` command to run first.
5. **Sort** topologically on `blockedBy`. If there is a cycle, stop the run.
6. **Break ties** by Priority (`P0`, `P1`, `P2`, unset), then by issue number ascending.
7. **Explicit ids order the result**, when given. The order you were given wins among the selected stories, except
   where `blockedBy` constrains them. It never bypasses a blocker, and never adds a story that is not Ready.

Hierarchy says "child before parent", never "sibling 1 before sibling 2". Dependencies come only from `blockedBy`.
Ignore prose such as "Part of #294" or "after #297".

### Adding a story to a running sprint

Follow `~/.bir/kit/skills/ship-sprint/adding-a-story.md` only when the user tells this session to add a story
(`add #793`). A story reaching Ready on the board while the run goes on is not picked up.

### Plan components

Read each queued story's **touched components** from its plan (`~/.bir/kit/skills/ship-sprint/snapshot.md`,
*Plan components*). They are the *Components* column of the run file, and the input of the resource locks.

If a plan is missing, or you cannot read its paths, stop and ask.

## Lanes and resource locks

**Up to `sprint.lanes` lanes at once** (four when the profile has no value). A lane holds one story, and runs one
phase agent at a time.

Fill them from the queue. For each free lane:

1. Take the earliest story still waiting whose blockers are closed and whose locks are all free.
2. Count its locks as held.

When a story's lock is held, leave it waiting, and try the next one.

- A held lock never idles a lane.
- A story never starts ahead of an earlier one that could have started.

An open blocker:

| The blocker | The story |
|---|---|
| still in the queue | waits |
| dropped in this run | is dropped too (*A blocked story is dropped*, below) |
| any other open blocker | is dropped the same way |

**The story locks.** A story takes the `components[].locks` of every touched component.

- Each lock is named in the profile's `locks`, with the reason two stories cannot share it.
- Each lock admits one story at a time.
- Two stories run together only when they share no lock.
- A story that takes no lock runs beside anything.
- A library change takes the locks of every component that depends on it, since their suites run.

Two stories may share any other component. Their merges are serial, so an overlap surfaces as a merge conflict in the
second one. The deployer then does one of these:

- When every conflicted file is mechanical, it resolves the conflict and sends the pull request back to review. It
  does so at most `deployment.conflict_passes` times (2 by default).
- Otherwise, or once that cap is spent, it hands the pull request to that story's author.
- When both stories added a file with the same version (`conflicts.ordered`), it hands the pull request to the second
  story's author. Git sees no conflict there.

**One merge at a time.** A deployer merges a staged pull request. It is dispatched only when no other deployer is
running.

- The merge is not a lane, and does not count against the lane cap.
- It builds nothing locally. The deployer only merges, watches CI and restarts a failed run (up to
  `deployment.restarts` times).
- The lanes keep running while a merge does.
- Merge in approval order. Why: a story starts only once its blockers are closed, so its branch already carries
  them. Approval order cannot put a story ahead of its blocker.

**A lane stays busy from its first phase to its last.** Dispatch the next phase at once, in the same lane and under the
locks it already holds, after:

- a developer report routed to the reviewer;
- a reviewer handoff routed to the developer.

**A lane is free again when its story is staged or dropped.** Both release its locks.

**A gated phase is paused.** It occupies no lane, and **gives back its story's locks** while it waits.

- Why: it runs nothing, and a lock it held would idle every story that needs it.
- When its answer comes back, it takes its locks again. Like a first phase, it waits while another story holds one.
- It then resumes, even when every lane is full. Why: it is short, and its questions live only in its session.
- That resumed phase logs `lane=-`, and no `lane.assign`.
- Its story takes the next free lane for the phases after it, and logs `lane.assign` then.

**A story that needs a lane again** after leaving one goes ahead of every waiting story. These are:

- a deployer handoff routed to the reviewer or the developer;
- the next phase after a resumed gated phase;
- a drift revise's developer after its gate.

It takes the next free lane under its locks.

- Log `story.wait` when it waits, as for any story.
- Log `lane.assign` when it takes the lane.

**The demo before the merge**, with `demo.auto` in the profile.

1. The merge slot first dispatches `presenter demo <id>` on the queue head's pull request. Skip it when the story
   already has a presenter comment for that head (the `story` skill's *The demo before testing*).
2. Then it dispatches the deployer, **whatever the presenter reported**.

The presenter runs the app on this machine. The slot runs one agent at a time, so two demos never share the app's
ports.

Record a presenter's `blocked` or `gate` in the run file and the report. Never relay it, and never wait on it. Dispatch
the deployer next.

- For its gate, log no `gate.open`, and start no timer.
- The gate is closed once you record it. Never log a `gate.answer` for it.

**The merge slot is free when its deployer reports** `done`, `handoff` or `blocked`.

- A gated deployer keeps the slot until it is resumed and reports again. No other deployer starts meanwhile.
- The reports table says what to dispatch next.

**A lane's gate does not stop the other lanes.** The merge slot does not gate the lanes.

**A blocked story is dropped, not the run.** A phase agent's `blocked` in a lane drops its story:

1. Record the reason, and the command that unblocks it.
2. Free the lane and its locks.
3. Fill the lane from the queue.

Drop with it every story still waiting whose `blockedBy` reaches the dropped one, directly or through another dropped
story. Record each as `blocked by #<id> (dropped)`.

The other lanes and the merge slot carry on. The run ends when the queue is empty.

Only a cause every lane shares stops the run (*Reports*):

- the harness's nesting limit;
- the GitHub rate limit, after its one wait (GHB-3);
- a blocked deployer.

## Run file

The sprint's folder `.bir/sprints/YYYY-MM-DD-<slug>/` holds `run.md` and `events.log`. It is published to the `bir`
branch with `record.py` only.

Write, update, publish and resume it as `~/.bir/kit/skills/ship-sprint/run-file.md` says.

- Update it after each report, and before stopping on a gate or a block.
- Publish it at the points *Publish* lists in that file.

## Events log

Log every event with `sprint-log.sh`, as `~/.bir/kit/skills/ship-sprint/events-log.md` says.

- Only append.
- Log before you act.
- Log only the events and keys its table names.

## Dispatch

Dispatch each phase agent as the `story` skill's *Dispatch* says:

- the agent ID, never a generic agent;
- the prompt with the repository path, and the `Harness:` and `Model:` lines;
- the model from `agent_models`, where the harness takes one.

Two things differ:

- **You dispatch in the background.** That skill reserves background dispatch for this one.
- **If the harness cannot resume a session, stop and ask.** Never use that skill's re-dispatch with the answers so
  far. The one exception is a re-run's gated phase (`run-file.md`, *A re-run*).

Keep each session id. Read only the agent's final report (`~/.bir/kit/agent-report.md`), never its tool transcript.

Read the whole report:

| Field | Carries |
|---|---|
| `NOTES` | the questions, one per line |
| `PROTOTYPE` | the prototype paths |
| `FRICTION`, `OFF_PLAN`, `FINDINGS` | what you log for the retro (*Reports*), never what you route on |

You never poll for a report.

When a report still names a running child, the phase is not finished. Resume that session. Never record the report, and
never free the story's locks.

**A story's first phase** comes from the `story` skill's *Ship* start-point table, read once per story when its lane
starts.

- A start at the deployer is a staged story: an approved head, or a merge already done. Add it to the merge queue,
  without dispatching anyone in the lane.
- A start that stops skips the story, and records why. Examples are Backlog, a `Final` review, and a status the pull
  request contradicts.

**A lane's next phase** follows that skill's routing:

| The report | Do |
|---|---|
| developer `NEXT: review <pr>` | dispatch the reviewer |
| reviewer `NEXT: implement <id>` | dispatch the developer |
| reviewer `NEXT: merge <pr>` | stage the story; never dispatch a deployer from the lane |

**A merge** is `deployer <pr-number>`, dispatched only when no other agent holds the merge slot. With `demo.auto`, it
comes after `presenter demo <id>` (*The demo before the merge*).

**The user runs the QA**, by hand, after the run or while it goes on (the `story` skill's *Your QA*). Dispatch no agent
for it.

- A story the deployer moved to `tracker.statuses.in_testing` is shipped for the run.
- Its dependents keep shipping.
- The user files a QA failure as a bug.
- A run file written before QA became manual may still carry a `qa:` resume clause, a QA queue or a `QA` column.
  Ignore them.

## Wake-up

A background phase notifies you when it finishes. A notification can be lost. The wake-up alarm then finds the finished
phase later.

Each phase in flight has its own deadline, kept by `sprint-watchdog.py`. One alarm wakes you at the earliest of them.

```bash
W=~/.bir/kit/scripts/sprint-watchdog.py
python3 $W reset <sprint-id>                                     # once, before the first dispatch (a re-run too)
python3 $W start <sprint-id> <id> --agent <agent> --session <session> \
  [--branch <branch> --worktree <worktree>] --minutes <sprint.watchdog>   # at every phase.start, resume included
python3 $W end <sprint-id> <id>                                  # its report arrives, or its gate opens
python3 $W check <sprint-id> --status <id>=running|finished|unknown …   # at every wake-up
```

`--branch` and `--worktree` are for a developer phase only.

- Its branch is `branch.pattern` with the story's id.
- Its worktree is the one its last report named. Its first phase has none: omit it.
- The other agents change nothing git can see. So they are started without either, and their silence is shown as
  `stuck`, never resumed.

**The alarm** is the harness's background shell (`~/.bir/kit/references/harnesses.md`). It runs a `sleep` of the
seconds the last `alarm <seconds>` line printed, and nothing else. It is numbered in its command
(`sleep 840 # alarm 7`).

- Start one before the first dispatch, and again after every wake-up.
- Never stop an older one. When one finishes that is not the newest, it does nothing.
- `alarm none` starts none.

**A wake-up** is the alarm's finish, or any report or answer that wakes you.

1. Re-read the run file. Read each in-flight story's status with `gh-board.sh status <id>` (*Snapshot*).
2. Run `check`, with each phase's `--status` from the harness (the *Liveness* row of `harnesses.md`'s table, *The
   harnesses*). Omit it where the harness cannot say.
3. Act on each line:

   | Line | Meaning | Do |
   |---|---|---|
   | `resume` | its notification was lost | log `run.wakeup` with it under `recovered`, then its `phase.start` with `resume=yes`, and resume the session |
   | `stuck` | running, silent for two deadlines (a permission prompt, a hung command) | *A stuck phase*, below |
   | `alive` or `wait` | | nothing |

   **A stuck phase:**

   - Show it to the user, labelled with the story and the agent. Send a notification where the harness has one.
   - Log `run.wakeup` with it under `stuck`.
   - Never resume it or free its locks. Why: two sessions on one branch would conflict.

   **A stuck phase ends** one of two ways:

   - The user answers its prompt in that session. Its report then routes as any other.
   - The user stops that session, and tells this one `drop #<id>`. Drop the story (*A blocked story is dropped*), and
     log `story.dropped` with `reason=stuck`.

4. Show every gate still open again, labelled, with its notification. Why: a question shown once can be lost.
5. Start a timer for an open gate that has none (*Unattended gates*).
6. Start the next alarm.

A phase's own report ends its wait the moment it arrives. The deadlines only cover the case where none does.

## Unattended gates

A gate waits for the user only so long. When it opens:

1. Log `gate.open`.
2. Show its `NOTES`, labelled with the story id and the agent.
3. Send a notification where the harness has one (the *Notification* row of
   `~/.bir/kit/references/harnesses.md`'s table, *The harnesses*): `<story> gated (<agent>, <GATE>): <first question>`.
4. Publish the run file.
5. Start the gate's timer.

The timer is a background shell running a `sleep` of `sprint.gate_timeout` minutes, and nothing else.

- There is one per open gate.
- Its command is labelled with the story and the gate's number in the run (`sleep 1800 # gate #42 3`).
- A timer acts only on the gate its label names. When that gate was answered, its finish does nothing, even if the
  story has gated again since.
- `0` keeps a gate open until the user answers.

Send the user's answer to the session, as for any gate (*Reports*). The timer's finish later does nothing.

When a timer finishes on a gate still open, take the agent's recommendations, as
`~/.bir/kit/skills/ship-sprint/unattended-gates.md` says.

`GATE: approval` never times out. Why: only the product owner can answer it.

## Before each dispatch

**A story's first phase: its status.** Re-read it from the snapshot (`bash ~/.bir/kit/scripts/gh-board.sh status <id>`).

- When it is missing, run one `snapshot <tracker.project> --refresh`. Why: an agent clears the cache after a board
  write (GHB-5).
- When the story is already shipped (`tracker.statuses.in_testing` or `tracker.statuses.done`), skip it, and update the
  run file.
- The exception is a story in `tracker.statuses.in_testing` whose local branch or worktree still exists. It goes to
  the merge queue, for the deployer's cleanup (the `story` skill's *Ship* start-point table).

**Its `blockedBy`.** Re-read it. A blocker still open:

| The blocker | Do |
|---|---|
| in the queue | a wait: skip the story, and try the next one |
| dropped in this run | drop the story |
| neither closed nor in the queue | drop the story the same way, recording the blocker's id, its state and `ship <blocker>` |

**An epic.** If an item gained open sub-issues since the snapshot, skip it, and report it as an epic.

**Plan drift.** Check it for a story's first phase at the developer, when that is a first developer dispatch as the
`story` skill's *Plan drift* defines it. Never check it for a re-run's developer that resumes a review or a handoff.

Run the `story` skill's *Plan drift* against the default branch as it is now, its blockers merged since the queue was
built.

- Judge its expected commits from this run's events log.
- For a blocker that shipped in this run, read its developer's `phase.note` lines of `kind=off-plan`.
- Look for the lines that name a step of the blocker's plan whose files those commits touched.
- If there are none, the blocker merged on its plan.
- If there are some, pass them to the analyst as `#<blocker> merged off its plan:`.

When there is drift, log `plan.drift`.

| The drift | Do |
|---|---|
| every commit expected | dispatch the developer, with no revise |
| any other | dispatch `analyst revise <id>` with the defect, in the story's lane, under its locks (`phase=revise`) |

The drift `revise`:

| The analyst | Do |
|---|---|
| `done` with `NEXT: plan unchanged` | drop the story as blocked (where the `story` skill stops the chain), with `revise <id>` as the command that unblocks it |
| `done` with any other `NEXT` (`NEXT: implement <id>` included) | dispatch the developer in its lane, or the next free one (*A story that needs a lane again*) |
| `GATE: question` | treat it as any gate |

When a story's plan changed, re-read its touched components (*Plan components*) before you dispatch the developer. If the
story now needs a lock it does not hold, do not dispatch. Send the story back to the queue, and free its lane
(`lane.free` with `reason=requeued`).

**A story's first phase: the locks.** Re-read every running story's paths. A gated story holds no lock. Check that the
locks this story needs are still free.

**A board write** by a dispatched agent is one `bash ~/.bir/kit/scripts/gh-board.sh set-status`, which clears the
snapshot itself. Never retry it in a loop across lanes (GHB-3, GHB-6).

## Reports

Each row is a phase agent's report (`~/.bir/kit/agent-report.md`). The agent is the one you dispatched for that
session. Log in this order:

1. its `phase.end`, before you act on the row;
2. a `phase.note` per `FRICTION` and `OFF_PLAN` entry;
3. the events the row causes (*Events log*):
   - a gate's `gate.open` (never the presenter's), and `lane.free` for a phase in a lane;
   - a staged story's `merge.staged` and `lane.free`;
   - a deployer's `story.shipped` or `merge.handoff`;
   - a drop's `story.dropped`;
   - a stop's `run.stop`.

| Report | You |
|---|---|
| developer `OUTCOME: done`, `NEXT: review <pr>` | record the PR; dispatch the reviewer in *The story's lane*, below |
| reviewer `OUTCOME: handoff`, `NEXT: implement <id>` | record the round; dispatch the developer in *The story's lane*, below |
| reviewer `OUTCOME: done`, `APPROVAL: yes`, `NEXT: merge <pr>`, `STATUS` is `tracker.statuses.review` | *A staged story*, below |
| reviewer `OUTCOME: blocked`, `APPROVAL: no` on a `Final` review | *A spent review*, below |
| presenter, any report, in the merge slot | record its comment URL, or its reason or questions, in the run file; for a gate, log no `gate.open` and start no timer; dispatch the deployer for the same pull request |
| deployer `OUTCOME: done`, `NEXT: none`, `STATUS` is `tracker.statuses.in_testing`, the story's worktree and local branch removed | record it; drop it from the merge queue; record the unticked QA items left in its checklist (the `story` skill's *Your QA*); then the next merge or story |
| deployer `OUTCOME: handoff`, `NEXT: review <pr>`: a mechanical conflict resolved (a new head), or a head no review approved | *A deployer handoff*, below, to the reviewer |
| deployer `OUTCOME: handoff`, `NEXT: implement <id>`: a semantic conflict, a version collision or the exhausted cap, nothing pushed | *A deployer handoff*, below, to the developer |
| developer or reviewer `OUTCOME: gate`, `GATE: plan` | show `NOTES`, labelled with the story id and the agent; then *A plan gate*, below |
| analyst `OUTCOME: done`, `NEXT: plan unchanged` on a drift `revise` (*Before each dispatch*) | drop the story as blocked, with `revise <id>` to unblock it |
| analyst `OUTCOME: done` with any other `NEXT` (`NEXT: implement <id>` included) on a drift `revise` | the plan is current: check its locks, then dispatch the developer or requeue the story, as *Before each dispatch* says |
| analyst `OUTCOME: gate`, `GATE: question` on a `revise` (an acceptance-criteria change, or a term the glossary lacks) | as any gate: label it, wait for the answer, resume that session |
| any agent `OUTCOME: gate` | *Any other gate*, below |
| a developer, reviewer or analyst `OUTCOME: blocked` | *A blocked phase*, below |
| deployer `OUTCOME: blocked`: a deployment still red after its restarts, a refused merge, a surviving worktree or branch | record the reason, and stop the run; *A blocked deployer*, below |
| a report whose `STATUS` and the board disagree, or a `NEXT` the row of its agent does not route | stop, and never guess |
| missing, unreadable, no contract block, or a report that still names a running child | resume the agent's session, or stop; never guess |

**The story's lane** is the lane it already holds. After a resumed gated phase, it is the next free lane.

**A staged story:**

1. Record it, and add the PR to the merge queue.
2. Free the lane and its locks.
3. Dispatch the next story. Dispatch the merge when the slot is free.

**A spent review.** The `review.rounds` rounds are spent.

1. Record the findings.
2. Drop the story (*A blocked story is dropped*). The other lanes carry on.
3. Tell the user to fix the findings, then rerun `review <pr>`.

**A deployer handoff:**

1. Record it, and drop the PR from the merge queue.
2. Give the story the next free lane under its locks (*A story that needs a lane again*).
3. Dispatch the agent the row names.
   - The reviewer: the new head needs a review before it merges.
   - The developer: its next report routes to the reviewer, as above.

**Any other gate:**

1. Show `NOTES`, labelled with the story id and the agent. Why: several phases can gate at once.
2. Start its timer (*Unattended gates*).
3. Send the user's answer, or the timer's assumed one, to that session, and wait again.

**A plan gate** (a developer's or a reviewer's `GATE: plan`):

| The user | Do |
|---|---|
| yes | dispatch `analyst revise <id>` with the defect, in the background and in no lane; the story gives up its lane and its locks, as any gated phase |
| no | record it, and drop the story, as a blocked phase |

The analyst's revise then reports:

| The analyst | Do |
|---|---|
| `done` with `NEXT: plan unchanged` (the user refused its acceptance-criteria change) | drop the story, as on a no |
| `done` with any other `NEXT` (`NEXT: implement <id>` included) | re-read its touched components, take its locks, then resume the gated session (below) |

Before that resume:

1. Re-read the story's touched components (*Plan components*). The new set replaces the old in the run file.
2. Take the new lock set. If a lock is held, wait for it, as for any gated phase.
3. Resume the gated session with `The plan is revised: re-read it where the story's Plan line points, then carry on`.

**A blocked phase** (a developer's, a reviewer's or an analyst's `blocked`):

1. Record the reason.
2. Drop the story with its waiting dependents (*A blocked story is dropped*).
3. Fill the freed lane.

- When the reason is an unmerged story prerequisite, name the exact
  `gh issue edit <story> --add-blocked-by <blocker>` command, and record it in the run file.
- When the reason is the harness's nesting limit, or the GitHub rate limit after its one wait (GHB-3), stop the run
  instead. Why: every lane would hit it.

**A blocked deployer** stops the run. Why: every later merge would land on the same default branch, or meet the same
refusal. Where the story stays:

| The block | The story stays in |
|---|---|
| a deployment still red, after a merge that succeeded | `tracker.statuses.deploying` |
| a refused merge, before any deployment | `tracker.statuses.review` |
| a surviving worktree or branch, after the close | `tracker.statuses.in_testing`; `merge <pr>` removes them once their cause is fixed |

If the harness cannot resume a session, follow *Dispatch*.

Never dispatch a new agent to answer a gate. The questions and the answers live only in the session that asked.

A stop never kills a phase already running.

- Let it finish, and record its report in the run file.
- Dispatch nothing new: not the next phase of its story, and not the merge of a pull request it stages.

## Report

One table, with these columns:

- story, lane, title, PR, status, last phase, outcome;
- the unticked QA items left, with the plan's **QA:** link.

Then:

- the merge queue left over;
- the epics, with their child progress;
- the stories skipped, deferred or dropped, and why (a dependent names the story it was dropped with);
- the leftover work;
- the sprint folder, and its published URL on the `bir` branch (or why the publish failed);
- the command to resume (`ship-sprint --resume <sprint-id>`), or, once `run.end` is logged, `retro-sprint <id>` for
  its retro.

Do not repeat the agents' tool output.

## Stop and ask

- the profile is missing, or its `platform` is not GitHub;
- a phase agent hits the harness's nesting limit;
- the board cannot be resolved to exactly one project;
- the queue has a cycle;
- a queued story's plan is missing, or its components cannot be read from it;
- a gate needs the user's answer, and its timer cannot take it (*Unattended gates*);
- a deployer is blocked;
- a report and the board disagree;
- a phase agent is blocked by the GitHub rate limit after its one wait (GHB-3);
- an agent session cannot be resumed, except a re-run's gated phase (*Dispatch*).

## Done when

One of these holds.

**The run finished:**

- every queued story is `tracker.statuses.in_testing`, dropped or skipped, with its reason in the run file;
- the merge queue is empty;
- `run.end` is logged;
- the sprint folder is published, or the report says why its publish failed.

**The run stopped** on a gate or a block. The run file names:

- the state of every lane;
- every gated phase;
- the merge queue;
- the exact resume point.
