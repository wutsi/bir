---
name: bir-ship-sprint
description: Use when asked to ship a whole sprint — every story in Ready, several lanes in parallel with merges serialized — e.g. "ship the sprint", "ship all ready stories", "run the sprint", "bir-ship-sprint". Not for one story (use `bir-story`'s `ship`).
---

# Ship sprint

You ship the stories in `tracker.statuses.ready`, in up to `sprint.lanes`
parallel lanes (four when the profile has no such value).

A lane is one story going from `ready` to an approved pull request.
You run the `bir-story` skill's `ship <id> --to-review` chain for it yourself.
You dispatch its developer and reviewer one phase at a time, and the analyst's
`revise` on a plan gate.
When that `revise` needs a prototype, you dispatch the designer too.

You merge the approved pull requests one at a time, each through a deployer.
You have the shipped stories verified one at a time, each by a tester.

Your work:

- compute the queue;
- fill the lanes under the resource locks;
- dispatch the phase agents;
- route their reports;
- relay gates;
- record progress.

You never code, review, merge, push or edit the board yourself.
Your pushes go through `record.py`: the sprint record (*Run file*), then the
retro's files (*After `run.end`*).

There is one level of orchestration.
You dispatch every phase agent directly.
The developer and the reviewer may dispatch their own helpers.
The nesting is the same as the `bir-story` skill's.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
|---|---|
| `bir-ship-sprint` | a new run on every story in Ready |
| `bir-ship-sprint 360 375` | a new run on those story ids |
| `bir-ship-sprint --resume <sprint-id>` | a re-run of that sprint |
| `bir-ship-sprint --resume` | a re-run of the newest unfinished sprint |

- Without ids, the queue takes every story in Ready.
- An id that is not in Ready is not added.
- The exception is a re-run. It queues again the stories its run file names as
  waiting, running, gated, staged or dropped, whatever their status.
  - Each resumes from its start point (*Run file*).
  - It queues every dropped story
    except one dropped for `failed verification of #<id>`.
- A re-run keeps the explicit ids its run file records.

**An unfinished sprint** is a sprint folder whose `events.log` has no `run.end`.
Look for one locally and on the `bir` branch (`record.py list`, *Run file*).

- `--resume` without an id takes the newest unfinished sprint. If there is none,
  stop and ask.
- On a plain `bir-ship-sprint` while an unfinished sprint exists, ask the user
  whether to resume it. Never guess.

**Read first:**

- the repository's agent instructions (`AGENTS.md`);
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it
  read from the environment;
- the references `~/.bir/kit/references/README.md` describes, notably the GitHub
  API budget (`GHB-*`), the harnesses and the agent principles;
- the `bir-story` skill (`~/.bir/kit/skills/bir-story/SKILL.md`).

The `bir-story` skill's *Dispatch* applies here too.
When this file says otherwise, follow this file.

The profile supplies `tracker.project`, `tracker.statuses.*`,
`repository.story_ref`, `repository.default_branch` and `components`.
It also supplies, optionally:

| Value | When absent |
|---|---|
| `locks` | none |
| `agent_models` | no model passed |
| `sprint.lanes` | 4 |
| `sprint.watchdog` | 15 |
| `sprint.gate_timeout` | 30 |

If the profile is missing, or its `platform` is not `github`, stop and ask.

## Preconditions

- **Nesting.** The harness must allow a subagent to dispatch its own. The phase
  agents' helpers are one level below them, as under the `bir-story` skill
  (`~/.bir/kit/references/harnesses.md`, *Nesting*). When a phase agent reports
  the nesting limit, the run is blocked. Report the harness setting it names,
  and stop.
- **Background.** The harness must run subagents in the background. These are
  the run's only background dispatches, besides the wake-up alarm and the gates'
  timers:
  - up to `sprint.lanes` phase agents;
  - one deployer in the merge slot;
  - one tester in the verify slot;
  - an `analyst revise`, or its designer, per plan-gated story;
  - the gated phases resumed while every lane is full.

  Each phase agent dispatches its own helpers in the foreground, so it cannot
  end its turn with a helper still running.
  - When the harness cannot run them in the background, run one lane, and say so
    in the report.
  - When it can run fewer at once, run as many as it can, and say so.
- **No guess.** Never guess a story, a blocker or a pull request. When a value
  is ambiguous, stop and ask.

## Snapshot

Take the board snapshot, and enrich the Ready items, as
`~/.bir/kit/skills/bir-ship-sprint/snapshot.md` says:

- one board snapshot, reused while it holds (GHB-1);
- one GraphQL call per story, for its blockers, sub-issues and Priority;
- never a truncated page.

An agent's board write clears the snapshot (GHB-5).
Then `gh-board.sh status` fails with `no board snapshot`.

- Take one `snapshot <tracker.project> --refresh` before the next `status`.
- Never take more than one per cleared snapshot.

## Queue

Build the queue once, at the start.
A story joins it later only when the user adds it (*Adding a story to a running
sprint*).
Build it in this order:

1. **Keep the explicit ids**, when given: intersect them with the Ready items. A
   story that is not Ready is not added, except on a re-run (*Arguments*).
2. **Drop a story already shipped**: `tracker.statuses.in_testing` or
   `tracker.statuses.done`. This comes before the epic check, because a shipped
   story's open sub-issue is a QA bug filed under it, not a child story.
3. **Drop an epic.** An item with at least one open sub-issue is a parent, never
   queued.
   - Report it as `#<id> — <closed>/<total> children closed`.
   - Its own status is irrelevant: a child ships while its parent is in
     `tracker.statuses.backlog`.
4. **Check the blockers.** Every `blockedBy` node must be closed.
   - The deployer closes a story when it ships, at
     `tracker.statuses.in_testing`. Its pending verification and QA do not gate
     a dependent.
   - A closed blocker whose verification failed in this run is not cleared: see
     *A failed verification*.
   - A blocker in the queue is ordered before its dependent.
   - For any other blocker, apply *An open blocker*, below, before the first
     dispatch.
5. **Sort** topologically on `blockedBy`. If there is a cycle, stop the run.
6. **Break ties** by Priority (`P0`, `P1`, `P2`, unset), then by issue number
   ascending.
7. **Explicit ids order the result**, when given. The order you were given wins
   among the selected stories, except where `blockedBy` constrains them. It
   never bypasses a blocker, and never adds a story that is not Ready.

Hierarchy says "child before parent", never "sibling 1 before sibling 2".
Dependencies come only from `blockedBy`.
Ignore prose such as "Part of #294" or "after #297".

**An open blocker** has the same effect when you build the queue, fill a lane or
dispatch a story's first phase:

| The blocker | Do |
|---|---|
| in the queue | leave the story waiting, and try the next one |
| dropped in this run | drop the story (*A blocked story is dropped*) |
| neither closed nor in the queue | drop the story the same way, with its waiting dependents |

In the last case, record in the run file `blocked by #<blocker>`, the blocker's
state, and the `bir-ship <blocker>` command to run first.

### Adding a story to a running sprint

Follow `~/.bir/kit/skills/bir-ship-sprint/adding-a-story.md` only when the user
tells this session to add a story (`add #793`, "also ship 793").

Never pick up a story that reaches Ready on the board while the run goes on.
If the user asks why it is not running, say so.

### Plan components

Read each queued story's **touched components** from its plan, as
`~/.bir/kit/skills/bir-ship-sprint/snapshot.md`, *Plan components*, says.

## Lanes and resource locks

**Up to `sprint.lanes` lanes at once** (four when the profile has no value).
A lane holds one story, and runs one phase agent at a time.

Fill them from the queue. For each free lane:

1. Take the earliest story still waiting whose blockers are closed and whose
   locks are all free.
2. Count its locks as held.

When a story's lock is held, leave it waiting, and try the next one.

- A held lock never idles a lane.
- A story never starts ahead of an earlier one that could have started.

When a blocker is still open, apply *An open blocker* (*Queue*).

**The story locks.**
A story takes the `components[].locks` of every touched component.

- Each lock is named in the profile's `locks`, with the reason two stories
  cannot share it.
- Each lock admits one story at a time.
- Two stories run together only when they share no lock.
- A story that takes no lock runs beside anything.
- A library change takes the locks of every component that depends on it, since
  their suites run.

Two stories may share any other component.
Their merges are serial, so an overlap surfaces as a merge conflict in the
second one.
The deployer then does one of these:

- When every conflicted file is mechanical, it resolves the conflict and sends
  the pull request back to review. It does so at most
  `deployment.conflict_passes` times (2 by default).
- Otherwise, or once that cap is spent, it hands the pull request to that
  story's author.
- When both stories added a file with the same version (`conflicts.ordered`), it
  hands the pull request to the second story's author. Git sees no conflict
  there.

**One merge at a time.**
A deployer merges a staged pull request.
It is dispatched only when no other deployer is running.

- The merge is not a lane, and does not count against the lane cap.
- It builds nothing locally. The deployer only merges, watches CI and restarts a
  failed run (up to `deployment.restarts` times).
- The lanes keep running while a merge does.
- Merge in approval order. Why: a story starts only once its blockers are
  closed, so its branch already carries them. Approval order cannot put a story
  ahead of its blocker.

**One verification at a time.**
A tester verifies a story the deployer shipped.
It is dispatched only when no other tester is running.

- The verify slot is not a lane and not the merge slot. It takes no lock.
- A story joins the verify queue when it ships and its start point is `verify`
  (*Dispatch*). The queue keeps the order the stories shipped in.
- On `unknown`, record it as a tester's `blocked`. It never stops the run.
- Why one: sandboxes use fixed ports, and test accounts are shared.
- The lanes, the merges and the dependents do not wait for it.
- The slot is free when its tester reports.

**A lane stays busy from its first phase to its last.**
Dispatch the next phase at once, in the same lane and under the locks it already
holds, after:

- a developer report routed to the reviewer;
- a reviewer handoff routed to the developer.

**A lane is free again when its story is staged or dropped.**
Both release its locks.

**A gated phase is paused.**
It occupies no lane, and **gives back its story's locks** while it waits.

- Why: it runs nothing, and a lock it held would idle every story that needs it.
- When its answer comes back, it takes its locks again. Like a first phase, it
  waits while another story holds one.
- It then resumes, even when every lane is full. Why: it is short, and its
  questions live only in its session.
- That resumed phase logs `lane=-`, and no `lane.assign`.
- Its story takes the next free lane for the phases after it, and logs
  `lane.assign` then.

**A story that needs a lane again** after leaving one goes ahead of every
waiting story.
These are:

- a deployer handoff routed to the reviewer or the developer;
- the next phase after a resumed gated phase;
- a drift revise's developer after its gate.

It takes the next free lane under its locks.

- Log `story.wait` when it waits, as for any story.
- Log `lane.assign` when it takes the lane.

**The merge slot is free when its deployer reports** `done`, `handoff` or
`blocked`.

- A gated deployer keeps the slot until it is resumed and reports again. No
  other deployer starts meanwhile.
- The reports table says what to dispatch next.

**A lane's gate does not stop the other lanes.**
The merge slot does not gate the lanes.

**A blocked story is dropped, not the run.**
A phase agent's `blocked` in a lane drops its story:

1. Record the reason, and the command that unblocks it.
2. Free the lane and its locks.
3. Fill the lane from the queue.

Drop with it every story still waiting whose `blockedBy` reaches the dropped
one, directly or through another dropped story.
Record each as `blocked by #<id> (dropped)`.

The other lanes and the merge slot carry on.
The run ends when the queue is empty.

Only a cause every lane shares stops the run (*Reports*):

- the harness's nesting limit;
- the GitHub rate limit, after its one wait (GHB-3);
- a blocked deployer.

## Run file

The sprint's folder `.bir/sprints/YYYY-MM-DD-<slug>/` holds `run.md` and
`events.log`.
It is published to the `bir` branch with `record.py` only.

Write, update, publish and resume it as
`~/.bir/kit/skills/bir-ship-sprint/run-file.md` says.

- Update it after each report, and before stopping on a gate or a block.
- Publish it at the points *Publish* lists in that file.

## Events log

Log every event with `sprint-log.sh`, as
`~/.bir/kit/skills/bir-ship-sprint/events-log.md` says.

- Only append.
- Log before you act.
- Log only the events and keys its table names.

## Dispatch

Dispatch each phase agent as the `bir-story` skill's *Dispatch* says:

- the agent ID, never a generic agent;
- the prompt with the repository path, and the `Harness:` and `Model:` lines;
- the model from `agent_models`, where the harness takes one.

Two things differ:

- **You dispatch in the background.** That skill reserves background dispatch
  for this one.
- **If the harness cannot resume a session, stop and ask.** Never use that
  skill's re-dispatch with the answers so far. The one exception is a re-run's
  gated phase (`run-file.md`, *A re-run*).

Keep each session id, the analyst's included while its designer runs.
Read only the agent's final report (`~/.bir/kit/agent-report.md`), never its
tool transcript.

Read the whole report:

| Field | Carries |
|---|---|
| `NOTES` | the questions, one per line |
| `PROTOTYPE` | the prototype paths |
| `FRICTION`, `OFF_PLAN`, `FINDINGS` | what you log for the retro (*Reports*), never what you route on |

You never poll for a report.

When a report still names a running child, the phase is not finished.
Resume that session.
Never record the report, and never free the story's locks.

**A story's first phase** comes from its start point, read once per story when
its lane starts:

```bash
python3 ~/.bir/kit/scripts/ship-state.py <story-id>
```

Its last line names the step, and its `why:` line says why.

| The step | Do |
|---|---|
| `implement` | dispatch the developer for `implement <id>`, after *Plan drift* when `first=yes` |
| `review` | dispatch the reviewer |
| `merge` | the story is staged: add it to the merge queue, and dispatch no one in the lane |
| `verify`, `shipped`, `done`, `stop` or `ask` | skip the story, and record the `why:` line |
| `unknown`, or a crash | stop, and never guess |

**A lane's next phase** follows that skill's routing:

| The report | Do |
|---|---|
| developer `NEXT: review <pr>` | dispatch the reviewer |
| reviewer `NEXT: implement <id>` | dispatch the developer |
| reviewer `NEXT: merge <pr>` | stage the story; never dispatch a deployer from the lane |

**A merge** is `deployer <pr-number>`, dispatched only when no other agent holds
the merge slot.

**A verification** is `tester <story-id>`, dispatched only when no other agent
holds the verify slot.

**The user checks what the tester left**, by hand, after the run or while it
goes on (the `bir-story` skill's *Your QA*).

- A story the deployer moved to `tracker.statuses.in_testing` is shipped for the
  run.
- Its dependents keep shipping, except after *A failed verification*.
- The user files a QA failure as a bug.
- A run file written before QA became manual may still carry a `qa:` resume
  clause, a QA queue or a `QA` column.
  Ignore them.

## Wake-up

A background phase notifies you when it finishes.
A notification can be lost.
The wake-up alarm then finds the finished phase later.

Each phase in flight has its own deadline, kept by `sprint-watchdog.py`.
One alarm wakes you at the earliest of them.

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
- Its worktree is the one its last report named. Its first phase has none: omit
  it.
- The other agents change nothing git can see. So they are started without
  either, and their silence is shown as `stuck`, never resumed.

**The alarm** is the harness's background shell
(`~/.bir/kit/references/harnesses.md`).
It runs a `sleep` of the seconds the last `alarm <seconds>` line printed, and
nothing else.
It is numbered in its command (`sleep 840 # alarm 7`).

- Start one before the first dispatch, and again after every wake-up.
- Never stop an older one. When one finishes that is not the newest, it does
  nothing.
- `alarm none` starts none.

**A wake-up** is the alarm's finish, or any report or answer that wakes you.

1. Re-read the run file. Read each in-flight story's status with
   `gh-board.sh status <id>` (*Snapshot*).
2. Run `check`, with each phase's `--status` from the harness (the *Liveness*
   row of `harnesses.md`'s table, *The harnesses*). Omit it where the harness
   cannot say.
3. Act on each line:

   | Line | Meaning | Do |
   |---|---|---|
   | `resume` | its notification was lost | log `run.wakeup` with it under `recovered`, then its `phase.start` with `resume=yes`, and resume the session |
   | `stuck` | running, silent for two deadlines (a permission prompt, a hung command) | *A stuck phase*, below |
   | `alive` or `wait` | | nothing |

   **A stuck phase:**

   - Show it to the user, labelled with the story and the agent. Send a
     notification where the harness has one.
   - Log `run.wakeup` with it under `stuck`.
   - Never resume it or free its locks. Why: two sessions on one branch would
     conflict.

   **A stuck phase ends** one of two ways:

   - The user answers its prompt in that session. Its report then routes as any
     other.
   - The user stops that session, and tells this one `drop #<id>`. Drop the
     story (*A blocked story is dropped*), and log `story.dropped` with
     `reason=stuck`.
     A stuck tester's story is shipped: do not drop it. Treat its phase as a
     tester's `blocked`.

4. Show every gate still open again, labelled, with its notification. Why: a
   question shown once can be lost.
5. Start a timer for an open gate that has none, except a `GATE: prototype`
   (*Unattended gates*).
6. Start the next alarm.

A phase's own report ends its wait the moment it arrives.
The deadlines only cover the case where none does.

## Unattended gates

A gate waits for the user only so long.
A `GATE: prototype` is the exception: it waits until the user answers (`DEC-5`).
A `GATE: plan` never waits: *A plan gate* says what to do.

When a gate other than a `GATE: plan` opens:

1. Log `gate.open`.
2. Show its `NOTES`, labelled with the story id and the agent.
3. Send a notification where the harness has one (the *Notification* row of
   `~/.bir/kit/references/harnesses.md`'s table, *The harnesses*):
   `<story> gated (<agent>, <GATE>): <first question>`.
4. Publish the run file.
5. Start the gate's timer, unless it is a `GATE: prototype`.

The timer is a background shell running a `sleep` of `sprint.gate_timeout`
minutes, and nothing else.

- There is one per open gate that has a timer.
- Its command is labelled with the story and the gate's number in the run
  (`sleep 1800 # gate #42 3`).
- A timer acts only on the gate its label names. When that gate was answered,
  its finish does nothing, even if the story has gated again since.
- `0` keeps a gate open until the user answers.

When a timer finishes on a gate still open, follow
`~/.bir/kit/skills/bir-ship-sprint/unattended-gates.md`.

## Before each dispatch

**A story's first phase: its status.**
Re-read it from the snapshot
(`bash ~/.bir/kit/scripts/gh-board.sh status <id>`).

- When it is missing, run one `snapshot <tracker.project> --refresh`. Why: an
  agent clears the cache after a board write (GHB-5).
- When the story is already shipped (`tracker.statuses.in_testing` or
  `tracker.statuses.done`), skip it, and update the run file.
- The exception is a story in `tracker.statuses.in_testing` whose local branch
  or worktree still exists. It goes to the merge queue, for the deployer's
  cleanup (its start point is `merge`).

**Its `blockedBy`.**
Re-read it.

- When a blocker is still open, apply *An open blocker* (*Queue*).
- When a blocker's verification failed in this run, hold the story back (*A
  failed verification*).

**An epic.**
If an item gained open sub-issues since the snapshot, skip it, and report it as
an epic.

**Plan drift.**
Check it when the story's start point is `implement` with `first=yes`.

Follow `~/.bir/kit/skills/bir-implement/plan-drift.md` against the default
branch as it is now, its blockers merged since the queue was built.
Then add the line `Drift: checked` to the prompt of that developer.
Why: the developer checks it otherwise, and cannot read this run's `OFF_PLAN`
entries.

For a blocker that shipped in this run, the `OFF_PLAN` entries the check needs
are in this run's events log.

When there is drift, log `plan.drift`.

| The drift | Do |
|---|---|
| every commit expected | dispatch the developer, with no revise |
| any other | dispatch `analyst revise <id>` with the defect, in the story's lane, under its locks (`phase=revise`) |

The drift `revise`:

| The analyst | Do |
|---|---|
| `done` with `NEXT: plan unchanged` | drop the story as blocked (where the `bir-story` skill stops the chain), with `revise <id>` as the command that unblocks it |
| `done` with any other `NEXT` (`NEXT: implement <id>` included) | dispatch the developer in its lane, or the next free one (*A story that needs a lane again*) |
| `GATE: question` | treat it as any gate |
| `OUTCOME: handoff` | *A prototype handoff* (*Reports*) |

When a story's plan changed, re-read its touched components (*Plan components*)
before you dispatch the developer.
If the story now needs a lock it does not hold, do not dispatch.
Send the story back to the queue, and free its lane (`lane.free` with
`reason=requeued`).

**A story's first phase: the locks.**
Re-read every running story's paths.
A gated story holds no lock.
Check that the locks this story needs are still free.

**A board write** by a dispatched agent is one
`bash ~/.bir/kit/scripts/gh-board.sh set-status`, which clears the snapshot
itself.
Never retry it in a loop across lanes (GHB-3, GHB-6).

## Reports

Each row is a phase agent's report (`~/.bir/kit/agent-report.md`).
The agent is the one you dispatched for that session.
Log in this order:

1. its `phase.end`, before you act on the row;
2. a `phase.note` per `FRICTION` and `OFF_PLAN` entry;
3. the events the row causes (*Events log*):
   - a gate's `gate.open` and `lane.free` for a phase in a lane;
   - a staged story's `merge.staged` and `lane.free`;
   - a deployer's `story.shipped` or `merge.handoff`;
   - a tester's `story.verified`, on `done` only;
   - a drop's `story.dropped`;
   - a stop's `run.stop`.

| Report | You |
|---|---|
| developer `OUTCOME: done`, `NEXT: review <pr>` | record the PR; dispatch the reviewer in *The story's lane*, below |
| reviewer `OUTCOME: handoff`, `NEXT: implement <id>` | record the round; dispatch the developer in *The story's lane*, below |
| reviewer `OUTCOME: done`, `APPROVAL: yes`, `NEXT: merge <pr>`, `STATUS` is `tracker.statuses.review` | *A staged story*, below |
| reviewer `OUTCOME: blocked`, `APPROVAL: no` on a `Final` review | *A spent review*, below |
| deployer `OUTCOME: done`, `NEXT: none`, `STATUS` is `tracker.statuses.in_testing`, the story's worktree and local branch removed | record it; drop it from the merge queue; record the unticked QA items left in its checklist (the `bir-story` skill's *Your QA*); add it to the verify queue (*One verification at a time*); then the next merge, verification or story |
| tester `OUTCOME: done`, no failed criterion, `STATUS` is `tracker.statuses.done` or `tracker.statuses.in_testing` | record the count of each verdict and the unticked QA items left; then the next verification |
| tester `OUTCOME: done`, a failed criterion, `STATUS` is `tracker.statuses.in_testing` | the same, then *A failed verification*, below |
| tester `OUTCOME: blocked` | record the reason and `bir-ship <id>`; then the next verification. The story stays shipped: drop nothing, and do not stop the run |
| deployer `OUTCOME: handoff`, `NEXT: review <pr>`: a mechanical conflict resolved (a new head), or a head no review approved | *A deployer handoff*, below, to the reviewer |
| deployer `OUTCOME: handoff`, `NEXT: implement <id>`: a semantic conflict, a version collision or the exhausted cap, nothing pushed | *A deployer handoff*, below, to the developer |
| developer or reviewer `OUTCOME: gate`, `GATE: plan` | show `NOTES`, labelled with the story id and the agent; then *A plan gate*, below |
| analyst `OUTCOME: done` on a drift `revise` | what the drift `revise` table says for its `NEXT` (*Before each dispatch*, *Plan drift*) |
| analyst `OUTCOME: gate`, `GATE: question` on a `revise` (an acceptance-criteria change, or a term the glossary lacks) | as any gate: label it, wait for the answer, resume that session |
| analyst `OUTCOME: handoff`, `NEXT: build the prototype` on a `revise` | *A prototype handoff*, below |
| designer `OUTCOME: gate` | *A prototype handoff*, below |
| any other agent `OUTCOME: gate` | *Any other gate*, below |
| a developer, reviewer, analyst or designer `OUTCOME: blocked` | *A blocked phase*, below |
| deployer `OUTCOME: blocked`: a deployment still red after its restarts, a refused merge, a surviving worktree or branch | record the reason, and stop the run; *A blocked deployer*, below |
| a report whose `STATUS` and the board disagree, or a `NEXT` the row of its agent does not route | stop, and never guess |
| missing, unreadable, no contract block, or a report that still names a running child | resume the agent's session, or stop; never guess |

**The story's lane** is the lane it already holds.
After a resumed gated phase, it is the next free lane.

**A staged story:**

1. Record it, and add the PR to the merge queue.
2. Free the lane and its locks.
3. Dispatch the next story. Dispatch the merge when the slot is free.

**A spent review.** The `review.rounds` rounds are spent.

1. Record the findings.
2. Drop the story (*A blocked story is dropped*). The other lanes carry on.
3. Tell the user to fix the findings, then rerun `review <pr>`.

**A failed verification** holds back the stories built on the failed one.
A dependent is a story whose `blockedBy` reaches the failed story, directly or
through another held-back story.

| The dependent | Do |
|---|---|
| never had a lane in this run | drop it with the reason `failed verification of #<id>`, and log `story.dropped`. It stays in `tracker.statuses.ready` |
| had a lane | let it carry on, and name it in the report |

- The failed story stays shipped. Never drop it.
- The hold lasts for this sprint, its re-runs included.
- Never file the bug, and never edit a dependent's `blockedBy`. The report gives
  the user the command.

**A deployer handoff:**

1. Record it, and drop the PR from the merge queue.
2. Give the story the next free lane under its locks (*A story that needs a lane
   again*).
3. Dispatch the agent the row names.
   - The reviewer: the new head needs a review before it merges.
   - The developer: its next report routes to the reviewer, as above.

**Any other gate:**

1. Show `NOTES`, labelled with the story id and the agent. Why: several phases
   can gate at once.
2. Start its timer, unless it is a `GATE: prototype` (*Unattended gates*).
3. Send the user's answer, or the timer's assumed one, to that session, and wait
   again.

**A plan gate** (a developer's or a reviewer's `GATE: plan`):

1. Log `gate.open`, then `gate.answer` with `decision=revise`. Do not ask the
   user (`~/.bir/kit/references/principles/decision.md`).
2. Dispatch `analyst revise <id>` with the defect, in the background and in no
   lane. The story gives up its lane and its locks, as any gated phase.
3. If the same defect gates again after its revision, treat it as *Any other
   gate* instead, with no timer. Ask the user whether to revise again or drop
   the story.

The analyst's revise then reports:

| The analyst | Do |
|---|---|
| `done` with `NEXT: plan unchanged` (the user refused its acceptance-criteria change) | record it, and drop the story, as a blocked phase |
| `done` with any other `NEXT` (`NEXT: implement <id>` included) | re-read its touched components, take its locks, then resume the gated session (below) |

An `OUTCOME: handoff` is *A prototype handoff*, below.

Before that resume:

1. Re-read the story's touched components (*Plan components*). The new set
   replaces the old in the run file.
2. Take the new lock set. If a lock is held, wait for it, as for any gated
   phase.
3. Resume the gated session with
   `The plan is revised: re-read it where the story's Plan line points, then carry on`.

**A prototype handoff** (the analyst's, on a `revise`):

Follow *The prototype of a story* in `~/.bir/kit/agents/bir.md`, with these
differences:

1. Dispatch the designer in the background, where the `revise` ran: in the
   story's lane under its locks, or in no lane.
2. Its `GATE: question` and its `GATE: prototype` are *Any other gate*. The
   story gives up its lane and its locks, as any gated phase. A
   `GATE: prototype` has no timer.
3. Send feedback to the designer's session.
4. On the user's approval, log `gate.answer` with `decision=approved`. Then
   resume the analyst's session, as a gated phase resumes.
5. Route the analyst's next report as its `revise` says: *A plan gate*, or the
   drift `revise` table.

**A blocked phase** (a developer's, a reviewer's, an analyst's or a designer's
`blocked`):

1. Record the reason.
2. Drop the story with its waiting dependents (*A blocked story is dropped*).
3. Fill the freed lane.

- When the reason is an unmerged story prerequisite, name the exact
  `gh issue edit <story> --add-blocked-by <blocker>` command, and record it in
  the run file.
- When the reason is the harness's nesting limit, or the GitHub rate limit after
  its one wait (GHB-3), stop the run instead. Why: every lane would hit it.

**A blocked deployer** stops the run.
Why: every later merge would land on the same default branch, or meet the same
refusal.
Where the story stays:

| The block | The story stays in |
|---|---|
| a deployment still red, after a merge that succeeded | `tracker.statuses.deploying` |
| a refused merge, before any deployment | `tracker.statuses.review` |
| a surviving worktree or branch, after the close | `tracker.statuses.in_testing`; `merge <pr>` removes them once their cause is fixed |

If the harness cannot resume a session, follow *Dispatch*.

Never dispatch a new agent to answer a gate.
The questions and the answers live only in the session that asked.

A stop never kills a phase already running.

- Let it finish, and record its report in the run file.
- Dispatch nothing new: not the next phase of its story, and not the merge of a
  pull request it stages.

## After `run.end`

Once `run.end` is logged and the sprint folder is published, run
`bir-retro-sprint` for the finished sprint:

1. Read `~/.bir/kit/skills/bir-retro-sprint/SKILL.md`.
2. Follow it with `<sprint-id>` as its argument, to its *Done when*.
3. Put its report in this run's report (*Report*).

A retro that stops and asks does not reopen the run.
Say why it stopped in the report.

## Report

One table, with these columns:

- story, lane, title, PR, status, last phase, outcome;
- the verdicts: where it was verified, and the count of each, or why it was not
  verified;
- the unticked QA items left, with the plan's **QA:** link.

Then:

- the merge queue and the verify queue left over;
- each failed verification: the failed criteria, the tester's comment, and
  `bir-investigate <the failure>`;
- each story held back by one, with the command that blocks it on the bug once
  the bug is filed: `gh issue edit <dependent> --add-blocked-by <bug>`;
- each dependent of a failed story that carried on;
- the epics, with their child progress;
- the stories skipped, deferred or dropped, and why (a dependent names the story
  it was dropped with);
- the leftover work;
- the sprint folder, and its published URL on the `bir` branch (or why the
  publish failed);
- the command to resume (`bir-ship-sprint --resume <sprint-id>`), or, once
  `run.end` is logged, the retro's report (*After `run.end`*).

Do not repeat the agents' tool output.

## Stop and ask

- the profile is missing, or its `platform` is not GitHub;
- a phase agent hits the harness's nesting limit;
- the board cannot be resolved to exactly one project;
- the queue has a cycle;
- a queued story's plan is missing, or its components cannot be read from it;
- a gate needs the user's answer, its timer cannot take it (*Unattended gates*),
  and no lane or merge can go on without it;
- a deployer is blocked;
- a report and the board disagree;
- a phase agent is blocked by the GitHub rate limit after its one wait (GHB-3);
- an agent session cannot be resumed, except a re-run's gated phase
  (*Dispatch*).

## Done when

One of these holds.

**The run finished:**

- every queued story is `tracker.statuses.in_testing`,
  `tracker.statuses.done`, dropped or skipped, with its reason in the run file;
- the merge queue is empty;
- the verify queue is empty, and no tester is running;
- `run.end` is logged;
- the sprint folder is published, or the report says why its publish failed;
- the `bir-retro-sprint` procedure ran, or its report says why it stopped.

**The run stopped** on a gate or a block. The run file names:

- the state of every lane;
- every gated phase;
- the merge queue and the verify queue;
- the exact resume point.
