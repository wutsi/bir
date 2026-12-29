# Ship sprint: the sprint's folder

Where the sprint's record lives, how to publish it, and how a re-run resumes.

## The folder

A sprint has one folder, `.bir/sprints/YYYY-MM-DD-<slug>/`.
A re-run keeps the id and the folder of the sprint it resumes.

| File | What | Written by |
|---|---|---|
| `state.json` | the run's state | `sprint.py` |
| `run.md` | the same, for people | `sprint.py` |
| `events.log` | every event, for the retro (`events-log.md`) | `sprint.py` |
| `retro.md`, `metrics.json` | the retro | `bir-retro-sprint` |

Never edit the first three.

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

Publish when the script prints `publish`.

If a publish fails (no access, a `bir` branch bir did not write), say so in one
line of the report.
Never stop for it.
Why: the local folder still holds everything, and the next checkpoint publishes
it again.

## A re-run

A re-run is `bir-ship-sprint --resume [<sprint-id>]` (`SKILL.md`, *Arguments*).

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

Then run:

```bash
python3 ~/.bir/kit/scripts/sprint.py resume <sprint-id>
```

Each story carries on from what git, the pull request and the board show.
A story dropped for `failed verification of #<id>` stays dropped.
Why: the hold lasts for the sprint. `bir-ship <id>` ships it once the user
decides.

**If `state.json` is missing**, an older bir ran that sprint.
Start a new sprint with the ids its `run.md` names as unfinished.

## A session that is gone

A new session usually cannot resume an earlier session's child.
On a re-run, when a `resume` line names a session the harness cannot resume,
run:

```bash
python3 ~/.bir/kit/scripts/sprint.py lost <sprint-id> <story-id>
```

It prints the dispatch that replaces it, with the questions and the answers.
