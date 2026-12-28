# Ship sprint: the run file

The sprint's folder, its run file, and how a re-run resumes from it.
Read at the start of a run, and again before each update of the run file.
Section names are `SKILL.md`'s.

## The folder

A sprint has one folder, `.bir/sprints/YYYY-MM-DD-<slug>/`.
Its id is the date the run starts and a short lower-case slug.
A re-run keeps the id and the folder of the sprint it resumes.
It holds:

- the run file `run.md`, written before the first dispatch;
- the events log `events.log` (*Events log*);
- later, the retro's `retro.md` and `metrics.json` (`bir-retro-sprint`).

The folder is the working copy.
`bir init` ignores `.bir/` on the code's branches.
So it is never committed with the code, and never left untracked.

## Publish

The sprint record lives on the repository's `bir` branch, at the same path,
`.bir/sprints/<id>/`.
That branch is an orphan branch that holds bir's records.
It is never merged and never rewritten.

Publish the folder there, never with `git push`:

```bash
python3 ~/.bir/kit/scripts/record.py publish --path .bir/sprints/<id> --repo <owner>/<repo> \
  --message "sprint: <id>" --trailer "<trailer>"
```

`<trailer>` is the trailer paragraph `~/.bir/kit/references/harnesses.md`
defines for a commit.
It names the session's agent, never the skill.

Each publish adds one commit: the folder as it stands, the other sprints
untouched.

Publish at these points:

- after `run.start`;
- when a gate opens (`SKILL.md`, *Unattended gates*);
- after the user adds a story to the run (`adding-a-story.md`);
- before every stop: waiting on a gate, a block, a stop and ask;
- after `run.end`.

If a publish fails (no access, a `bir` branch bir did not write), say so in one
line of the report.
Never stop for it.
Why: the local folder still holds everything, and the next checkpoint publishes
it again.

## The run file

```markdown
# Sprint <date>

Resume: bir-ship-sprint --resume <sprint-id>; lane A #<id> (<agent>, session <id>); lane B …; gated: #<id> (<agent>, session <id>, <GATE>); merges: <pr>, <pr>; verify: #<id>, #<id>; waiting: #<id>, #<id>; dropped: #<id> (<reason>), #<id> (blocked by #<id>), #<id> (failed verification of #<id>)
Ids: <the explicit ids the run started with, or none>
Lanes: <n> of <cap> — merges: 1 at a time

| # | Lane | Title | Parent | Components | Reason in the queue |
|---|---|---|---|---|---|
| <id> | A | … | #<parent> | server, dto | P0, no blocker |

## Merge queue

| PR | Story | Staged at |
|---|---|---|

## Verify queue

| Story | Shipped at |
|---|---|

## Progress

| # | Status | PR | Phase | Outcome | Verified | QA left | Notes |
|---|---|---|---|---|---|---|---|

## Open gates

| # | Agent | Session | Gate | Questions | Answers so far |
|---|---|---|---|---|---|
```

Update it after each report, **and before stopping on a gate or a block**.
That includes the `Resume:` line, which names:

- the command that resumes the run;
- every running or gated phase: its story, agent and session id, one clause
  each;
- the merge queue, in order;
- the verify queue, in order, the running tester's story first;
- every story still waiting, in queue order;
- every dropped story, with its reason.

Remove a story from the *Verify queue* only once its tester's report is
recorded in *Progress*.

The *Verified* column holds the environment and the count of each verdict
(`test: 3 pass, 1 fail, 0 not verified`), or why the story was not verified.
The environment is `none` when every criterion is covered by tests.

The `Ids:` line records the explicit ids the run started with.
A re-run keeps them.

The *Open gates* table holds each open gate's questions from its `NOTES`,
verbatim, and any answers so far.
For an analyst's or a designer's gate, the *Questions* cell also names the
defect the `revise` was sent and its worktree.
Remove a gate's row once its answer reaches the session.

## A re-run

A re-run is `bir-ship-sprint --resume [<sprint-id>]` (`SKILL.md`, *Arguments*).
It reads the run file first, and logs `run.resume`.

**The folder is missing on this machine**, as for a sprint stopped elsewhere.
Fetch it from the `bir` branch first:

- `record.py list --path .bir/sprints --repo <owner>/<repo>` names the published
  sprints;
- `record.py fetch --path .bir/sprints/<id> --repo <owner>/<repo>` restores one.
  It never overwrites a local folder.

**The folder is on this machine.**
First check that it is not older than the published one.
A run resumed and published elsewhere has a longer `events.log` on the `bir`
branch
(`git fetch origin bir && git show origin/bir:.bir/sprints/<id>/events.log | wc -l`).

If the published log is longer than the local one, stop and ask.
Why: publishing the local folder would replace the newer record.

Then:

1. Skip the stories already shipped, except for their verification:
   - Queue again every story of the *Verify queue*, whatever its state. Dispatch
     its tester even on `applied`: it then reports from its comment. Why: a
     `FAIL` found just before the stop would be lost.
   - Add each other story this sprint shipped when the `bir-story` skill's
     `ship.md`, *The tester*, says to dispatch the tester.
2. Queue again the stories still waiting, and the running, gated, staged and
   dropped ones. The start-point table resumes each where it stopped, or skips
   it while its cause stands.
   Never queue again a story dropped for `failed verification of #<id>`. Why:
   the hold lasts for the sprint. `bir-ship <id>` ships it once the user
   decides.
3. Finish or drop the merge queue.
4. Re-check the blockers and the resource locks.
5. Continue each story from the `bir-story` skill's *Ship* start-point table. It
   rebuilds the phase from git, the pull request and the board. The session ids
   only serve to resume a gate.

**A gated phase whose session cannot be resumed**, on a re-run only, is
dispatched again.
This is the `bir-story` skill's re-dispatch (its *A harness that cannot resume a
child*).

- Dispatch its agent from the start-point table.
- For an analyst's or a designer's gate, dispatch `analyst revise <id>` instead,
  with the defect and the worktree. It hands off again when the prototype is
  not approved.
- Pass the questions from the *Open gates* row, and the answers so far.
- Why: a new orchestrator session usually cannot resume an earlier session's
  child.

When one of these left a queue head blocked, dispatch a deployer to merge it
again once the cause is fixed:

- a deployment still red after its restarts;
- a refused merge;
- a worktree or local branch that survived the close, the story already in
  `tracker.statuses.in_testing`.

Do not skip such a story as shipped.
The start-point table dispatches its deployer, whose route retries the cleanup.

**No folder**, local or published: start from a fresh snapshot.
