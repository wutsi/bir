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
review, merge, push or edit the board yourself.

There is one level of orchestration: you dispatch every phase agent directly, and each may dispatch its own helpers
(the developer's implementation agents, the analyst's designer). The nesting is the same as the `story` skill's.

**Arguments:** `$ARGUMENTS` is an optional list of story ids, e.g. `ship-sprint 360 375`. Without it, every story in
Ready. An id that is not in Ready is not added.

**Read first:** the repository's agent instructions (`AGENTS.md`), the project profile
(`.agents/project-profile.yaml`, each `${NAME}` in it read from the environment), including the reference documents it lists under `references` (resolved as `~/.bir/kit/references/README.md` says) — notably the GitHub API
budget (`GHB-*`) and the harnesses — and the `story` skill (`~/.bir/kit/skills/story/SKILL.md`): its *Dispatch*, its *Ship*
start-point table and its routing are this skill's, except where *Dispatch* below says otherwise. Their rules win. The
profile supplies `tracker.project`, `tracker.statuses.*`, `repository.story_ref`, `repository.default_branch`,
`plans.dir`, `plans.prd_subdir`, `design.branch`, `components`, `locks`, `agent_models` and, optionally,
`sprint.lanes` (four when absent) and `sprint.watchdog`. If the profile is missing or its `platform` is not `github`,
stop and ask.

## Preconditions

- The harness must allow a subagent to dispatch its own: the phase agents' helpers are one level below them, as under
  the `story` skill (`~/.bir/kit/references/harnesses.md`, *Nesting*). A phase agent that reports the nesting limit is a
  blocked run: report the harness setting it names and stop.
- The harness must run subagents in the background: up to `sprint.lanes` phase agents plus one deployer. They are the
  run's only background dispatches: each phase agent dispatches its own helpers in the foreground, so it cannot end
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

Read the Ready items, then enrich each with one GraphQL call — the snapshot returns neither dependencies, hierarchy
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

Build the queue once, in this order:

1. **Keep the explicit ids**, when given: intersect them with the Ready items. A story that is not Ready is not added — except, on a re-run, every story the run file names (its `Resume:` line, progress table or merge queue), whatever its status: a crash leaves stories in `in_progress`, `review` or `deploying`, and the start-point table resumes each.
2. **Drop an epic.** An item with at least one open sub-issue is a parent: never queued. Report it as
   `#<id> — <closed>/<total> children closed`. Its own status is irrelevant: a child ships while its parent is in
   `tracker.statuses.backlog`.
3. **Drop a story already shipped.** `tracker.statuses.in_testing` or `tracker.statuses.done`, unless its worktree or local branch survives its merge (the start-point table sends it to the deployer for the cleanup), or the run file names it in `qa:` or its QA queue and no tester has reported for it (a crash lost the QA: it goes to the QA queue, with no lane).
4. **Check the blockers.** Every `blockedBy` node must be closed (the deployer closes a story when it ships, at
   `tracker.statuses.in_testing`; its pending QA does not gate a dependent). A blocker in the queue is ordered before
   its dependent. A blocker that is neither closed nor in the queue stops the run before the first dispatch, with the
   `ship <blocker>` command to run first.
5. **Sort** topologically on `blockedBy`; a cycle stops the run.
6. **Break ties** by Priority (`P0`, `P1`, `P2`, unset), then issue number ascending.
7. **Explicit ids order the result**, when given: the order you were given wins among the selected stories, except
   where `blockedBy` constrains them. It never bypasses a blocker and never adds a story that is not Ready.

Hierarchy says "child before parent", never "sibling 1 before sibling 2". Dependencies come only from `blockedBy`;
prose such as "Part of #294" or "after #297" is ignored.

### Plan components

Fetch `origin <design.branch>` once, then read each queued story's plan from the design branch, not the checkout:
under `origin/<design.branch>:<plans.dir>/<id>-*.md`, or, when the story's epic cites a PRD, under
`origin/<design.branch>:docs/prd/<NNN>-<slug>/<plans.prd_subdir>/<id>-*.md` (`git ls-tree --name-only
origin/<design.branch> -- <dir>`, then `git show origin/<design.branch>:<path>`). Collect every path it names in
*Global Constraints* and *File Structure* and map it to the profile's `components` by `path`. Its **touched
components** are the developer's (§2): the components those paths fall in — every component when a path is outside
all of them, such as a root build file or `.github/workflows/` — plus every component that depends on one
(`components[].depends_on`, transitively), because their verification runs too. A story whose plan is missing, whose
epic's PRD link does not resolve, or whose paths cannot be read there, is a stop and ask — never guess them from the
title. The touched components are the *Components* column of the run file and the input of the resource locks.

## Lanes and resource locks

- **Up to `sprint.lanes` lanes at once** (four when the profile has no value). A lane holds one story and runs one
  phase agent at a time. A *pending lane* story (handed back by the deployer) takes the next free lane whose locks are free, ahead of the queue (it never blocks the queue while its locks are held, and a resumed run revalidates it against the PR's state: a merged or closed PR leaves the entry). Fill the rest from the queue: for each free lane, take the earliest story still waiting whose
  blockers are closed and whose locks are all free, and count its locks as held. When a story's lock is held, leave it
  waiting and try the next one — a held lock never idles a lane, and a story never starts ahead of an earlier one that
  could have started. An open blocker that is still in the queue is a wait; one dropped in this run drops the story
  too (*A blocked story is dropped* below); any other is the queue stop above.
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
  paused, occupies no lane, and keeps its story's locks while it waits; when its answer comes back, resume it even
  when every lane is full — it is short, and its questions live only in its session — and its story takes the next
  free lane for the phases after it.
- **The merge slot is free when its deployer reports** `done`, `handoff` or `blocked`; a gated deployer keeps it
  until its answer is sent and it reports again, so two merges never run at once. The reports table says what to
  dispatch next.
- **A lane's gate does not stop the other lanes**, and the merge slot does not gate the lanes.
- **A blocked story is dropped, not the run.** A phase agent's `blocked` in a lane drops its story: record the reason
  and the command that unblocks it, free the lane and its locks, and fill the lane from the queue. Every story still
  waiting whose `blockedBy` reaches the dropped one while its issue is still open (a story dropped after its merge, by a deployer's `scope: story` cleanup block, is closed: its dependents stay queued), directly or through another dropped story, is dropped with it and
  recorded as `blocked by #<id> (dropped)`. The other lanes, the merge slot and the QA queue carry on; the run ends when
  the queue is empty. Only a cause every lane shares stops the run (*Reports*): the harness's nesting limit, the GitHub
  rate limit after its one wait (GHB-3), or a deployer blocked by a red default-branch deployment or a refusal every merge would meet.

## Run file

Write `docs/superpowers/sprints/YYYY-MM-DD-<slug>.md` before the first dispatch. Keep the directory out of git: if `.gitignore` and `.git/info/exclude` do not already cover it, add
it to `.git/info/exclude` (local, never committed) before writing. Never commit the run file and never leave it
untracked in the repository.

```markdown
# Sprint <date>

Resume: lane A #<id> (<agent>, session <id>); lane B …; gated: #<id> (<agent>, session <id>); merges: <pr>, <pr>; qa: #<id> (session <id>); qa queue: #<id>, #<id>; pending lane: #<id>; dropped: #<id> (<reason>), #<id> (blocked by #<id>)
Lanes: <n> of <cap> — merges: 1 at a time

| # | Lane | Title | Parent | Components | Reason in the queue |
|---|---|---|---|---|---|
| <id> | A | … | #<parent> | server, dto | P0, no blocker |

## Merge queue

| PR | Story | Staged at |
|---|---|---|

## Progress

| # | Status | PR | Phase | Outcome | QA | Notes |
|---|---|---|---|---|---|---|
```

Update it after each report **and before stopping on a gate or a block**, including the `Resume:` line: every running
or gated phase — its story, agent and session id, one clause each — the merge queue in order, the QA queue in order, every pending-lane story, and every dropped story
with its reason. A re-run reads it first: skip the stories already shipped, queue the dropped ones again like any
other (the start-point table resumes each where it stopped, or skips it while its cause stands), finish or drop the
merge queue, re-check the blockers and the resource locks, and continue each story from the `story` skill's *Ship* start-point table, which rebuilds the phase from git, the pull
request and the board — the session ids only serve to resume a gate. A queue head left blocked by a shared cause — a deployment still
red after its restarts, a refusal every merge would meet — is merged again by a deployer once its cause is fixed; a story dropped for its own block is queued again by the start-point table. Without a file, start
from a fresh snapshot.

## Dispatch

Dispatch each phase agent as the `story` skill's *Dispatch* says — the agent ID, never a generic agent; the prompt
with the repository path and the `Harness:` and `Model:` lines; the model from `agent_models` where the harness takes
one — with one difference: **you dispatch in the background**, which that skill reserves for this one. Keep each
session id and read only the agent's final report (`~/.bir/kit/agent-report.md`), never its tool transcript. Read the
whole report: `NOTES` carries the questions or the prototype paths, one per line. You never poll for a report; a
report that still names a running child is a parked phase, not a completion: resume that session, and never record
it or free its locks.

- **A story's first phase** comes from the `story` skill's *Ship* start-point table, read once per story when its lane
  starts. A start at the deployer (an approved head, or a merge already done) is a staged story: add it to the merge
  queue without dispatching anyone in the lane. A start at the `tester` puts the story in the QA queue, with no lane. A start that stops (Backlog, a `Final` review, a status the pull
  request contradicts) skips the story and records why; a skipped story is dropped for its waiting dependents (*A blocked story is dropped*), which wait for nothing that will not run.
- **A lane's next phase** follows that skill's routing: developer `NEXT: review <pr>` → reviewer; reviewer
  `NEXT: implement <id>` → developer; reviewer `NEXT: merge <pr>` → staged, never a deployer from the lane.
- **A merge** is `deployer <pr-number>`, only when no other deployer is running.
- **A QA run** is `tester <id>`, dispatched in the background as soon as a deployer reports the story in
  `tracker.statuses.in_testing` and the story is QA due (the `story` skill's *QA due*). It is not a lane, not the merge
  slot and holds no lock, but it pushes to `qa.branch` and writes the board for its bug (GHB-6): **one tester at a
  time**, next to the lanes. A story whose QA is due while a tester runs waits in a QA queue, in deployment order. A QA failure never
  stops or holds the sprint: the dependents of a story that fails QA keep shipping, and its bug goes to the user.

## Wake-up

A background completion is a notification, and a lost one must cost latency, never silence. Before the first
dispatch, and again each time an alarm fires, start one alarm: the harness's background shell
(`~/.bir/kit/references/harnesses.md`) running a `sleep` of `sprint.watchdog` minutes (40 when absent) and nothing else.
Its finish is a wake-up — re-read the run file and the board, resume any phase still in flight without a report, then
start the next alarm. One alarm pending at a time, and none once the run is finished. A phase's own report ends its
wait the moment it arrives; the alarm only covers the case where none does.

## Before each dispatch

- A story's first phase: re-read its status from the snapshot (`bash ~/.bir/kit/scripts/gh-board.sh status <id>`, one
  `snapshot <tracker.project> --refresh` when it is missing — an agent clears the cache after a board write, GHB-5);
  already shipped (`tracker.statuses.in_testing` or `tracker.statuses.done`) → skip it and update the run file — unless its merged PR still has its worktree or local branch, when it is staged again for the deployer's cleanup (the `story` start-point table).
- Re-read its `blockedBy`; a blocker still open is a wait when it is in the queue (skip the story and try the next
  one), drops the story when it was dropped in this run, and is a stop otherwise, with the blocker's id, its state and
  `ship <blocker>`.
- An item that gained open sub-issues since the snapshot → skip it and report it as an epic.
- A story's first phase: re-read every other in-flight story's paths — running or gated — and check that the locks
  this story needs are still free.
- A board write is one `item-edit` followed by `bash ~/.bir/kit/scripts/gh-board.sh clear`, never a retry loop across
  lanes (GHB-3, GHB-6).

## Reports

Each row is a phase agent's report (`~/.bir/kit/agent-report.md`); the agent is the one you dispatched for that session.

| Report | You |
|---|---|
| developer `OUTCOME: done`, `NEXT: review <pr>` | record the PR, dispatch the reviewer for it in the same lane |
| reviewer `OUTCOME: handoff`, `NEXT: implement <id>` | record the round, dispatch the developer for the story in the same lane |
| reviewer `OUTCOME: done`, `APPROVAL: yes`, `NEXT: merge <pr>`, `STATUS` is `tracker.statuses.review` | the story is staged: record it, add the PR to the merge queue, free the lane and its locks, dispatch the next story — and the merge when the slot is free |
| reviewer `OUTCOME: blocked`, `APPROVAL: no` on a `Final` review | record the findings and drop the story (*A blocked story is dropped*): the `review.rounds` rounds are spent and the user fixes them, then reruns `review <pr>`; the other lanes carry on |
| deployer `OUTCOME: done`, `NEXT: none`, `STATUS` is `tracker.statuses.in_testing`, the story's worktree and local branch removed | record it, drop it from the merge queue, dispatch the tester when the story is QA due (or record why QA was skipped), then the next merge or story |
| tester `OUTCOME: done` | record the verdict, the report link and any bug from `NOTES`, then dispatch the next tester of the QA queue; nothing else changes: the queue, the lanes and the merge slot carry on |
| tester `OUTCOME: blocked` | record the reason (TEST not serving the change, a missing prerequisite and its install command); dispatch the next tester of the QA queue; the run carries on, and the story's QA is left to the user |
| deployer `OUTCOME: handoff`, `NEXT: review <pr>` — a mechanical conflict resolved, new head | record it, drop the PR from the merge queue; when the story's locks are free, give it a lane and dispatch the reviewer: the new head needs a review before it merges; until then it waits in the run file as *pending lane*, ahead of the queue, and joins the merge queue's tail when re-approved |
| deployer `OUTCOME: handoff`, `NEXT: implement <id>` — a semantic conflict or the exhausted cap, nothing pushed | record it, drop the PR from the merge queue; when the story's locks are free, give it a lane (until then it waits in the run file as *pending lane*, ahead of the queue) and dispatch the developer: its next report routes to the reviewer as above |
| developer, reviewer or tester `OUTCOME: gate`, `GATE: plan` | show `NOTES` labelled with the story id and the agent; on the user's yes, dispatch `analyst revise <id>` with the defect, in the background and in no lane (the story keeps its lane and locks, paused); on its `done`, resume the gated session with `The plan is revised: re-read it from origin/<design.branch>, then carry on`; on a no, record it and drop the story, as a blocked phase; a gated tester does not hold the QA slot: dispatch the next tester of the QA queue meanwhile |
| analyst `OUTCOME: gate`, `GATE: question` on a `revise` (an acceptance-criteria change) | as any gate: label it, wait for the answer, resume that session |
| any agent `OUTCOME: gate` | show `NOTES` labelled with the story id and the agent — several phases can gate at once, so label each — wait for the answer, send it to that session, wait again |
| a developer, reviewer or analyst `OUTCOME: blocked` | record the reason and drop the story with its waiting dependents (*A blocked story is dropped*), then fill the freed lane; when the reason is an unmerged story prerequisite, name the exact `gh issue edit <story> --add-blocked-by <blocker>` command and record it in the run file. When the reason is the harness's nesting limit or the GitHub rate limit after its one wait (GHB-3), every lane would hit it: stop the run instead |
| deployer `OUTCOME: blocked`, `NOTES` opening `scope: story` — a surviving worktree or branch, or a refused merge for that story alone (its checks, its review state) | record the reason and drop the story (*A blocked story is dropped*), leaving its status as the deployer reported it; free the merge slot and dispatch the next merge |
| deployer `OUTCOME: blocked`, `NOTES` opening `scope: all` (or no scope) — a deployment still red after its restarts, or a refusal every merge would meet | record the reason, stop the run: every later merge would land on the same default branch, or through the same refusal; a story whose merge succeeded stays in `tracker.statuses.deploying` (a refused merge, before any deployment, leaves it in `tracker.statuses.review`) |
| a report whose `STATUS` and the board disagree, or a `NEXT` the row of its agent does not route | stop: never guess |
| missing, unreadable, no contract block, or a report that still names a running child | resume the agent's session, or stop; never guess |

If the harness cannot resume a session, stop and ask. Never dispatch a new agent to answer an analyst's gate: its answers live only in the session that asked. A
developer, reviewer, deployer or tester session that cannot be resumed is re-dispatched for the same phase, with the
questions already asked and the answers so far, as the `story` skill does: those phases rebuild their state from git, the
pull request and the story.

A stop never kills a phase already running: let it finish, record its report in the run file, and dispatch nothing
new — not even the next phase of its story, nor the merge of a pull request it stages.

## Report

One table — story, lane, title, PR, status, last phase, outcome, QA (the verdict and the report link, the bug filed,
or why QA was skipped) — then the merge queue left over, the epics with their
child progress, the stories skipped, deferred or dropped and why (a dependent naming the story it was dropped with),
the leftover work, the run file path and the command to resume. Do not repeat the agents' tool output.

## Stop and ask

- the profile is missing or its `platform` is not GitHub;
- a phase agent hits the harness's nesting limit;
- the board cannot be resolved to exactly one project;
- the queue has a cycle, or a blocker that is neither closed nor in the queue;
- a queued story's plan is missing, or its components cannot be read from it;
- a gate needs the user's answer, a deployer is blocked on a shared cause, or a report and the board disagree;
- a phase agent is blocked by the GitHub rate limit after its one wait (GHB-3);
- an agent session cannot be resumed.

## Done when

Every queued story is `tracker.statuses.in_testing`, or skipped or dropped with its reason in the run file, the merge queue, the pending lanes and
the QA queue are empty and every tester dispatched has reported, or the run stopped on a gate or a
block with the run file naming the state of every lane, every gated phase, the merge queue and the exact resume point.
