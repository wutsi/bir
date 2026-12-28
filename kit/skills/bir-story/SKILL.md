---
name: bir-story
description: Use to take a story through its lifecycle by orchestrating the analyst, designer, developer, reviewer, deployer and tester agents - `groom <story-id>`, `revise <story-id>`, `implement <story-id>` (`push` is an alias), `review <pr-number>`, `merge <pr-number>`, `ship <story-id>` (`--to-review` stops at the approved pull request); `qa <story-id>` is retired: it reports the QA left to the user. Triggers on "groom story", "revise story plan", "implement story", "push story", "review story PR", "merge story PR", "ship story", "qa story" - not for a generic PR review.
---

# Story workflow

You orchestrate one story through its lifecycle. The agents own the work. You:

- validate the argument;
- dispatch the right agent;
- relay its gates;
- follow its report.

You never implement, review, merge, push, edit the board or touch git yourself.
The one exception is the read-only fetch and log of *Plan drift*.

**Arguments:** `$ARGUMENTS` is `<mode> <id>`.

| Mode | Notes |
|---|---|
| `groom <story-id>` | |
| `revise <story-id> [<defect>]` | the defect in the user's words, when no agent gated |
| `implement <story-id>` | |
| `push <story-id>` | an alias of `implement` |
| `review <pr-number>` | |
| `merge <pr-number>` | |
| `ship <story-id>` | |
| `ship <story-id> --to-review` | the chain stops at the approved pull request |

If the mode or the id is missing, ask for it.
Never guess the story or the pull request.

**Read first:**

- the repository's agent instructions (`AGENTS.md`);
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it
  read from the environment;
- the references `~/.bir/kit/references/README.md` describes, notably the GitHub
  API budget (`GHB-*`) and the agent principles.

Their rules win.
The profile supplies `tracker.statuses.*`, `repository.story_ref` and
`repository.default_branch`.

- If the profile is missing, or its `platform` is not `github`, stop and ask.
- Never hardcode a board, a field id, a status label or a branch.

## Agents

| Mode | Agent | The agent's done |
|---|---|---|
| `groom <story-id>` | `analyst`, and `designer` on its handoff | `STATUS: <tracker.statuses.ready>`, `NEXT: implement <id>` |
| `revise <story-id>` | `analyst`, and `designer` on its handoff | `PLAN: <URL>`, `STATUS` unchanged, `NEXT: re-read the plan, then resume` (or `your QA: …` for a story in testing); `NEXT: implement <id>` when no gated agent waits |
| `implement <story-id>`, `push <story-id>` | `developer` | `NEXT: review <pr>` |
| `review <pr-number>` | `reviewer` | `APPROVAL: yes`, `NEXT: merge <pr>`; or `OUTCOME: handoff`, `NEXT: implement <id>` |
| `merge <pr-number>` | `deployer` | `STATUS: <tracker.statuses.in_testing>`, `NEXT: none`; or a handoff: `NEXT: review <pr>` (new head) or `NEXT: implement <id>` (semantic) |
| `ship <story-id>` | `developer` → `reviewer` → `deployer` → `tester` | the chain in *Ship* |
| `ship <story-id> --to-review` | `developer` → `reviewer` | `OUTCOME: staged`, `STATUS: <tracker.statuses.review>` |

- `analyst` is dispatched for `groom` and `revise` only.
- `tester` is dispatched for `ship` only, as `ship.md`, *The tester*, says.
- `designer` is dispatched only on an `analyst` handoff, as *A prototype
  handoff* says.

## Dispatch

- **Dispatch in the foreground.** Never set the subagent tool's background flag.
  The call returns the child's report, so this session cannot end its turn with
  a phase still running.
  - Independent children of one step go in that same step, where they still run
    together.
  - Background belongs to `bir-ship-sprint`'s root alone.
- **A report is the completion signal.** An idle child is not a finished child.
  When a report says `OUTCOME: done` but its `NOTES` names a child still
  running, the phase is not finished. Resume its session, and never treat it as
  done.
- **Use the harness's subagent tool** with the agent ID above (`analyst`,
  `designer`, `developer`, `reviewer`, `deployer`, `tester`). Never a generic
  agent, never `fork`. *A prototype handoff* has the one exception.
  Pass:
  - the mode's id;
  - the repository path;
  - the harness and model the agent attributes its work to
    (`~/.bir/kit/references/harnesses.md`, *What the dispatcher passes*).

  A prompt is enough:

  ```text
  Run the <agent> agent for <mode> <id> in <repository path>. Follow your instructions to their "Done when".
  Harness: <id>
  Model: <provider/model>
  ```

- **The model.** When the subagent tool takes a `model`, pass the profile's
  `agent_models.<harness>.<agent>` (`claude` under Claude Code). A harness that
  configures models itself (OpenCode, `opencode.jsonc`) gets none. Either way,
  the `Model:` line names the model the agent runs on.
- **Keep the child session id.**
- **Read the agent's final message, never its tool transcript.** That message is
  its report, in the format of `~/.bir/kit/agent-report.md`. Its fields are
  `OUTCOME`, `GATE`, `STORY`, `PRD`, `BRANCH`, `WORKTREE`, `PR`, `PLAN`,
  `PROTOTYPE`, `STATUS`, `APPROVAL`, `NEXT`, `FRICTION`, `OFF_PLAN`, `FINDINGS`,
  `NOTES`.
- `FRICTION`, `OFF_PLAN` and `FINDINGS` are for a sprint's retro, and
  `bir-ship-sprint` logs them. This skill routes on none of them.

Act on the report:

| The report | Do |
|---|---|
| `OUTCOME: done` | in `ship`, follow `NEXT`, except the tester's, which is for the user; in an explicit mode, report the result and stop |
| `OUTCOME: staged` | only under `--to-review`: report the pull request and the status, and stop; the merge is a later `merge <pr>`; `bir-ship-sprint` stages its stories the same way, on its own routing |
| `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>` | dispatch as *A plan gate* says, below |
| `OUTCOME: gate`, any other `GATE` | show the user the questions in `NOTES`, or the prototype paths (`GATE: prototype`); send their answer to the same child session, and wait |
| the analyst's `OUTCOME: handoff`, `NEXT: build the prototype` | *A prototype handoff*, below, in every mode |
| any other `OUTCOME: handoff` | the phase ended as expected and another agent continues: in `ship`, follow `NEXT`; in an explicit mode, report it and stop |
| `OUTCOME: blocked` | report `NOTES`, and stop |
| an unknown agent | report the block (`<agent>` is not registered), and tell the user to register or reload the agents; never fall back to a generic agent, and never do the phase yourself |

**A prototype handoff.**
The analyst needs a prototype, or a delta, that it does not build.
Follow *The prototype of a story* in `~/.bir/kit/agents/bir.md`, to the
analyst's next report.
The *Dispatch* of that file says how to replace a `designer` that is not
registered.

**A plan gate.**
A phase agent found a defect in the plan, which it may not edit.

1. Show the user the defect in `NOTES`. Do not ask whether to revise it
   (`~/.bir/kit/references/principles/decision.md`).
2. Run the `revise` mode with that defect. Relay the analyst's own gates, and
   follow its handoff.
   - When the analyst reports `NEXT: plan unchanged` (the user refused its
     acceptance-criteria change), stop and report. The defect is still there.
   - Otherwise send the gated session
     `The plan is revised: re-read it where the story's Plan line points, then carry on`.
3. If the same defect gates again after its revision, ask the user.

A revision never counts as a review round, and the story keeps its status.

**A harness that cannot resume a child** re-dispatches the same agent for the
same phase.

- After a plan revision, the agent rebuilds its state from git.
- After any other gate, pass the questions already asked and the answers so far.
  The later phases rebuild their state from git, the pull request and the story.
  The analyst's answers exist only in its session.

## Plan drift

A first developer dispatch is one for a story with all of these:

- no pull request;
- no branch on `origin`;
- no local branch or worktree (`git worktree list`);
- a status of `tracker.statuses.ready` or `tracker.statuses.in_progress`.

Before it, check that the code the plan stands on has not moved since its
`**Base:**`, as `~/.bir/kit/skills/bir-story/plan-drift.md` says.

## Modes

### `groom <story-id>`

Follow `~/.bir/kit/agents/bir.md` from its *Groom a story* to its end, as the
`bir` agent would.
It owns the dispatches, the gates and the report.

### `revise <story-id> [<defect>]`

This mode changes the plan of a story already groomed.
Dispatch `analyst revise <story-id>` with the defect.

- The defect comes from a `GATE: plan` (its `NOTES`) or from the user's words.
  With neither, ask for it.
- The analyst accepts a story in `tracker.statuses.ready`,
  `tracker.statuses.in_progress`, `tracker.statuses.review` or
  `tracker.statuses.in_testing` (its `## QA` section only). It never moves the
  story.
- A change to an acceptance criterion comes back as a `GATE: question`. Relay
  it, and resume with the answer.
- A change that needs a screen or a state the approved prototype does not show
  comes back as a handoff (*A prototype handoff*).
- On done, report `PLAN` and what changed. The next action is the step that was
  waiting (`NEXT`). For a story in testing, it is the user's QA against the
  revised checklist.
- With no gated agent waiting, the analyst reports `NEXT: implement <id>`.
  Report `implement <id>` as the next action.
  Under `ship`, dispatch the developer instead (*Plan drift*).
- Under `ship`, a revision is part of a plan gate, not a start point.

### `implement <story-id>` and `push <story-id>`

Dispatch `developer <story-id>`.
Run *Plan drift* first when the story has no pull request yet.

- `push` is the same mode, kept as an alias.
- On done, report `PR` and `STATUS`. Next is `review <pr>`.

### `review <pr-number>`

Dispatch `reviewer <pr-number>`, and relay its question gates.

| The report | Do |
|---|---|
| `APPROVAL: yes` | report it; next is `merge <pr>` |
| a handoff (`OUTCOME: handoff`, `NEXT: implement <id>`) | report the findings, and the developer as the next action |
| a `Final` review with findings | stop: report the findings in `NOTES`, the pull request link and the reviewer's `NEXT` |

### `merge <pr-number>`

Dispatch `deployer <pr-number>`.
Report the deployment outcome, `STATUS`, and the story's removed worktree and
local branch.

- The card moves from `tracker.statuses.review` to `tracker.statuses.deploying`
  at the merge.
- It ends in `tracker.statuses.in_testing`, not Done. This mode dispatches no
  tester. Say that `bir-ship <id>` verifies the story, and that the user may run
  the QA instead (*Your QA*).
- A deployment still red after its restarts leaves the story in
  `tracker.statuses.deploying` and the issue open.
  Report the failing run and every attempt.
- If the deployer could not delete a branch, report a block with the branch
  name. Never report it as done.

A deployer handoff is not a deployment.
The story stays in `tracker.statuses.review`, and no deployment run exists to
report.

| The handoff | Report |
|---|---|
| `NEXT: review <pr>` | a mechanical conflict was resolved: the head moved and needs a review |
| `NEXT: implement <id>` | a semantic conflict or a version collision, nothing pushed: the author resolves it |

### Your QA

The `qa <story-id>` mode is retired. If the user asks for it:

1. Say that `bir-ship <story-id>` verifies a deployed story and ticks what
   passed.
2. Say that `bir-verify <story-id>` only reports the evidence for each
   criterion.
3. Report what this section names for that story.

The user checks what the tester left, by hand.
`bir-verify <story-id>` can gather the evidence when the user asks.
It ticks nothing.

A story in `tracker.statuses.in_testing` carries its `## QA` checklist:

- The deployer has ticked its `(covered by tests)` items. The tester does not
  run their tests again.
- The tester has ticked each other `AC<n>` item that passed, and added where:
  `verified on test` or `verified on sandbox`.
- `verified on sandbox` does not show that the deployed version works. Tell the
  user to check that item on test.

Report:

- the verdict of the tester's last comment, and each criterion that failed. A
  failure counts even when every item is ticked: a bug's reproduction has no
  item, and the tester never unticks an item the user ticked.
- the unticked items left: every item not ticked, whatever its suffix. An item
  from a plan groomed before QA was manual (a `ui` or `api` entry) has no
  suffix, and is the user's too.
- the `Decided — …` and `Assumed — …` items among them, on their own: each is an
  answer to confirm, with no script to run.
- the description's `**QA:**` link, under its `**Plan:**` line. Each script
  there says where to start, what to do and what to see.

On a failure, the tester's comment has the evidence.
Suggest `bir-investigate <the failure>`, which files the bug.
The user then grooms it. The bug:

- is labelled `tracker.issue_labels.bug`;
- carries the failing entry under `## Failing QA` in its body;
- is on the board in `tracker.statuses.triaged`;
- blocks the story.

Once the bug has shipped, the user checks the original criterion again with
`bir-verify <id> --env test`, and ticks it.

**The move to `tracker.statuses.done`:**

- The tester makes it when every criterion it checked passed and no item is
  unticked. A story fully covered by tests needs no environment for it.
- When every criterion passed and only the `Decided — …` or `Assumed — …` items
  are left, the user ticks them. `bir-ship <id>` then moves the story.
- In any other case, the user moves it once every item is ticked and no failure
  is left.

## Ship

`ship <story-id>` runs the phases in sequence, each in a fresh agent session, as
`~/.bir/kit/skills/bir-story/ship.md` says:

1. Resolve the start point from the start-point table.
2. Follow each report's `NEXT`.

## Report

Report:

- the mode, the phases run and the outcome;
- the pull request and plan links;
- the story status;
- the count of each verdict, and the tester's comment;
- the unticked QA items left, and the plan's **QA:** link;
- the story's worktree and branch cleanup;
- what is left for the user.

Do not repeat the agents' tool output.

## Stop and ask

Stop instead of guessing when:

- the mode or the id is missing;
- the profile is missing, or its platform is not GitHub;
- an agent is not registered;
- an agent is blocked;
- `ship` cannot resolve the status, or finds several pull requests;
- a gate needs the user's answer.

Never guess a story or a pull request.

## Done when

One of these holds, and the user knows why:

- The mode's agent reported `done`, and the report names the next action. After
  a `merge`, that report also shows the story's worktree and local branch
  removed.
- The reviewer handed a pass to the developer, and the chain is at the
  developer.
- In `ship`, the tester reported `done`, or it needs an environment and none is
  configured.
- With `--to-review`, the reviewer approved, and the report is
  `OUTCOME: staged`.
- The chain stopped on `blocked` (a branch the deployer could not delete
  included), on a `Final` review, or on a gate.
