---
name: bir-ship-sprint
description: Use when asked to ship a whole sprint — every story in Ready, several lanes in parallel with merges serialized — e.g. "ship the sprint", "ship all ready stories", "run the sprint", "bir-ship-sprint". Not for one story (use `bir-ship <story-id>`).
---

# Ship sprint

You ship the stories in `tracker.statuses.ready`, in up to `sprint.lanes`
parallel lanes (four when the profile has no such value).

A lane is one story going from `ready` to an approved pull request.
The approved pull requests merge one at a time, each through a deployer.
A tester then verifies the shipped stories, one at a time.

`sprint.py` keeps the books: the queue, the lanes, the locks, the two slots, the
deadlines, the run file and the events log.
You tell it what happened, and you do what it prints.

Your work:

- dispatch and resume the agents it names;
- give it their reports, and the user's answers;
- show the user the gates;
- read the plans, and check their drift;
- publish the sprint's folder.

You never choose the next story or the next agent yourself.
You never code, review, merge, push or edit the board yourself.
Your pushes go through `record.py`: the sprint record (`run-file.md`), then the
retro's files (*After `run.end`*).

There is one level of orchestration.
You dispatch every phase agent directly.
The developer and the reviewer may dispatch their own helpers.

**Arguments:** `$ARGUMENTS` is one of:

| You say | It runs |
|---|---|
| `bir-ship-sprint` | a new run on every story in Ready |
| `bir-ship-sprint 360 375` | a new run on those story ids. An id that is not in Ready is not added |
| `bir-ship-sprint --resume <sprint-id>` | a re-run of that sprint |
| `bir-ship-sprint --resume` | a re-run of the newest unfinished sprint |

**An unfinished sprint** is a sprint folder whose `events.log` has no `run.end`.
Look for one locally and on the `bir` branch (`record.py list`, `run-file.md`).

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
- the `bir-story` skill (`~/.bir/kit/skills/bir-story/SKILL.md`);
- `run-file.md`, beside this file.

The `bir-story` skill's *Dispatch* applies here too.
When this file says otherwise, follow this file.

The profile supplies `tracker.project`, `tracker.statuses.*`,
`repository.story_ref` and `components`.
It also supplies, optionally:

| Value | When absent |
|---|---|
| `components[].locks` | none |
| `agent_models` | no model passed |
| `sprint.lanes` | 4 |
| `sprint.watchdog` | 15 |
| `sprint.gate_timeout` | 30 |

If the profile is missing, or its `platform` is not `github`, stop and ask.

## Preconditions

- **Nesting.** The harness must allow a subagent to dispatch its own
  (`~/.bir/kit/references/harnesses.md`, *Nesting*). When a phase agent reports
  the nesting limit, give its report with `--shared` (*Reports*). Then report
  the harness setting it names.
- **Background.** The harness must run subagents in the background. You dispatch
  every agent there, and the alarms and the timers too.
  - When it cannot, start the run with `--lanes 1`, and say so in the report.
  - When it can run fewer agents at once than the lanes and the two slots, start
    it with the `--lanes` it can run, and say so.
- **No guess.** Never guess a story, a blocker or a pull request. When a value
  is ambiguous, stop and ask.

## The script

```bash
S=~/.bir/kit/scripts/sprint.py
python3 $S <command> <sprint-id> …
```

Its header lists every command.
Each output is the complete list of what to do now.

1. Run the command for what just happened.
2. Do every line it prints, as *What it prints* says.
3. Wait for the next event: a report, an answer, a timer or an alarm.

Two rules keep the books right:

- **Record a dispatch before anything else.** Right after you dispatch or resume
  the agents, run one `started` with every session. Until then, each output
  prints the same dispatch again: never do it twice.
- **When it exits 1, nothing changed.** Its message says why. Correct the
  command. Never edit `state.json`, `run.md` or `events.log`.

If you no longer know where the run stands, run `show`.
It changes nothing, and prints what is still to do.

## Start

1. Check `bash ~/.bir/kit/scripts/gh-board.sh rate`. Below 500 GraphQL points
   left, wait for the reset. Why: the queue needs one call per story.
2. For a run without ids, list the Ready stories, to name the sprint:

   ```bash
   CACHE=$(bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project>)
   jq -r --arg status "<tracker.statuses.ready>" \
     '.items[] | select(.content.type=="Issue" and .status==$status) | "\(.content.number)\t\(.title)"' "$CACHE"
   ```
3. Choose the sprint's id: the date, then a short lower-case slug of what it
   ships.
4. Start it, with the user's ids or without:

   ```bash
   python3 $S start <sprint-id> [<story-id> …]
   ```

It builds the queue, and says which stories it skipped or dropped, and why.
It then asks for the plans' components.
Nothing is dispatched before you gave all of them.

## What it prints

| Line | Do |
|---|---|
| `components <id> plan=<url>` | read the plan's touched components as `components.md` says; then `components <sprint-id> <id>=<name>,<name>`, all the stories in one command |
| `drift <id> lane=<A> plan=<url>` | *Plan drift*, below |
| `dispatch <agent> <id> … prompt="…"` | dispatch a new session of that agent (*Dispatch*) |
| `resume <agent> <id> … session=<id>` | resume that session with the text below the line, verbatim |
| `gate <id> n=<n> …` | show it to the user (*Gates*) |
| `timer <seconds> # gate #<id> <n>` | start `sleep <seconds> # gate #<id> <n>` in the background |
| `alarm <seconds> # alarm <n>` | start `sleep <seconds> # alarm <n>` in the background |
| `stuck <id> …` | *A stuck phase*, below |
| `info …` | tell the user, in one line |
| `publish` | publish the folder (`run-file.md`, *Publish*) |
| `stopped <reason>` | *A stopped run*, below |
| `end …` | *After `run.end`* |

The lines that start with `  | ` belong to the line above them.
Remove that prefix, and nothing else.

## Dispatch

Dispatch each agent as the `bir-story` skill's *Dispatch* says:

- the agent ID, never a generic agent;
- the prompt with the quoted `prompt`, the repository path, and the `Harness:`
  and `Model:` lines;
- the model from `agent_models`, where the harness takes one.

These differ:

- **You dispatch in the background.** That skill reserves background dispatch
  for this one.
- **Add the text below the line** to the prompt, verbatim.
- **`drift=checked`** adds the line `Drift: checked` to the prompt. Why: the
  developer checks the drift otherwise, and cannot read this run's `OFF_PLAN`
  entries.
- **The designer** gets the brief, the worktree and the prototype directory of
  the text below the line, as *The prototype of a story* in
  `~/.bir/kit/agents/bir.md` says.

Then record them:

```bash
python3 $S started <sprint-id> <id>=<session> <id>=<session>
```

**If the harness cannot resume a session**, stop the run and ask.
The one exception is a re-run (`run-file.md`, *A session that is gone*).
Never dispatch a new agent to answer a gate.
Why: the questions and the answers live only in the session that asked.

## Plan drift

Follow `~/.bir/kit/skills/bir-implement/plan-drift.md` against the default
branch as it is now.
For a blocker that shipped in this run, the `OFF_PLAN` entries the check needs
are in this run's `events.log`.

| The drift | Run |
|---|---|
| none | `drift <sprint-id> <id> none` |
| every commit expected | `drift <sprint-id> <id> expected --base <sha> --commits <n> --expected <n> --paths "<paths>"` |
| any other | `drift <sprint-id> <id> revise --base <sha> --commits <n> --expected <n> --paths "<paths>"`, with the defect on stdin |

## Reports

Read only the agent's final report (`~/.bir/kit/agent-report.md`), never its
tool transcript.
You never poll for one.

Give it to the script whole, the moment you read it:

```bash
python3 $S report <sprint-id> <session> [options] <<'REPORT'
<the report, verbatim>
REPORT
```

First check what only you can see:

| The report | Do |
|---|---|
| names a child that still runs | the phase is not finished: resume that session, and record nothing |
| is `blocked` by a cause every lane shares: the harness's nesting limit, or the GitHub rate limit after its one wait (GHB-3) | add `--shared`: the run stops |
| is `blocked` by an unmerged story | add `--unblock "gh issue edit <id> --add-blocked-by <blocker>"` |
| is `GATE: plan` again, after a revision of that plan | add `--defect same` when it is the defect that was revised, else `--defect new` |
| is a deployer's handoff of a head no review approved | add `--unapproved` |

Two outcomes need nothing more from you:

- a developer's or a reviewer's `GATE: plan` goes to the `analyst`, without
  asking the user (`~/.bir/kit/references/principles/decision.md`);
- an analyst's `OUTCOME: handoff`, `NEXT: build the prototype` goes to the
  `designer`.

Never dispatch the `product` for the glossary terms a revision lists.
They stay in the story's `## Glossary` section. Name them in your *Report*.
Why: an entry needs the user's own review, and a sprint can run without them.

If the script finds no readable report, resume the session and ask for its
report.

## Gates

When the script prints a `gate`:

1. Show its text, labelled with the story id and the agent. Why: several phases
   can gate at once.
2. Send a notification where the harness has one (the *Notification* row of
   `~/.bir/kit/references/harnesses.md`'s table, *The harnesses*):
   `<story> gated (<agent>, <type>): <first question>`.

A gate never stops the other lanes.
Give the user's answer to the script, with its text on stdin:

| The user | Run |
|---|---|
| answers a question, or wants a prototype changed | `answer <sprint-id> <id> answered` |
| approves the prototype | `answer <sprint-id> <id> approved` |
| gives feedback on a prototype that changes what the story does | `answer <sprint-id> <id> changes` |
| wants a plan revised again | `answer <sprint-id> <id> revise` |
| gives the story up | `answer <sprint-id> <id> drop` |

**Only the user's own answer approves a prototype** (`DEC-5`), as *The prototype
of a story* in `~/.bir/kit/agents/bir.md` says.
Never run `approved` without it.

**When a timer finishes**, run `timer <sprint-id> <id> <n>` with the numbers of
its label.
The script takes the agent's recommendations, or keeps the gate open for the
user.
If the user answers after that, tell them that the recommendations were taken.
A different answer needs a `revise <id>`, or a bug once the story is in testing.

## Wake-up

A background phase notifies you when it finishes.
A notification can be lost: the alarm finds that phase later.

When an alarm finishes, run:

```bash
python3 $S wake <sprint-id> --alarm <n> --status <id>=running|finished|unknown …
```

- `<n>` is the number of its label.
- Give a `--status` for each story with a running phase, from the harness (the
  *Liveness* row of `harnesses.md`'s table). Omit it where the harness cannot
  say.

**A stuck phase** runs, and was silent for two deadlines: a permission prompt or
a hung command.

- Show it to the user, labelled with the story and the agent. Send a
  notification where the harness has one.
- Never resume it. Why: two sessions on one branch would conflict.
- When the user answers its prompt in that session, its report comes as any
  other.
- When the user stops that session and gives the story up, run
  `drop <sprint-id> <id> --reason stuck`.

## The user changes the run

| The user says | Run |
|---|---|
| `add #793`, "also ship 793" | `add <sprint-id> 793`. The script says why a story cannot join, and what fixes it |
| `drop #793` | `drop <sprint-id> 793`, once its session is stopped |
| stop the sprint | `stop <sprint-id> "<reason>"` |

Never add a story that reaches Ready on the board while the run goes on.
If the user asks why it is not running, say so.
A story the user adds after `end` is a new run.

**The user checks what the tester left**, by hand, after the run or while it
goes on (the `bir-story` skill's *Your QA*).
They file a QA failure as a bug.

## A stopped run

The script dispatches nothing new until a re-run.
A stop never kills a phase that runs.

- Give the script each report that still arrives.
- When none is left, publish, then report (*Report*).

Run `stop <sprint-id> "<reason>"` yourself when *Stop and ask* applies.

## After `run.end`

Once `run.end` is logged and the sprint folder is published, run
`bir-retro-sprint` for the finished sprint:

1. Read `~/.bir/kit/skills/bir-retro-sprint/SKILL.md`.
2. Follow it with `<sprint-id>` as its argument, to its *Done when*.
3. Put its report in this run's report (*Report*).

A retro that stops and asks does not reopen the run.
Say why it stopped in the report.

## Report

Read the run file for it.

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
- the board cannot be resolved to exactly one project;
- `start` refuses: the queue has a cycle, or a story cannot be read;
- a queued story's plan is missing, or its components cannot be read from it;
- a gate needs the user's answer, and no lane or merge can go on without it;
- a report and the board disagree;
- the run is `stopped`;
- an agent session cannot be resumed, except on a re-run.

## Done when

One of these holds.

**The run finished:**

- the script printed `end`;
- the sprint folder is published, or the report says why its publish failed;
- the `bir-retro-sprint` procedure ran, or its report says why it stopped.

**The run stopped** on a gate or a block:

- no phase is running, or you reported each one that still is;
- the folder is published, or the report says why its publish failed;
- the report gives the command to resume.
