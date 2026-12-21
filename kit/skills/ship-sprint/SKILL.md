---
name: ship-sprint
description: Use when asked to ship a whole sprint — every story in Ready, several lanes in parallel with merges serialized — e.g. "ship the sprint", "ship all ready stories", "run the sprint", "ship-sprint". Not for one story (use `story`'s `ship`).
---

# Ship sprint

You ship the stories in `tracker.statuses.ready` in up to `sprint.lanes` parallel lanes (four when the profile has no
such value). A lane is one story going from `ready` to an approved pull request: you run the `story` skill's
`ship <id> --to-review` chain for it yourself, dispatching its developer and reviewer one phase at a time (and, on a plan gate, the analyst's `revise`). You merge
the approved pull requests one at a time, each through a deployer. You compute the queue, fill the lanes under the
resource locks, dispatch the phase agents, route their reports, relay gates and record progress. You never code,
review, merge, push or edit the board yourself — the one push that is yours is the sprint record, and only through
`record.py` (*Run file*).

There is one level of orchestration: you dispatch every phase agent directly, and each may dispatch its own helpers
(the developer's implementation agents, the analyst's designer). The nesting is the same as the `story` skill's.

**Arguments:** `$ARGUMENTS` is an optional list of story ids, e.g. `ship-sprint 360 375`. Without it, every story in
Ready. An id that is not in Ready is not added — except on a re-run, which queues again, whatever their status, the
stories its run file names as running, gated, staged or dropped, each resumed from the start-point table (*Run file*).

**Read first:** the repository's agent instructions (`AGENTS.md`), the project profile
(`.agents/project-profile.yaml`, each `${NAME}` in it read from the environment), including the reference documents it lists under `references` (resolved as `~/.bir/kit/references/README.md` says) — notably the GitHub API
budget (`GHB-*`) and the harnesses — and the `story` skill (`~/.bir/kit/skills/story/SKILL.md`): its *Dispatch*, its *Ship*
start-point table and its routing are this skill's, except where *Dispatch* below says otherwise. Their rules win. The
profile supplies `tracker.project`, `tracker.statuses.*`, `repository.story_ref`, `repository.default_branch`,
`components` and, optionally, `locks` (none when absent),
`agent_models` (no model passed when absent), `sprint.lanes` (four when absent), `sprint.watchdog` (15 when absent)
and `sprint.gate_timeout` (30 when absent). If the profile is missing or its `platform` is not `github`,
stop and ask.

## Preconditions

- The harness must allow a subagent to dispatch its own: the phase agents' helpers are one level below them, as under
  the `story` skill (`~/.bir/kit/references/harnesses.md`, *Nesting*). A phase agent that reports the nesting limit is a
  blocked run: report the harness setting it names and stop.
- The harness must run subagents in the background: up to `sprint.lanes` phase agents, one agent in the merge slot (the deployer, or with `demo.auto` the presenter
  before it), an `analyst revise` per plan-gated story and the gated phases resumed while every lane is full. They are the run's only background dispatches (besides the wake-up alarm and the gates' timers): each phase agent dispatches its own helpers in the foreground, so it cannot end
  its turn with a helper still running. When the harness cannot run them in the background, run one lane and say so
  in the report; when it can run fewer at once, run as many as it can and say so.
- Never guess a story, a blocker or a pull request. When a value is ambiguous, stop and ask.

## Snapshot

Before the first board read, check `bash ~/.bir/kit/scripts/gh-board.sh rate`; below 500 GraphQL points left, wait for the
reset (GHB-4). Then take the board snapshot once — the board is GraphQL (Projects v2 has no REST API) and every agent
of the run reuses it (GHB-1). Resolve it from the profile, not from a story: a run without arguments has no story to
start from.

```bash
CACHE=$(bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project>)   # writes the cache, prints its path
jq -r --arg status "<tracker.statuses.ready>" \
  '.items[] | select(.content.type=="Issue" and .status==$status) | "\(.content.number)\t\(.title)"' "$CACHE"
```

The script stops when no project, or several, match that title (it tries `--owner @me` once). It is the only board
reader — never run `gh project list`, `item-list` or `field-list` here or in a dispatched agent.

Read the Ready items — on a re-run, with the stories the run file names (*Arguments*), whatever their status — then
enrich each with one GraphQL call — the snapshot returns neither dependencies, hierarchy
nor the Priority field. On a rate-limit error make one wait and one retry, never a loop (GHB-3):

```bash
gh api graphql -f query='
query($owner:String!, $repo:String!, $n:Int!) {
  repository(owner:$owner, name:$repo) {
    issue(number:$n) {
      number title state
      parent { number state }
      subIssues(first:100) { totalCount nodes { number state } }
      blockedBy(first:50) { totalCount nodes { number title state } }
      projectItems(first:10) {
        nodes { fieldValues(first:50) { nodes {
          ... on ProjectV2ItemFieldSingleSelectValue {
            name
            field { ... on ProjectV2SingleSelectField { name } }
          }
        } } }
      }
    }
  }
}' -f owner=<repository owner> -f repo=<repository name> -F n=<id>
```

`<repository owner>` and `<repository name>` come from `gh repo view --json nameWithOwner`; they are not the project
owner when the board belongs to a user and the repository to an organization. Priority is the value whose
`field.name` is `Priority`. A page that fills `subIssues(first:100)` or `blockedBy(first:50)` is a stop and ask, never
a silently truncated queue.

## Queue

Build the queue once, at the start, in this order — a story joins it later only when the user adds it (*Adding a
story to a running sprint*):

1. **Keep the explicit ids**, when given: intersect them with the Ready items. A story that is not Ready is not added, but on a re-run (*Arguments*).
2. **Drop a story already shipped.** `tracker.statuses.in_testing` or `tracker.statuses.done` — before the epic check:
   a shipped story's open sub-issue is a QA bug filed under it, not a child story.
3. **Drop an epic.** An item with at least one open sub-issue is a parent: never queued. Report it as
   `#<id> — <closed>/<total> children closed`. Its own status is irrelevant: a child ships while its parent is in
   `tracker.statuses.backlog`.
4. **Check the blockers.** Every `blockedBy` node must be closed (the deployer closes a story when it ships, at
   `tracker.statuses.in_testing`; its pending manual QA does not gate a dependent). A blocker in the queue is ordered before
   its dependent. A blocker that is neither closed nor in the queue drops the story, with its waiting dependents (*A blocked
   story is dropped*, below), before the first dispatch; the run file records `blocked by #<blocker>` and the
   `ship <blocker>` command to run first.
5. **Sort** topologically on `blockedBy`; a cycle stops the run.
6. **Break ties** by Priority (`P0`, `P1`, `P2`, unset), then issue number ascending.
7. **Explicit ids order the result**, when given: the order you were given wins among the selected stories, except
   where `blockedBy` constrains them. It never bypasses a blocker and never adds a story that is not Ready.

Hierarchy says "child before parent", never "sibling 1 before sibling 2". Dependencies come only from `blockedBy`;
prose such as "Part of #294" or "after #297" is ignored.

### Adding a story to a running sprint

The queue grows only when the user tells this session to add a story (`add #793`, "also ship 793"). A story reaching
Ready on the board while the run goes on is not picked up: say so if the user asks why it is not running. An added
story goes through the queue's own steps, never a shortcut:

1. Already in the run (queued, in a lane, staged, shipped or dropped) → say where it stands; nothing changes. A story
   dropped in this run joins again only on a re-run.
2. Re-read its status from the snapshot (`gh-board.sh status <id>`, one `snapshot --refresh` when it is missing) and
   enrich it with the *Snapshot* GraphQL call. Then the queue's steps 1 to 4: not in `tracker.statuses.ready`, already shipped, an
   epic, or a blocker neither closed nor in the run → not added; tell the user why and the command
   that fixes it (`groom <id>`, `ship <blocker>`), and log `story.skipped`.
3. Read its plan components (*Plan components*); a plan that cannot be read is a stop and ask for this story alone.
4. Place it among the stories still waiting — never ahead of one in a lane or staged: after every blocker it has in
   the run, then by Priority and issue number among the waiting stories (steps 5 and 6). A cycle with a queued story
   is not added: say which.
5. Log `story.queued` with `reason=added`, its `position` and `components`, then add its row to the run file, the
   `Reason in the queue` column starting `added mid-run`, and publish the run file. The event and the row always come
   together: a row without its `story.queued` is a story no lane will ever take.
6. Fill a free lane at once (*Lanes and resource locks*); otherwise it waits its turn like any queued story.

A story the user adds after `run.end` is a new run.

### Plan components

Read each queued story's plan where its `**Plan:**` line points, not from the checkout: the link is
`…/blob/<branch>/<path>` — the `bir` branch, or the retired design branch for an older plan. Fetch each branch once
(`git fetch origin <branch>`), then `git show origin/<branch>:<path>`. Collect its paths as the `story` skill's
*Plan drift* defines them — *File Structure*, and what *Global Constraints* reads or relies on, never a path named only
to stay unchanged — and map each to the profile's `components` by `path`. Its **touched
components** are the developer's (§2): the components those paths fall in — every component when a path is outside
all of them, such as a root build file or `.github/workflows/` — plus every component that depends on one
(`components[].depends_on`, transitively), because their verification runs too. A story whose plan is missing, or whose paths cannot be read there, is a stop and ask — never guess them from the
title. The touched components are the *Components* column of the run file and the input of the resource locks.

## Lanes and resource locks

- **Up to `sprint.lanes` lanes at once** (four when the profile has no value). A lane holds one story and runs one
  phase agent at a time. Fill them from the queue: for each free lane, take the earliest story still waiting whose
  blockers are closed and whose locks are all free, and count its locks as held. When a story's lock is held, leave it
  waiting and try the next one — a held lock never idles a lane, and a story never starts ahead of an earlier one that
  could have started. An open blocker that is still in the queue is a wait; one dropped in this run drops the story
  too (*A blocked story is dropped* below); any other open blocker drops it the same way.
- **The story locks.** A story takes the `components[].locks` of every touched component, and each lock — named in
  the profile's `locks`, with the reason two stories cannot share it — admits one story at a time. Two stories run
  together only when they share no lock; a story that takes no lock runs beside anything. A library change takes the
  locks of every component that depends on it, since their suites run. Two stories may share any other component:
  their merges are serial, so an overlap surfaces as a merge conflict in the second one. The deployer resolves it when
  every conflicted file is mechanical (at most `deployment.conflict_passes` times, 2 by default) and sends the PR back to review, or hands it to that story's
  author.
- **One merge at a time.** A staged pull request is merged by a deployer, dispatched only when no other deployer is
  running. The merge is not a lane and does not count against the lane cap; it builds nothing locally — the deployer
  only merges, watches CI and restarts a failed run (up to `deployment.restarts` times). The lanes keep running while a merge does. Merges
  go in approval order: a story is dispatched only once its blockers are closed, so its branch already carries them
  and approval order never inverts the queue.
- **A lane stays busy from its first phase to its last**: a developer report routed to the reviewer, or a reviewer
  handoff routed to the developer, dispatches the next phase in the same lane at once, under the locks it already
  holds. **A lane is free again when its story is staged or dropped**, and both release their locks. A gated phase is
  paused, occupies no lane and **gives back its story's locks** while it waits: it runs nothing, and a lock it held
  would idle every story that needs it. When its answer comes back, it takes its locks again — waiting, like a first
  phase, while another story holds one — and resumes even when every lane is full: it is short, and its questions live
  only in its session. Its story takes the next free lane for the phases after it.
- **The demo before the merge**, with `demo.auto` in the profile: the merge slot first dispatches `presenter demo
  <id>` on the queue head's pull request — unless the story already has a presenter comment for that head (the `story`
  skill's *The demo before testing*) — then its deployer, **whatever the presenter reported**. The presenter runs the
  app on this machine, and the slot runs one agent at a time, so two demos never share the app's ports. A
  presenter's `blocked` or `gate` is recorded in the run file and the report, never relayed and never waited on: the
  deployer is dispatched next.
- **The merge slot is free when its deployer reports** `done`, `handoff` or `blocked`. A gated deployer keeps the slot
  until it is resumed and reports again: no other deployer starts meanwhile; the reports table says
  what to dispatch next.
- **A lane's gate does not stop the other lanes**, and the merge slot does not gate the lanes.
- **A blocked story is dropped, not the run.** A phase agent's `blocked` in a lane drops its story: record the reason
  and the command that unblocks it, free the lane and its locks, and fill the lane from the queue. Every story still
  waiting whose `blockedBy` reaches the dropped one, directly or through another dropped story, is dropped with it and
  recorded as `blocked by #<id> (dropped)`. The other lanes and the merge slot carry on; the run ends when
  the queue is empty. Only a cause every lane shares stops the run (*Reports*): the harness's nesting limit, the GitHub
  rate limit after its one wait (GHB-3), or a blocked deployer.

## Run file

A sprint has one folder, `.bir/sprints/YYYY-MM-DD-<slug>/` (its id: the date the run starts and a short lower-case
slug), holding the run file `run.md`, written before the first dispatch, and the events log `events.log` (*Events
log*). Its retro adds `retro.md` and `metrics.json` beside them later (`retro-sprint`). The folder is the working copy: `bir init` ignores `.bir/` on the
code's branches, so it is never committed with the code and never left untracked.

The sprint record lives on the repository's `bir` branch — an orphan branch, never merged and never rewritten, that
holds bir's records — at the same path, `.bir/sprints/<id>/`. Publish the folder there, never with `git push`:

```bash
python3 ~/.bir/kit/scripts/record.py publish --path .bir/sprints/<id> --repo <owner>/<repo> \
  --message "sprint: <id>" --trailer "<trailer>"
```

`<trailer>` is the trailer paragraph `~/.bir/kit/references/harnesses.md` defines for a commit, naming the session's
agent, never the skill. Each publish adds one commit: the folder as it stands, the other sprints untouched. Publish
after `run.start`, before every stop — waiting on a gate, a block, a stop and ask — and after `run.end`. A publish that
fails (no access, a `bir` branch bir did not write) is a line in the report, never a stop: the local folder still
holds everything, and the next checkpoint publishes it again.

```markdown
# Sprint <date>

Resume: lane A #<id> (<agent>, session <id>); lane B …; gated: #<id> (<agent>, session <id>); merges: <pr>, <pr>; dropped: #<id> (<reason>), #<id> (blocked by #<id>)
Lanes: <n> of <cap> — merges: 1 at a time

| # | Lane | Title | Parent | Components | Reason in the queue |
|---|---|---|---|---|---|
| <id> | A | … | #<parent> | server, dto | P0, no blocker |

## Merge queue

| PR | Story | Staged at |
|---|---|---|

## Progress

| # | Status | PR | Phase | Outcome | QA left | Notes |
|---|---|---|---|---|---|---|
```

Update it after each report **and before stopping on a gate or a block**, including the `Resume:` line: every running
or gated phase — its story, agent and session id, one clause each — the merge queue in order, and every dropped story
with its reason. A re-run reads it first and logs `run.resume`. When the folder is missing on this machine — a sprint stopped
elsewhere — fetch it from the `bir` branch first (`record.py list --path .bir/sprints --repo <owner>/<repo>` names the
published sprints, `record.py fetch --path .bir/sprints/<id> --repo <owner>/<repo>` restores one; it never overwrites
a local folder). Then: skip the stories already shipped, queue the dropped ones again like any
other (the start-point table resumes each where it stopped, or skips it while its cause stands), finish or drop the
merge queue, re-check the blockers and the resource locks, and continue each story from the `story` skill's *Ship* start-point table, which rebuilds the phase from git, the pull
request and the board — the session ids only serve to resume a gate. A queue head left blocked — a deployment still
red after its restarts, a refused merge — is merged again by a deployer once its cause is fixed. Without a folder, local or
published, start from a fresh snapshot.

## Events log

In the sprint folder, beside the run file, keep the events log, `.bir/sprints/<id>/events.log`: one line per
event, so that a retro can tell how long each story took and where the time went (the agents' work, your gates, a
held lock, the merge queue). Write every line with the script, never by hand or with an editor:

```bash
bash ~/.bir/kit/scripts/sprint-log.sh .bir/sprints/<id> <event> <#id|-> [key=value ...]
```

It appends one line per event: the UTC time, which it stamps itself, then every field as `key="value"` — the event,
the story (absent for a run-level event) and the keys you pass:

```
2026-12-19T10:58:21Z event="phase.start" story="42" lane="A" agent="reviewer" session="s-3c4d" phase="review" round="1"
```

Every value is quoted, and the script escapes what would break it: a `"` as `\"`, a `\` as `\\`, a line break or a
tab as `\n`, `\r`, `\t`. Pass the raw value; never escape or quote it yourself.

- **Only append.** Never edit, reorder or delete a line, and never rewrite the file on a re-run: a re-run appends to
  it. The run file is where things stand; the log is how they got there.
- **Log before you act.** Write the line, then dispatch, ask or stop: a run that stops right after leaves the line
  behind. A report is logged the moment you read it, before you route it.
- **Only the events below, only their keys** (and `resume=yes`, below). Keep a value to one short clause; the full text stays in the report
  and the run file. `session` is the session id you keep for the phase; `-` stands for no story.

| Event | Story | When | Keys |
|---|---|---|---|
| `run.start` | `-` | the run file is written, before the first dispatch | `lanes`, `cap`, `queued` |
| `run.resume` | `-` | a re-run has read the run file | `running`, `gated`, `merges` (counts) |
| `run.wakeup` | `-` | a wake-up found a phase past its deadline that finished without a report, or is stuck (not on a quiet sweep) | `recovered`, `stuck` (the story ids) |
| `run.stop` | `-` | before stopping on a block every lane shares, a disagreement or a stop and ask | `reason` |
| `run.end` | `-` | *Done when* is met | `shipped`, `dropped`, `skipped`, `left` (counts) |
| `story.queued` | `#id` | the queue is built, one per queued story, in queue order; or the user adds a story to the running sprint (`reason=added`) | `position`, `reason`, `components` |
| `story.skipped` | `#id` | an epic, a story already shipped, or a start point that stops | `reason` |
| `story.wait` | `#id` | the first time a free lane passes the story over, per cause | `on` (`lock:<name>` or `#<blocker>`) |
| `lane.assign` | `#id` | the story takes a lane — first, or again after a gate — and its locks | `lane`, `locks` |
| `lane.free` | `#id` | the story gives its lane back, and its locks: staged, dropped or gated | `lane`, `reason` (`staged`, `dropped`, `gated`) |
| `phase.start` | `#id` | before each dispatch or resume of a phase agent | `agent`, `session`, `phase`, `lane`, `round` (a review), `pr` |
| `phase.end` | `#id` | its report is read | `agent`, `session`, `outcome`, `gate`, `approval`, `next`, `pr`, `findings` (the report's `FINDINGS`) |
| `phase.note` | `#id` | right after its `phase.end`, one per `FRICTION` or `OFF_PLAN` entry of the report (none when it is `-`) | `agent`, `session`, `kind` (a `FRICTION` entry's kind, `off-plan` for an `OFF_PLAN` one), `text` (a `FRICTION` entry after its kind, an `OFF_PLAN` entry whole) |
| `plan.drift` | `#id` | *Plan drift* found commits on the plan's paths since its base, before the revise or, when every commit was expected, the developer | `base`, `commits` (count), `expected` (the count from a `**Builds on:**` blocker merged on its plan), `revise` (`yes`, or `no` when every commit was expected), `paths` (the paths they touched) |
| `gate.open` | `#id` | before you show a gate's `NOTES` | `agent`, `session`, `type` (the report's `GATE`) |
| `gate.answer` | `#id` | the answer goes back to the session, or the plan defect to the analyst | `decision` (`answered`, `revise`, `approved`, `drop`, or `assumed`: the timer took the recommendations) |
| `merge.staged` | `#id` | the pull request joins the merge queue | `pr`, `position` |
| `merge.handoff` | `#id` | a deployer hands the pull request back: a conflict, or a head no review approved | `pr`, `kind` (`mechanical`, `semantic` or `unapproved`), `next` |
| `story.shipped` | `#id` | the deployer's `done` with the story in `tracker.statuses.in_testing` | `pr`, `qa_left` (the unticked QA items) |
| `story.dropped` | `#id` | the story is dropped: blocked itself, or waiting on a dropped story | `reason`, `blocked_by`, `unblock` (the command) |

A `phase.start` that resumes a session — after a gate's answer, a plan revision or a wake-up — carries `resume=yes`.
The deployer's phase is `merge`; the analyst's is `revise`; the presenter's is `demo`.

## Dispatch

Dispatch each phase agent as the `story` skill's *Dispatch* says — the agent ID, never a generic agent; the prompt
with the repository path and the `Harness:` and `Model:` lines; the model from `agent_models` where the harness takes
one — with two differences: **you dispatch in the background**, which that skill reserves for this one, and **a session
the harness cannot resume is a stop and ask**, never that skill's re-dispatch with the answers so far. Keep each
session id and read only the agent's final report (`~/.bir/kit/agent-report.md`), never its tool transcript. Read the
whole report: `NOTES` carries the questions, one per line, `PROTOTYPE` the prototype paths, and `FRICTION`,
`OFF_PLAN` and `FINDINGS` what you log for the retro (*Reports*), never what you route on. You never poll for a report; a
report that still names a running child is a parked phase, not a completion: resume that session, and never record
it or free its locks.

- **A story's first phase** comes from the `story` skill's *Ship* start-point table, read once per story when its lane
  starts. A start at the deployer (an approved head, or a merge already done) is a staged story: add it to the merge
  queue without dispatching anyone in the lane. A start that stops (Backlog, a `Final` review, a status the pull
  request contradicts) skips the story and records why.
- **A lane's next phase** follows that skill's routing: developer `NEXT: review <pr>` → reviewer; reviewer
  `NEXT: implement <id>` → developer; reviewer `NEXT: merge <pr>` → staged, never a deployer from the lane.
- **A merge** is `deployer <pr-number>` — with `demo.auto`, after `presenter demo <id>` (*The demo before the
  merge*) — only when no other agent holds the merge slot.
- **QA is the user's**, by hand, after the run or while it goes on (the `story` skill's *Your QA*): no agent is
  dispatched for it. A story the deployer moved to `tracker.statuses.in_testing` is shipped for the run; its dependents
  keep shipping, and a QA failure is a bug the user files. A run file written before QA became manual may still carry a
  `qa:` resume clause, a QA queue or a `QA` column: ignore them.

## Wake-up

A background completion is a notification, and a lost one must cost latency, never silence. Each phase in flight has
its own **deadline**, and one alarm wakes you at the earliest of them — so a lane whose report was lost is caught on
its own clock, however busy the other lanes are.

- **A deadline per phase.** When you dispatch or resume a phase (its `phase.start`), set its deadline to now plus
  `sprint.watchdog` minutes (15 when absent). A sign of its progress (below) moves that phase's deadline to now plus
  `sprint.watchdog`; nothing else moves it, and another lane's report never does. Its report ends it. Keep the
  deadlines in the session, not in the run file: a re-run rebuilds each phase from the start-point table and sets
  fresh ones.
- **One alarm, at the earliest deadline.** The alarm is the harness's background shell
  (`~/.bir/kit/references/harnesses.md`) running a `sleep` until the earliest deadline (at least one minute) and
  nothing else, numbered in its command (`sleep 840 # alarm 7`). Start one before the first dispatch, and again after
  every wake-up. Never stop an older alarm: when one finishes that is not the newest, it does nothing. None once the
  run is finished.
- **Every wake-up sweeps every lane.** A wake-up is the alarm's finish, or any report or answer that wakes you. Re-read
  the run file and the board, then look at each phase whose deadline has passed — not only the one that woke you:
  - **Finished without a report** (the harness says it ended, and no report came): its notification was lost. Resume
    it: log `run.wakeup`, then its `phase.start` with `resume=yes`.
  - **Alive**, and not stuck (next) — the harness says it is running, or a sign of progress came since its last deadline: move its
    deadline. Never resume a live session: two sessions on one branch is a conflict, not a recovery.
  - **Alive but silent for two deadlines in a row** — still running, and no sign of progress over both: it is stuck (a
    permission prompt, a hung command), and resuming will not free it. Show it to the user, labelled with the story
    and the agent, with a notification where the harness has one, log `run.wakeup` with it under `stuck`, and move its
    deadline; never resume it or free its locks.
  - **Unknown** — the harness cannot say: a sign of progress is alive and progressing; none for two deadlines in a
    row is finished without a report (resume it, as above); none for one, move its deadline.

  Then show every gate still open again, labelled, with its notification (a question shown once can be lost), start a
  timer for an open gate that has none (*Unattended gates*), and start the next alarm.
- **Signs of progress** are read locally, never from the GitHub API (`GHB-*`): a new commit on the story's branch, or
  a file changed in its worktree, since the phase's last deadline. The harness's own status of the session, where it
  has one (`~/.bir/kit/references/harnesses.md`, *Liveness*), says whether it is running; the signs say whether it
  moves.

A phase's own report ends its wait the moment it arrives; the deadlines only cover the case where none does.

## Unattended gates

A gate waits for the user only so long. When it opens: log `gate.open`, show its `NOTES` labelled with the story id
and the agent, send a notification where the harness has one (`~/.bir/kit/references/harnesses.md`, *Notification*:
`<story> gated (<agent>, <GATE>): <first question>`), publish the run file, and start the gate's timer — a background
shell running a `sleep` of `sprint.gate_timeout` minutes and nothing else, one per open gate. `0` keeps a gate open
until the user answers, as before.

The user's answer first: it goes to the session, as any gate's (*Reports*), and the timer's finish later does
nothing. A timer that finishes on a gate still open takes the agent's recommendations:

- `GATE: question` — every line ends `→ recommended: …`, or is an acceptance-criteria change: resume the session with
  `Unattended: no answer within <n> minutes. Take your recommendations as assumed answers and record them
  (agent-report.md, An assumed answer):` and the lines, verbatim. A line that ends `→ wait: …`, or carries no
  recommendation, keeps the whole gate open for the user: say so in the run file and the report.
- `GATE: prototype` — resume with `Unattended: no answer within <n> minutes. The prototype you showed is approved as an
  assumed answer: record it.`
- `GATE: plan` — take its yes: dispatch the `analyst revise <id>` the row says. The revision gates on its own when it
  changes a criterion, and that gate has its own timer.
- `GATE: approval` never times out: it is the product owner's.

Log `gate.answer` with `decision=assumed` before the resume. An answer the user sends after that is no longer the
gate's: tell them the gate was taken, and that a different answer is a `revise <id>` or, once the story is in testing,
a bug. Every assumed answer reaches the story's `## QA` checklist as an `Assumed — …` item, which the user confirms at
QA like any other.

## Before each dispatch

- A story's first phase: re-read its status from the snapshot (`bash ~/.bir/kit/scripts/gh-board.sh status <id>`, one
  `snapshot <tracker.project> --refresh` when it is missing — an agent clears the cache after a board write, GHB-5);
  already shipped (`tracker.statuses.in_testing` or `tracker.statuses.done`) → skip it and update the run file.
- Re-read its `blockedBy`; a blocker still open is a wait when it is in the queue (skip the story and try the next
  one), drops the story when it was dropped in this run, and drops it the same way when it is neither closed nor in the
  queue, recording the blocker's id, its state and `ship <blocker>`.
- An item that gained open sub-issues since the snapshot → skip it and report it as an epic.
- A story's first phase at the developer: run the `story` skill's *Plan drift* against the default branch as it is
  now — its blockers merged since the queue was built. Its expected commits are judged from this run's events log:
  a blocker that shipped in this run merged on its plan when its developer's `phase.note` lines of `kind=off-plan`
  name no step of its plan whose files those commits touched; pass the ones that do, as
  `#<blocker> merged off its plan:`.
  Drift logs `plan.drift`; when every commit was expected, dispatch the developer, with no revise. Otherwise it
  dispatches `analyst revise <id>`
  with the defect in the story's lane, under its locks (`phase=revise`); its `done` dispatches the developer in the
  same lane, its `GATE: question` is any gate, and its `NEXT: plan unchanged` drops the story as blocked, with
  `revise <id>` as the command that unblocks it. A story whose plan changed re-reads its touched components (*Plan
  components*): a lock it now needs and does not hold sends it back to the queue, its lane freed.
- A story's first phase: re-read every other in-flight story's paths — running or gated — and check that the locks
  this story needs are still free.
- A board write, by a dispatched agent, is one `bash ~/.bir/kit/scripts/gh-board.sh set-status`, which clears the
  snapshot itself, never a retry loop across lanes (GHB-3, GHB-6).

## Reports

Each row is a phase agent's report (`~/.bir/kit/agent-report.md`); the agent is the one you dispatched for that session.
Log its `phase.end` before you act on the row, and a `phase.note` per `FRICTION` and `OFF_PLAN` entry, then the events the row causes (*Events log*): a gate's `gate.open`
(and `lane.free` for a phase in a lane), a staged story's `merge.staged` and `lane.free`, a deployer's `story.shipped`
or `merge.handoff`, a drop's `story.dropped`, a stop's `run.stop`.

| Report | You |
|---|---|
| developer `OUTCOME: done`, `NEXT: review <pr>` | record the PR, dispatch the reviewer for it in the same lane |
| reviewer `OUTCOME: handoff`, `NEXT: implement <id>` | record the round, dispatch the developer for the story in the same lane |
| reviewer `OUTCOME: done`, `APPROVAL: yes`, `NEXT: merge <pr>`, `STATUS` is `tracker.statuses.review` | the story is staged: record it, add the PR to the merge queue, free the lane and its locks, dispatch the next story — and the merge when the slot is free |
| reviewer `OUTCOME: blocked`, `APPROVAL: no` on a `Final` review | record the findings and drop the story (*A blocked story is dropped*): the `review.rounds` rounds are spent and the user fixes them, then reruns `review <pr>`; the other lanes carry on |
| presenter, any report, in the merge slot | record its comment URL, or its reason or questions, in the run file; dispatch the deployer for the same pull request |
| deployer `OUTCOME: done`, `NEXT: none`, `STATUS` is `tracker.statuses.in_testing`, the story's worktree and local branch removed | record it, drop it from the merge queue, record the unticked QA items left in its checklist (the `story` skill's *Your QA*), then the next merge or story |
| deployer `OUTCOME: handoff`, `NEXT: review <pr>` — a mechanical conflict resolved (a new head), or a head no review approved | record it, drop the PR from the merge queue; when the story's locks are free, give it a lane and dispatch the reviewer: the new head needs a review before it merges |
| deployer `OUTCOME: handoff`, `NEXT: implement <id>` — a semantic conflict or the exhausted cap, nothing pushed | record it, drop the PR from the merge queue; when the story's locks are free, give it a lane and dispatch the developer: its next report routes to the reviewer as above |
| developer or reviewer `OUTCOME: gate`, `GATE: plan` | show `NOTES` labelled with the story id and the agent; on the user's yes, dispatch `analyst revise <id>` with the defect, in the background and in no lane (the story gives up its lane and its locks, as any gated phase); on its `done` with `NEXT: plan unchanged` (the user refused its acceptance-criteria change), drop the story as on a no; on any other `done`, resume the gated session with `The plan is revised: re-read it where the story's Plan line points, then carry on`; on a no, record it and drop the story, as a blocked phase |
| analyst `OUTCOME: done` on a drift `revise` (*Before each dispatch*) | the plan is current: re-read its touched components, then dispatch the developer in the same lane; `NEXT: plan unchanged` drops the story as blocked, with `revise <id>` to unblock it |
| analyst `OUTCOME: gate`, `GATE: question` on a `revise` (an acceptance-criteria change, or a term the glossary lacks) | as any gate: label it, wait for the answer, resume that session |
| any agent `OUTCOME: gate` | show `NOTES` labelled with the story id and the agent — several phases can gate at once, so label each — and start its timer (*Unattended gates*); send the user's answer, or the timer's assumed one, to that session, and wait again |
| a developer, reviewer or analyst `OUTCOME: blocked` | record the reason and drop the story with its waiting dependents (*A blocked story is dropped*), then fill the freed lane; when the reason is an unmerged story prerequisite, name the exact `gh issue edit <story> --add-blocked-by <blocker>` command and record it in the run file. When the reason is the harness's nesting limit or the GitHub rate limit after its one wait (GHB-3), every lane would hit it: stop the run instead |
| deployer `OUTCOME: blocked` — a deployment still red after its restarts, a refused merge, a surviving worktree or branch | record the reason, stop the run: every later merge would land on the same default branch, or through the same refusal; a story whose merge succeeded stays in `tracker.statuses.deploying` (a refused merge, before any deployment, leaves it in `tracker.statuses.review`; a surviving worktree or branch, after the close, leaves it in `tracker.statuses.in_testing`, and `merge <pr>` removes them once their cause is fixed) |
| a report whose `STATUS` and the board disagree, or a `NEXT` the row of its agent does not route | stop: never guess |
| missing, unreadable, no contract block, or a report that still names a running child | resume the agent's session, or stop; never guess |

If the harness cannot resume a session, stop and ask (*Dispatch*). Never dispatch a new agent to answer a gate: the questions and
the answers live only in the session that asked.

A stop never kills a phase already running: let it finish, record its report in the run file, and dispatch nothing
new — not even the next phase of its story, nor the merge of a pull request it stages.

## Report

One table — story, lane, title, PR, status, last phase, outcome, the unticked QA items left (with the plan's **QA:**
link) — then the merge queue left over, the epics with their
child progress, the stories skipped, deferred or dropped and why (a dependent naming the story it was dropped with),
the leftover work, the sprint folder and its published URL on the `bir` branch (or why the publish failed), and the
command to resume — or, once `run.end` is logged, `retro-sprint <id>` for its retro. Do not repeat the agents' tool output.

## Stop and ask

- the profile is missing or its `platform` is not GitHub;
- a phase agent hits the harness's nesting limit;
- the board cannot be resolved to exactly one project;
- the queue has a cycle;
- a queued story's plan is missing, or its components cannot be read from it;
- a gate needs the user's answer and its timer cannot take it (*Unattended gates*), a deployer is blocked, or a
  report and the board disagree;
- a phase agent is blocked by the GitHub rate limit after its one wait (GHB-3);
- an agent session cannot be resumed.

## Done when

Every queued story is `tracker.statuses.in_testing` or dropped with its reason in the run file, the merge queue is
empty, `run.end` is logged and the sprint folder published (or the report says why its publish failed), or the run stopped on a gate or a
block with the run file naming the state of every lane, every gated phase, the merge queue and the exact resume point.
