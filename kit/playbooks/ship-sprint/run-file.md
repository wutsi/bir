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
| `retro.md`, `metrics.json` | the retro | the `investigator` |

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
python3 ~/.bir/kit/scripts/sprint-record.py publish <sprint-id> --trailer $'<co-author trailer>\nAI-Agent: bir\nAI-Harness: <id>\nAI-Model: <provider/model>'
```

The text after `--trailer` is the trailer paragraph
`~/.bir/kit/references/harnesses.md` defines for a commit (*Attribution*).
Its values are your own: you are the session's agent.
Keep the `$'…'` form. Why: each `\n` in it starts a line of the paragraph.

Each publish adds one commit: the folder as it stands, the other sprints
untouched.

Publish when the script prints `publish`.

If a publish fails (no access, a `bir` branch bir did not write), say so in one
line of the report.
Never stop for it.
Why: the local folder still holds everything, and the next checkpoint publishes
it again.

## A re-run

The user asks you to resume a sprint (`steps.md`, *What the user asks*).

`python3 ~/.bir/kit/scripts/sprint-record.py list` says where each sprint is:
`here`, `published` or `both`.

**The folder is only `published`**, as for a sprint stopped elsewhere.
Fetch it from the `bir` branch first.
The command never overwrites a local folder:

```bash
python3 ~/.bir/kit/scripts/sprint-record.py fetch <sprint-id>
```

**The folder is on this machine.**
First check that it is not older than the published one.
A run resumed and published elsewhere has a longer `events.log` on the `bir`
branch:

```bash
python3 ~/.bir/kit/scripts/sprint-record.py compare <sprint-id>
```

| It prints | Do |
|---|---|
| `published` | stop and ask, before any publish. The published log is the longer one |
| `here` | go on: the local log is the longer one |
| `same` | go on: the logs have the same length, or neither side has one |

Why: publishing the local folder would replace the newer record.
To carry on from the published one, the user moves the local folder away.
You then fetch it.

Check the *Preconditions* of `steps.md`.
Then run:

```bash
python3 ~/.bir/kit/scripts/sprint.py resume <sprint-id>
```

Each story carries on from what git, the pull request and the board show.
These stories stay dropped:

- one the user dropped, at a gate or during the run, `stuck` included;
- one dropped for `failed verification of #<id>`. Why: the hold lasts for the
  sprint.

The user asks you to ship such a story once they decide.
`add` never brings back a story the user dropped.
A story dropped for a block is queued again.
A verification the user gave up is not started again.

A story dropped while its deployer ran may already be merged.
Tell the user to check its pull request.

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
