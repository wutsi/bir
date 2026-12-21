# Ship sprint: the run file

The sprint's folder, its run file and how a re-run resumes from it. Read at the start of a run, and again before each
update of the run file. Section names are `SKILL.md`'s.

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
a local folder). When the folder is on this machine, check it is not older than the published one first: a run
resumed and published elsewhere has a longer `events.log` on the `bir` branch
(`git fetch origin bir && git show origin/bir:.bir/sprints/<id>/events.log | wc -l`). A published log longer than the
local one is a stop and ask — publishing the local folder would replace the newer record. Then: skip the stories already shipped, queue the dropped ones again like any
other (the start-point table resumes each where it stopped, or skips it while its cause stands), finish or drop the
merge queue, re-check the blockers and the resource locks, and continue each story from the `story` skill's *Ship* start-point table, which rebuilds the phase from git, the pull
request and the board — the session ids only serve to resume a gate. A queue head left blocked — a deployment still
red after its restarts, a refused merge — is merged again by a deployer once its cause is fixed. Without a folder, local or
published, start from a fresh snapshot.
