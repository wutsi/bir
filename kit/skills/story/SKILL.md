---
name: story
description: Use to take a story through its lifecycle by orchestrating the analyst, developer, reviewer, deployer and presenter agents - `groom <story-id>`, `revise <story-id>`, `implement <story-id>` (`push` is an alias), `review <pr-number>`, `merge <pr-number>`, `ship <story-id>` (`--to-review` stops at the approved pull request), `demo <story-id>` (screenshots of its manual QA scripts, a walkthrough, never a verification); `qa <story-id>` is retired: it reports the QA left to the user. Triggers on "groom story", "revise story plan", "implement story", "push story", "review story PR", "merge story PR", "ship story", "demo story", "record a demo", "qa story" - not for a generic PR review.
---

# Story workflow

You orchestrate one story through its lifecycle. The agents own the work. You:

- validate the argument;
- dispatch the right agent;
- relay its gates;
- follow its report.

You never implement, review, merge, push, edit the board or touch git yourself. The one exception is the read-only
fetch and log of *Plan drift*.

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
| `demo <story-id> [--viewport <name>…] [--dry-run \| --publish]` | |

If the mode or the id is missing, ask for it. Never guess the story or the pull request.

**Read first:**

- the repository's agent instructions (`AGENTS.md`);
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it read from the environment;
- the reference documents the profile lists under `references`, resolved as `~/.bir/kit/references/README.md` says,
  notably the GitHub API budget (`GHB-*`).

Their rules win. The profile supplies `tracker.statuses.*`, `repository.story_ref` and `repository.default_branch`.

- If the profile is missing, or its `platform` is not `github`, stop and ask.
- Never hardcode a board, a field id, a status label or a branch.

## Agents

| Mode | Agent | The agent's done |
|---|---|---|
| `groom <story-id>` | `analyst` | `STATUS: <tracker.statuses.ready>`, `NEXT: implement <id>` |
| `revise <story-id>` | `analyst` | `PLAN: <URL>`, `STATUS` unchanged, `NEXT: re-read the plan, then resume` (or `your QA: …` for a story in testing); `NEXT: implement <id>` when no gated agent waits |
| `implement <story-id>`, `push <story-id>` | `developer` | `NEXT: review <pr>` |
| `review <pr-number>` | `reviewer` | `APPROVAL: yes`, `NEXT: merge <pr>`; or `OUTCOME: handoff`, `NEXT: implement <id>` |
| `merge <pr-number>` | `deployer` | `STATUS: <tracker.statuses.in_testing>`, `NEXT: none`; or a handoff: `NEXT: review <pr>` (new head) or `NEXT: implement <id>` (semantic) |
| `ship <story-id>` | `developer` → `reviewer` → (`presenter`, with `demo.auto`) → `deployer` | the chain in *Ship* |
| `ship <story-id> --to-review` | `developer` → `reviewer` | `OUTCOME: staged`, `STATUS: <tracker.statuses.review>` |
| `demo <story-id>` | `presenter` | `OUTCOME: done`, `NEXT: none`, the comment URL (or the dry run's contact sheet) in `NOTES`; `ship` also dispatches it before the deployer, with `demo.auto` (*The demo before testing*) |

- `analyst` is dispatched for `groom` and `revise` only.
- `designer` is a child of the analyst (a story) or of the `product` agent (a PRD). Never dispatch it from this skill.

## Dispatch

- **Dispatch in the foreground.** Never set the subagent tool's background flag. The call returns the child's report,
  so this session cannot end its turn with a phase still running.
  - Independent children of one step go in that same step, where they still run together.
  - Background belongs to `ship-sprint`'s root alone.
- **A report is the completion signal.** An idle child is not a finished child. When a report says `OUTCOME: done` but
  its `NOTES` names a child still running, the phase is not finished. Resume its session, and never treat it as done.
- **Use the harness's subagent tool** with the agent ID above (`analyst`, `developer`, `reviewer`, `deployer`,
  `presenter`). Never a generic agent, never `fork`. Pass:
  - the mode's id;
  - the repository path;
  - the harness and model the agent attributes its work to (`~/.bir/kit/references/harnesses.md`, *What the
    dispatcher passes*).

  A prompt is enough:

  ```text
  Run the <agent> agent for <mode> <id> in <repository path>. Follow your instructions to their "Done when".
  Harness: <id>
  Model: <provider/model>
  ```

- **The model.** When the subagent tool takes a `model`, pass the profile's `agent_models.<harness>.<agent>` (`claude`
  under Claude Code). A harness that configures models itself (OpenCode, `opencode.jsonc`) gets none. Either way, the
  `Model:` line names the model the agent runs on.
- **Keep the child session id.**
- **Read the agent's final message, never its tool transcript.** That message is its report, in the format of
  `~/.bir/kit/agent-report.md`. Its fields are `OUTCOME`, `GATE`, `STORY`, `PRD`, `BRANCH`, `WORKTREE`, `PR`, `PLAN`, `PROTOTYPE`,
  `STATUS`, `APPROVAL`, `NEXT`, `FRICTION`, `OFF_PLAN`, `FINDINGS`, `NOTES`.
- `FRICTION`, `OFF_PLAN` and `FINDINGS` are for a sprint's retro, and `ship-sprint` logs them. This skill routes on none
  of them.

Act on the report:

| The report | Do |
|---|---|
| `OUTCOME: done` | in `ship`, follow `NEXT`; in an explicit mode, report the result and stop |
| `OUTCOME: staged` | only under `--to-review`: report the pull request and the status, and stop; the merge is a later `merge <pr>`; `ship-sprint` stages its stories the same way, on its own routing |
| `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>` | dispatch as *A plan gate* says, below |
| `OUTCOME: gate`, any other `GATE` | show the user the questions in `NOTES`, or the prototype paths (`GATE: prototype`); send their answer to the same child session, and wait |
| `OUTCOME: handoff` | the phase ended as expected and another agent continues: in `ship`, follow `NEXT`; in an explicit mode, report it and stop |
| `OUTCOME: blocked` | report `NOTES`, and stop |
| an unknown agent | report the block (`<agent>` is not registered), and tell the user to register or reload the agents; never fall back to a generic agent, and never do the phase yourself |

**A plan gate.** A phase agent found a defect in the plan, which it may not edit.

1. Show the user the defect in `NOTES`, and ask whether to revise it.
2. On yes, run the `revise` mode with that defect.
   - When the analyst reports `NEXT: plan unchanged` (the user refused its acceptance-criteria change), treat it as a
     no. The defect is still there.
   - Otherwise send the gated session `The plan is revised: re-read it where the story's Plan line points, then carry
     on`.
3. On no, stop and report.

A revision never counts as a review round, and the story keeps its status.

**A harness that cannot resume a child** re-dispatches the same agent for the same phase.

- After a plan revision, the agent rebuilds its state from git.
- After any other gate, pass the questions already asked and the answers so far. The later phases rebuild their state
  from git, the pull request and the story. The analyst's answers exist only in its session.

## Plan drift

A first developer dispatch is one for a story with all of these:

- no pull request;
- no branch on `origin`;
- no local branch or worktree (`git worktree list`);
- a status of `tracker.statuses.ready` or `tracker.statuses.in_progress`.

Before it, check that the code the plan stands on has not moved since its `**Base:**`, as
`~/.bir/kit/skills/story/plan-drift.md` says.

- A commit from a `**Builds on:**` blocker that merged on its plan is expected.
- For any other commit, dispatch `analyst revise <id>` with the defect first.
- The check runs once per first dispatch.

## Modes

### `groom <story-id>`

Grooming starts from `tracker.statuses.backlog` or `tracker.statuses.triaged`: dispatch `analyst <story-id>`.

- If the issue has an open sub-issue, it is an epic, not a story. Stop and say so. Read the issue's
  `sub_issues_summary` over REST; `completed` below `total` means an open sub-issue.
- Relay its question and prototype gates.
- On done, report `PLAN`, `PROTOTYPE` and `STATUS`. The next action is `implement <id>`.

### `revise <story-id> [<defect>]`

This mode changes the plan of a story already groomed. Dispatch `analyst revise <story-id>` with the defect.

- The defect comes from a `GATE: plan` (its `NOTES`) or from the user's words. With neither, ask for it.
- The analyst accepts a story in `tracker.statuses.ready`, `tracker.statuses.in_progress`, `tracker.statuses.review`
  or `tracker.statuses.in_testing` (its `## QA` section only). It never moves the story.
- A change to an acceptance criterion comes back as a `GATE: question`. Relay it, and resume with the answer.
- On done, report `PLAN` and what changed. The next action is the step that was waiting (`NEXT`). For a story in
  testing, it is the user's QA against the revised checklist.
- With no gated agent waiting, the analyst reports `NEXT: implement <id>`. Report `implement <id>` as the next action.
  Under `ship`, dispatch the developer instead (*Plan drift*).
- Under `ship`, a revision is part of a plan gate, not a start point.

### `implement <story-id>` and `push <story-id>`

Dispatch `developer <story-id>`. Run *Plan drift* first when the story has no pull request yet.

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

Dispatch `deployer <pr-number>`. Report the deployment outcome, `STATUS`, and the story's removed worktree and local
branch.

- The card moves from `tracker.statuses.review` to `tracker.statuses.deploying` at the merge.
- It ends in `tracker.statuses.in_testing`, not Done. The QA and the move to Done are the user's (*Your QA*).
- A deployment still red after its restarts leaves the story in `tracker.statuses.deploying` and the issue open.
  Report the failing run and every attempt.
- If the deployer could not delete a branch, report a block with the branch name. Never report it as done.

A deployer handoff is not a deployment. The story stays in `tracker.statuses.review`, and no deployment run exists to
report.

| The handoff | Report |
|---|---|
| `NEXT: review <pr>` | a mechanical conflict was resolved: the head moved and needs a review |
| `NEXT: implement <id>` | a semantic conflict or a version collision, nothing pushed: the author resolves it |

### `demo <story-id>`

Dispatch `presenter demo <story-id>` with the flags the user gave (`--viewport`, `--dry-run`, `--publish`).

The presenter:

- runs the app on this machine, from the story's open pull request head, behind the profile's `demo.before` steps;
- replays the plan's `manual` UI scripts, never an entry covered by tests;
- posts the screenshots on the story, for its tester to read when deciding whether each criterion passes.

It is **never a verification**. It ticks nothing, moves nothing and files nothing. Its `NEXT` is always `none`.

| The run | Report |
|---|---|
| any run but `--dry-run` | the comment URL, then the QA left to the user (*Your QA*) |
| `--dry-run` | the contact sheet's path, and that `demo <id> --publish` posts it; then the QA left to the user |

The user reads a *couldn't replay* in `NOTES`.

- A script that nobody can follow needs a `revise <id>`.
- A product that does not do what the script says is a bug, and the user files it.

A demo never blocks anything. Besides this mode, only `ship` and `ship-sprint` dispatch the presenter, with
`demo.auto`.

A published demo is a record on the `bir` branch (`.bir/demos/<story>/local/<run>/`). A story keeps one run there.

There is no `demo prune` mode. If the user asks for it, say that demos are not pruned for now, and dispatch nothing.

### Your QA

The `qa <story-id>` mode is retired. If the user asks for it:

1. Say that the user runs the QA.
2. Say that `demo <story-id>` posts a walkthrough of its manual scripts.
3. Report what this section names for that story.

The user runs the QA by hand after a deployment. No agent runs it.

A story in `tracker.statuses.in_testing` carries its `## QA` checklist. The deployer has ticked its
`(covered by tests)` items. Report:

- the unticked items left: every item not ticked, whatever its suffix. An item from a plan groomed before QA was manual
  (a `ui` or `api` entry) has no suffix, and is the user's too.
- the description's `**QA:**` link, under its `**Plan:**` line. Each script there says where to start, what to do and
  what to see.

On a failure, the user files the bug, and grooms it. The bug:

- is labelled `tracker.issue_labels.bug`;
- carries the failing entry under `## Failing QA` in its body;
- is on the board in `tracker.statuses.triaged`;
- blocks the story.

Once every item is ticked, the user moves the story to `tracker.statuses.done`.

## Ship

`ship <story-id>` runs the phases in sequence, each in a fresh agent session, as `~/.bir/kit/skills/story/ship.md`
says:

1. Resolve the start point from the start-point table.
2. Follow each report's `NEXT`.

- With `--to-review`, stop at the reviewer's approval, with `OUTCOME: staged`.
- Relay each gate, and resume the same session.
- On `blocked`, stop the chain.

### The demo before testing

With `demo.auto: true` in the profile, `presenter demo <id>` runs on the approved head right before every deployer
dispatch (`~/.bir/kit/skills/story/ship.md`, *The demo before testing*).

- It does not run when the story already has a presenter comment for that head.
- The deployer follows **whatever the presenter reported**.

The main thread only orchestrates. It never codes, commits, pushes, reviews, merges or edits the board.

## Report

Report:

- the mode, the phases run and the outcome;
- the pull request and plan links;
- the story status;
- the unticked QA items left, and the plan's **QA:** link;
- the demo's comment, or why it failed, when the chain ran one;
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

- The mode's agent reported `done`, and the report names the next action. After a `merge`, that report also shows the
  story's worktree and local branch removed.
- The reviewer handed a pass to the developer, and the chain is at the developer.
- With `--to-review`, the reviewer approved, and the report is `OUTCOME: staged`.
- The chain stopped on `blocked` (a branch the deployer could not delete included), on a `Final` review, or on a gate.
