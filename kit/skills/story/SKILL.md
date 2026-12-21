---
name: story
description: Use to take a story through its lifecycle by orchestrating the analyst, developer, reviewer, deployer and presenter agents - `groom <story-id>`, `revise <story-id>`, `implement <story-id>` (`push` is an alias), `review <pr-number>`, `merge <pr-number>`, `ship <story-id>` (`--to-review` stops at the approved pull request), `demo <story-id>` (screenshots of its manual QA scripts, a walkthrough, never a verification); `qa <story-id>` is retired: it reports the QA left to the user. Triggers on "groom story", "revise story plan", "implement story", "push story", "review story PR", "merge story PR", "ship story", "demo story", "record a demo", "qa story" - not for a generic PR review.
---

# Story workflow

You orchestrate one story through its lifecycle. The agents own the work; you validate the argument, dispatch the
right agent, relay its gates and follow its report. You never implement, review, merge, push, edit the board or touch
git yourself — beyond the read-only fetch and log of *Plan drift*.

**Arguments:** `$ARGUMENTS` is `<mode> <id>`. Modes: `groom <story-id>`, `revise <story-id> [<defect>]` (the defect in the user's words, when no agent gated),
`implement <story-id>`, `push <story-id>`
(an alias of `implement`), `review <pr-number>`, `merge <pr-number>`, `ship <story-id>`, `ship <story-id> --to-review`
(the chain stops at the approved pull request), `demo <story-id> [--viewport <name>…] [--dry-run | --publish]`.
If the mode or the id is missing, ask for it — never guess the story or
the pull request.

**Read first:** the repository's agent instructions (`AGENTS.md`) and the project profile
(`.agents/project-profile.yaml`, each `${NAME}` in it read from the environment), including the reference documents it lists under `references` (resolved as `~/.bir/kit/references/README.md` says) — notably the GitHub API
budget (`GHB-*`). Their rules win. The profile supplies `tracker.statuses.*`, `repository.story_ref` and
`repository.default_branch`. If the profile is missing or its `platform` is not `github`, stop and ask. Never hardcode a
board, a field id, a status label or a branch.

## Agents

| Mode | Agent | The agent's done |
|---|---|---|
| `groom <story-id>` | `analyst` | `STATUS: <tracker.statuses.ready>`, `NEXT: implement <id>` |
| `revise <story-id>` | `analyst` | `PLAN: <URL>`, `STATUS` unchanged, `NEXT: re-read the plan, then resume` (or `your QA: …` for a story in testing) |
| `implement <story-id>`, `push <story-id>` | `developer` | `NEXT: review <pr>` |
| `review <pr-number>` | `reviewer` | `APPROVAL: yes`, `NEXT: merge <pr>` — or `OUTCOME: handoff`, `NEXT: implement <id>` |
| `merge <pr-number>` | `deployer` | `STATUS: <tracker.statuses.in_testing>`, `NEXT: none` — or a handoff: `NEXT: review <pr>` (new head) or `NEXT: implement <id>` (semantic) |
| `ship <story-id>` | `developer` → `reviewer` → (`presenter`, with `demo.auto`) → `deployer` | the chain in *Ship* |
| `ship <story-id> --to-review` | `developer` → `reviewer` | `OUTCOME: staged`, `STATUS: <tracker.statuses.review>` |
| `demo <story-id>` | `presenter` | `OUTCOME: done`, `NEXT: none`, the comment URL (or the dry run's contact sheet) in `NOTES` — also dispatched by `ship` before the deployer, with `demo.auto` (*The demo before testing*) |

`analyst` is dispatched for `groom` and `revise` only. `designer` is a child of the analyst (a story) or the `product` agent (a PRD). Never dispatch it from this skill.

## Dispatch

- **Dispatch in the foreground.** Never set the subagent tool's background flag: the call returns the child's report,
  so this session cannot end its turn with a phase still running. Independent children of one step go in that same
  step, where they still run together. Background belongs to `ship-sprint`'s root alone.
- **A report is the completion signal.** `OUTCOME: done` while `NOTES` names a child still running is a parked
  session, not a finished phase: resume its session, never treat it as done. An idle child is not a finished child.
- Use the harness's subagent tool with the agent ID above (`analyst`, `developer`, `reviewer`, `deployer`, `presenter`), passing the
  mode's id, the repository path, and the harness and model the agent attributes its work to
  (`~/.bir/kit/references/harnesses.md`, *What the dispatcher passes*). Never a generic agent, never `fork`. A prompt is
  enough:

  ```text
  Run the <agent> agent for <mode> <id> in <repository path>. Follow your instructions to their "Done when".
  Harness: <id>
  Model: <provider/model>
  ```

- Model: pass the profile's `agent_models.<harness>.<agent>` as the subagent tool's `model` when the tool takes one
  (`claude` under Claude Code); a harness that configures models itself (OpenCode, `opencode.jsonc`) gets none. Either
  way, the `Model:` line names the model the agent runs on.

- Keep the child session id. The agent's final message is its report, in the format of `~/.bir/kit/agent-report.md` —
  `OUTCOME`, `GATE`, `STORY`, `PRD`, `BRANCH`, `WORKTREE`, `PR`, `PLAN`, `PROTOTYPE`, `STATUS`, `APPROVAL`,
  `NEXT`, `FRICTION`, `OFF_PLAN`, `FINDINGS`, `NOTES`. Read that, never its tool transcript. `FRICTION`, `OFF_PLAN`
  and `FINDINGS` are for a sprint's retro, which `ship-sprint` logs them for: this skill routes on none of them.
- `OUTCOME: done` — in `ship`, follow `NEXT`; in an explicit mode, report the result and stop.
- `OUTCOME: staged` — only under `--to-review`: report the pull request and the status, and stop; the merge is a later
  `merge <pr>`. `ship-sprint` stages its stories the same way, on its own routing.
- `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>` → the `revise` mode: a phase agent found a defect in the plan,
  which it may not edit. Show the user the defect in `NOTES` and ask whether to revise it. On yes, run the `revise` mode with that defect. When the analyst reports
  `NEXT: plan unchanged` (the user refused its acceptance-criteria change), the defect stands: treat it as a no.
  Otherwise send the gated session `The plan is revised: re-read it where the story's Plan line points, then carry on`; a harness that cannot resume
  it re-dispatches the same agent for the same phase, which rebuilds its state from git. On no, stop and report. A
  revision never counts as a review round, and the story keeps its status.
- `OUTCOME: gate` — show the user the questions in `NOTES`, or the prototype paths (`GATE: prototype`), then send their
  answer to the same child session and wait. If the harness cannot resume a child, re-dispatch the same agent for the
  same phase with the questions already asked and the answers so far: the later phases rebuild their state from git,
  the pull request and the story, but the analyst's answers exist only in that session.
- `OUTCOME: handoff` — the phase ended as expected and another agent continues: in `ship`, follow `NEXT`; in an
  explicit mode, report it and stop.
- `OUTCOME: blocked` — report `NOTES` and stop.
- Unknown agent — report the block (`<agent>` is not registered) and tell the user to register or reload the agents.
  Never fall back to a generic agent or do the phase yourself.

## Plan drift

A plan is written against the default branch as it was at grooming. Before a story's first developer dispatch — a
story with no pull request and no branch on `origin`, in `tracker.statuses.ready` or `tracker.statuses.in_progress` —
check that the code it
plans on has not moved since:

1. Read the plan where its `**Plan:**` line points (`git fetch origin <branch>`, `git show origin/<branch>:<path>`).
   Its **base** is the `**Base:** <sha>` line; a plan without one (groomed before it existed) takes the default
   branch's last commit before the plan's last commit on its branch:
   `git rev-list -1 --before="$(git log -1 --format=%cI origin/<branch> -- <path>)" origin/<repository.default_branch>`.
   Its **paths** are the paths the plan changes or stands on: every path in *File Structure*, files it creates
   included, and a path *Global Constraints* names as one the plan reads or relies on. A path the plan names only to
   keep it unchanged — an **Untouched** or out-of-scope list, "no other … changes" — is not one of its paths: a commit
   there moves nothing the plan stands on.
2. `git fetch origin <repository.default_branch>`, then
   `git log --format='%h %s' <base>..origin/<repository.default_branch> -- <paths>`.
3. Nothing printed: no drift; dispatch the developer. A commit printed is drift. Sort each commit first: it is
   **expected** when it came from the merged pull request of a story one of the plan's `**Builds on:**` lines names
   (`gh api repos/<owner>/<repo>/commits/<sha>/pulls --jq '.[] | select(.merged_at) | .head.ref'` is that story's
   branch, `branch.pattern` with its id) and that story merged on its plan: no `OFF_PLAN` entry of its developer
   names a step of the blocker's plan whose files the commit touched. The plan was written against the code as that blocker's plan leaves
   it (the analyst's *What the plan stands on*), so the blocker landing as planned is the plan's ground arriving, not
   moving. Only a sprint keeps a developer's `OFF_PLAN` entries (`ship-sprint`'s events log, its `phase.note` lines of
   `kind=off-plan`); outside one, nothing shows the blocker merged on its plan, and its commits are unexplained.
   - Every commit expected: no revise; dispatch the developer. The plan's base and its `**Builds on:**` lines stay as
     they are: the check runs once, and the blocker is still what the plan builds on.
   - Any other: dispatch `analyst revise <id>` with the defect `The default branch moved under the plan since <base>:`
     and the unexplained commits, one per line, then, for a blocker that merged off its plan, `#<blocker> merged off
     its plan:` and each of those `OFF_PLAN` entries, one per line — what it built instead is what the plan's steps
     may no longer fit. Leave the expected commits out: the analyst need not re-plan what its blocker's plan already
     said. Drift needs no yes from the user: the plan's intent stands and only its ground moved, and the analyst
     gates on its own when the revision would change an acceptance criterion. Relay that gate; on its `done`,
     dispatch the developer; on `NEXT: plan unchanged` (the user refused the criteria change), stop and report: the
     plan no longer fits the code.

A base that is not an ancestor of the default branch, or a plan whose paths cannot be read, is a stop and ask. The
check runs once per first dispatch: a resumed developer, a review round or a conflict handoff never repeats it — a
conflict at merge is the developer's to resolve (its *Address a conflict handoff*).

## Modes

### `groom <story-id>`

Grooming starts from `tracker.statuses.backlog` or `tracker.statuses.triaged`: dispatch `analyst <story-id>`. An
issue with an open sub-issue is an epic, not a story: stop and say so (the issue's `sub_issues_summary` over REST,
`completed` below `total`). Relay its
question and prototype gates. On done, report `PLAN`, `PROTOTYPE` and `STATUS`; the next action is `implement <id>`.

### `revise <story-id> [<defect>]`

Changes the plan of a story already groomed: dispatch `analyst revise <story-id>` with the defect, from a `GATE: plan`
(its `NOTES`) or from the user's words; with neither, ask for it. The analyst accepts a story in
`tracker.statuses.ready`, `tracker.statuses.in_progress`, `tracker.statuses.review` or `tracker.statuses.in_testing`
(its `## QA` section only) and never moves it. A change to an acceptance criterion comes back as a `GATE: question`: relay
it, and resume with the answer. On done, report `PLAN` and what changed; the next action is the step that was waiting
(`NEXT`), or, for a story in testing, the user's QA against the revised checklist. Under `ship`, a revision is part of a plan gate, not a start point.

### `implement <story-id>` and `push <story-id>`

Dispatch `developer <story-id>`, after *Plan drift* when the story has no pull request yet. `push` is the same mode,
kept as an alias. On done, report `PR` and `STATUS`; next is `review <pr>`.

### `review <pr-number>`

Dispatch `reviewer <pr-number>`. Relay its question gates. On `APPROVAL: yes`, report it; next is `merge <pr>`. A
handoff (`OUTCOME: handoff`, `NEXT: implement <id>`) reports the findings and the developer as the next action. A
`Final` review with findings stops: report the findings in `NOTES`, the pull request link and the reviewer's `NEXT`.

### `merge <pr-number>`

Dispatch `deployer <pr-number>`. Report the deployment outcome, `STATUS`, and the story's removed worktree and local
branch. The card moves from `tracker.statuses.review` to `tracker.statuses.deploying` at the merge and ends in
`tracker.statuses.in_testing`, not Done: the QA and the move to Done are the user's (*Your QA*). A deployment still red after its
restarts leaves the story in `tracker.statuses.deploying` and the issue open; report the failing run and every attempt. A branch the
deployer could not delete is a block, reported with the branch name — never a done.

A deployer handoff is not a deployment: report `NEXT: review <pr>` (a mechanical conflict resolved — the head moved and
needs a review) or `NEXT: implement <id>` (a semantic conflict, nothing pushed — the author resolves it). The story
stays in `tracker.statuses.review`; no deployment run exists to report.

### `demo <story-id>`

Dispatch `presenter demo <story-id>` with the flags the user gave (`--viewport`, `--dry-run`, `--publish`). It runs
the app on this machine from the story's open pull request head, behind the profile's `demo.before` steps, replays the
plan's `manual` UI scripts (never an entry covered by tests) and posts the screenshots on the story: what its tester
reads to decide whether each criterion passes, **never a verification** — it ticks nothing, moves nothing and files
nothing, and its `NEXT` is always `none`. Report the comment URL, or for `--dry-run` the contact sheet's path
and that `demo <id> --publish` posts it; then the QA left to the user (*Your QA*). A *couldn't replay* in `NOTES` is
the user's to read: a script that cannot be followed is `revise <id>`, a product that does not do it is a bug they
file. A demo never blocks anything; besides this mode, only `ship` (and `ship-sprint`) dispatch the presenter, with
`demo.auto`. A published demo is a record on the `bir` branch (`.bir/demos/<story>/local/<run>/`), and a story keeps
one run there. There is no
`demo prune` any more: asked for one, say that demos are not pruned for now, and dispatch nothing.

### Your QA

There is no `qa <story-id>` mode any more: asked for one, say that QA is the user's, that `demo <story-id>` posts a
walkthrough of its manual scripts, then report what this section names for that story.

QA after a deployment is the user's, by hand, on purpose: no agent runs it. A story in `tracker.statuses.in_testing`
carries its `## QA` checklist, the deployer having ticked its `(covered by tests)` items. Report the unticked items
left — every item not ticked, whatever its suffix: one from a plan groomed before QA was manual (a `ui` or `api` entry)
has none and is the user's too — and the description's `**QA:**` link (under its `**Plan:**` line), where each script says where to start, what to do and what to see. On a failure,
the user files the bug (labelled `tracker.issue_labels.bug`, the failing entry under `## Failing QA` in its body, on the
board in `tracker.statuses.triaged`, blocking the story) and grooms it; once every
item is ticked, the user moves the story to `tracker.statuses.done`.

## Ship

`ship <story-id>` runs the phases in sequence, each in a fresh agent session. Resolve the start point first.

`--to-review` ends the chain at the reviewer's approval: where the routing below would dispatch the `deployer`, stop
instead and report `OUTCOME: staged` with `PR` and `STATUS: <tracker.statuses.review>`. Nothing else changes — the
routing, the review rounds and the gates are the same. A pull request already merged under `--to-review` is reported
staged too, without dispatching anyone, but with the story's actual `STATUS`: one in `tracker.statuses.deploying` has a
deployment left, so its `NEXT` is `merge <pr>`, which resumes it.

Read the story's status once, through the shared board snapshot (GHB-1), and the issue and pull request over REST
(GHB-2):

```bash
bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project>   # writes the cache, prints its path
bash ~/.bir/kit/scripts/gh-board.sh status <id>
gh api -X GET search/issues -f q='repo:<owner>/<repo> is:pr "<repository.story_ref with the id>" in:body' \
  --jq '.items[] | {number, state, merged_at}'
gh api repos/<owner>/<repo>/pulls/<pr>/reviews --jq '.[-1] | {body, commit_id, submitted_at}'
gh api repos/<owner>/<repo>/pulls/<pr> --jq .head.sha
gh api repos/<owner>/<repo>/issues/<pr>/comments --paginate \
  --jq '[.[] | select(.body | contains("ai-agent: deployer"))] | last | {body, createdAt: .created_at}'
```

A deployer handoff is the newest PR comment carrying the deployer's footer. It wins over a review only when its
`createdAt` is later than the review's `submitted_at` and the head has not moved since; with no review row, the handoff
cannot win. Otherwise the review rows below decide.

Replace the id in `repository.story_ref`. If the issue has no project item or more than one, or the search returns
several pull requests, stop and ask.

Route on the latest review's body and `commit_id`: `<Round n|Final> — Approved` on the head → deployer; `Final —
Changes requested` → stop, the cap is reached; `Round n — Changes requested (author)` on the head → developer, unless
the author already answered it (below) → reviewer; any other review whose head has moved since → reviewer.
The head is `gh api repos/<owner>/<repo>/pulls/<pr> --jq .head.sha`.

The author answered a review without a push when a review-thread reply or a PR comment carrying the developer's
footer (`ai-agent: developer`) is newer than the review's `submitted_at`:

```bash
gh api repos/<owner>/<repo>/pulls/<pr>/comments --paginate \
  --jq '[.[] | select(.body | contains("ai-agent: developer")) | .created_at] | max'
gh api repos/<owner>/<repo>/issues/<pr>/comments --paginate \
  --jq '[.[] | select(.body | contains("ai-agent: developer")) | .created_at] | max'
```

Resolve the start point in this order; the first row that matches wins:

| State | Start with |
|---|---|
| `tracker.statuses.in_testing` | report shipped and stop, with the QA left to the user (*Your QA*); the move to `tracker.statuses.done` is the user's |
| `tracker.statuses.done` | report done and stop |
| an issue with an open sub-issue (`sub_issues_summary`: `completed` below `total`) | stop; it is an epic: ship its stories (a shipped story's open sub-issue is a QA bug: the rows above report it first) |
| a merged pull request, with the story in `tracker.statuses.review` or `tracker.statuses.deploying` | `deployer` |
| a merged pull request in any other status | stop; the status and the merge disagree |
| `tracker.statuses.backlog` or `tracker.statuses.triaged` | stop; ask the user to run `groom <id>` |
| a closed pull request that is not merged | stop and ask |
| an open pull request whose latest review is `Final — Changes requested` | stop; the `review.rounds` rounds are spent, the user fixes and reruns `review <pr>` |
| an open pull request, with the story in `tracker.statuses.review`, whose latest deployer handoff is newer than the latest review with no commit since, `NEXT: review <pr>` | `reviewer` (the new head) |
| an open pull request, with the story in `tracker.statuses.review`, whose latest deployer handoff is newer than the latest review with no commit since, `NEXT: implement <id>` | `developer` (the conflict handoff) |
| an open pull request, with the story in `tracker.statuses.review`, whose latest review is `Round n — Changes requested (author)` on its head, answered by the author since (every finding rebutted, nothing pushed) | `reviewer` (the next round) |
| an open pull request, with the story in `tracker.statuses.review`, whose latest review is `Round n — Changes requested (author)` on its head | `developer` (address the review) |
| an open pull request, with the story in `tracker.statuses.review`, whose latest review is `<Round n|Final> — Approved` on its head | `deployer` (with `demo.auto`, the `presenter` first: *The demo before testing*) |
| an open pull request, with the story in `tracker.statuses.review` | `reviewer` |
| an open pull request with no review, with the story in `tracker.statuses.in_progress` | `developer` (resume at the checks: it opened the PR and stopped before moving the story to review) |
| an open pull request in any other status | stop; the status and the pull request disagree |
| no pull request, with the story in `tracker.statuses.ready` or `tracker.statuses.in_progress` | `developer`, after *Plan drift* |
| no pull request, with the story in `tracker.statuses.review` | `developer` (resume the push) |
| anything else | stop and ask |

Then follow each report's `NEXT`: developer `NEXT: review <pr>` → reviewer; reviewer `NEXT: implement <id>` →
developer; reviewer `NEXT: merge <pr>` → deployer (the demo first, below); deployer `NEXT: review <pr>` → reviewer; deployer
`NEXT: implement <id>` → developer (the conflict handoff); deployer `NEXT: none` ends the chain with the story in
`tracker.statuses.in_testing` and the QA left to the user (*Your QA*), provided the deployer's report shows the story's
worktree and local branch removed. A gate is relayed and the same session resumed; `blocked` stops the chain.

### The demo before testing

With `demo.auto: true` in the profile, the chain runs the demo on the approved head right before the merge, so the
story reaches testing with its screenshots: wherever the routing dispatches the `deployer` (a reviewer's `NEXT: merge
<pr>`, or the start-point table's approved head), dispatch `presenter demo <id>` first — unless the story already has
a presenter comment for this head:

```bash
gh api repos/<owner>/<repo>/issues/<id>/comments --paginate \
  --jq '[.[] | select(.body | contains("ai-agent: presenter")) | select(.body | contains(" head=<head> -->"))] | length'
```

Then dispatch the deployer, **whatever the presenter reported**: a demo never blocks the merge. Its comment URL, or
its `blocked` reason, goes in the report beside the QA left to the user. A new head (a conflict resolved, a new
round) approved again gets a new demo the same way: its comment supersedes the earlier one. `--to-review` stops before
the deployer, so it runs no demo. Without `demo.auto`, nothing here applies.

The main thread only orchestrates: no code, commit, push, review, merge or board edit.

## Report

Report the mode, the phases run, the outcome, the pull request and plan links, the story status, the unticked QA items left
and the plan's **QA:** link, the demo's comment (or why it failed) when the chain ran one, the story's
worktree/branch cleanup, and what is left for the user. Do not repeat the agents' tool output.

## Stop and ask

Stop instead of guessing when: the mode or id is missing; the profile is missing or its platform is not GitHub; an
agent is not registered; an agent is blocked; `ship` cannot resolve the status or finds several pull requests; a gate
needs the user's answer. Never guess a story or a pull request.

## Done when

The mode's agent reported `done` and the report names the next action — after a `merge`, that report also shows the
story's worktree and local branch removed — or the reviewer handed a pass to the developer and the chain is at the
developer, or with `--to-review` the reviewer approved and the report is `OUTCOME: staged`, or the chain stopped on
`blocked` (including a branch the deployer could not delete), on a `Final` review, or on a gate, and the user knows
why.
