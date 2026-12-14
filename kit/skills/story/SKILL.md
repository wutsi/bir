---
name: story
description: Use to take a story through its lifecycle by orchestrating the analyst, developer, reviewer, deployer and tester agents - `groom <story-id>`, `revise <story-id>`, `implement <story-id>` (`push` is an alias), `review <pr-number>`, `merge <pr-number>`, `qa <story-id>`, `ship <story-id>` (`--to-review` stops at the approved pull request). Triggers on "groom story", "revise story plan", "implement story", "push story", "review story PR", "merge story PR", "qa story", "ship story" - not for a generic PR review.
---

# Story workflow

You orchestrate one story through its lifecycle. The agents own the work; you validate the argument, dispatch the
right agent, relay its gates and follow its report. You never implement, review, merge, push, edit the board or touch
git yourself.

**Arguments:** `$ARGUMENTS` is `<mode> <id>`. Modes: `groom <story-id>`, `revise <story-id> [<defect>]` (the defect in the user's words, when no agent gated),
`implement <story-id>`, `push <story-id>`
(an alias of `implement`), `review <pr-number>`, `merge <pr-number>`, `qa <story-id>`, `ship <story-id>`, `ship <story-id> --to-review`
(the chain stops at the approved pull request). If the mode or the id is missing, ask for it — never guess the story or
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
| `revise <story-id>` | `analyst` | `PLAN: <URL>`, `STATUS` unchanged, `NEXT: re-read the plan, then resume` (or `qa <id>`) |
| `implement <story-id>`, `push <story-id>` | `developer` | `NEXT: review <pr>` |
| `review <pr-number>` | `reviewer` | `APPROVAL: yes`, `NEXT: merge <pr>` — or `OUTCOME: handoff`, `NEXT: implement <id>` |
| `merge <pr-number>` | `deployer` | `STATUS: <tracker.statuses.in_testing>`, `NEXT: none` — or a handoff: `NEXT: review <pr>` (new head) or `NEXT: implement <id>` (semantic) |
| `qa <story-id>` | `tester` | `NEXT: your QA: …` (PASS), `NEXT: groom #<bug>` (FAIL) or `NEXT: revise <id> …` (INCONCLUSIVE) |
| `ship <story-id>` | `developer` → `reviewer` → `deployer` → `tester` (when QA is due) | the chain in *Ship* |
| `ship <story-id> --to-review` | `developer` → `reviewer` | `OUTCOME: staged`, `STATUS: <tracker.statuses.review>` |

`analyst` is dispatched for `groom` and `revise` only. `designer` is a child of the analyst (a story) or the product-manager (a PRD). Never dispatch it from this skill.

## Dispatch

- **Dispatch in the foreground.** Never set the subagent tool's background flag: the call returns the child's report,
  so this session cannot end its turn with a phase still running. Independent children of one step go in that same
  step, where they still run together. Background belongs to `ship-sprint`'s root alone.
- **A report is the completion signal.** `OUTCOME: done` while `NOTES` names a child still running is a parked
  session, not a finished phase: resume its session, never treat it as done. An idle child is not a finished child.
- Use the harness's subagent tool with the agent ID above (`analyst`, `developer`, `reviewer`, `deployer`, `tester`), passing the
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
  `OUTCOME`, `GATE`, `STORY`, `BRANCH`, `WORKTREE`, `PR`, `PLAN`, `PROTOTYPE`, `STATUS`, `APPROVAL`,
  `NEXT`, `NOTES`. Read that, never its tool transcript.
- `OUTCOME: done` — in `ship`, follow `NEXT`; in an explicit mode, report the result and stop.
- `OUTCOME: staged` — only under `--to-review`: report the pull request and the status, and stop; the merge is a later
  `merge <pr>`. `ship-sprint` stages its stories the same way, on its own routing.
- `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>` → the `revise` mode: a phase agent found a defect in the plan,
  which it may not edit. Show the user the defect in `NOTES` and ask whether to revise it. On yes, run the `revise` mode with that defect, then send the gated
  session `The plan is revised: re-read it from origin/<design.branch>, then carry on`; a harness that cannot resume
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

## Modes

### `groom <story-id>`

Grooming starts from `tracker.statuses.backlog` or `tracker.statuses.triaged`: dispatch `analyst <story-id>`. Relay its
question and prototype gates. On done, report `PLAN`, `PROTOTYPE` and `STATUS`; the next action is `implement <id>`.

### `revise <story-id> [<defect>]`

Changes the plan of a story already groomed: dispatch `analyst revise <story-id>` with the defect, from a `GATE: plan`
(its `NOTES`) or from the user's words; with neither, ask for it. The analyst accepts a story in
`tracker.statuses.ready`, `tracker.statuses.in_progress`, `tracker.statuses.review` or `tracker.statuses.in_testing`
(its `## QA` section only) and never moves it. A change to an acceptance criterion comes back as a `GATE: question`: relay
it, and resume with the answer. On done, report `PLAN` and what changed; the next action is the step that was waiting
(`NEXT`), or `qa <id>` for a story in testing. Under `ship`, a revision is part of a plan gate, not a start point.

### `implement <story-id>` and `push <story-id>`

Dispatch `developer <story-id>`. `push` is the same mode, kept as an alias. On done, report `PR` and `STATUS`; next is
`review <pr>`.

### `review <pr-number>`

Dispatch `reviewer <pr-number>`. Relay its question gates. On `APPROVAL: yes`, report it; next is `merge <pr>`. A
handoff (`OUTCOME: handoff`, `NEXT: implement <id>`) reports the findings and the developer as the next action. A
`Final` review with findings stops: report the findings in `NOTES`, the pull request link and the reviewer's `NEXT`.

### `merge <pr-number>`

Dispatch `deployer <pr-number>`. Report the deployment outcome, `STATUS`, and the story's removed worktree and local
branch. The card moves from `tracker.statuses.review` to `tracker.statuses.deploying` at the merge and ends in
`tracker.statuses.in_testing`, not Done: the QA and the move to Done are the user's. A deployment still red after its
restarts leaves the story in `tracker.statuses.deploying` and the issue open; report the failing run and every attempt. A branch the
deployer could not delete is a block, reported with the branch name — never a done.

A deployer handoff is not a deployment: report `NEXT: review <pr>` (a mechanical conflict resolved — the head moved and
needs a review) or `NEXT: implement <id>` (a semantic conflict, nothing pushed — the author resolves it). The story
stays in `tracker.statuses.review`; no deployment run exists to report.

### `qa <story-id>`

Dispatch `tester <story-id>`. Report its verdict line (`NOTES`), the report comment's link, any bug it filed and its
`NEXT`. The story stays in `tracker.statuses.in_testing`: the move to Done is the user's, after reading the report. A
blocked run (TEST not serving the change, a missing prerequisite with its install command) is reported as it is.
`qa` dispatches the tester even when the story was QA'd already: a re-run is the user's call. Only `ship` uses
*QA due* to decide.

**QA due.** A story is QA due when all of these hold:

- it is in `tracker.statuses.in_testing`;
- QA is on: a runner's base URL is set (`qa.ui.base_url`, `qa.api.base_url`, not empty);
- its plan on `design.branch` has a `## QA` section with at least one script a runner can check: an entry whose
  `type` is a runner kit file (`ui`, `api`) with its base URL set. An all-`covered` or all-`manual` plan is not due;
- no comment on the story, carrying the tester's footer (`ai-agent: tester`), starts with `QA — #<id>` and has
  `Tested <sha>` on its second line, with `<sha>` the story's merge commit or a later one.

The plan is the one the story links: its description's `**Plan:**` line, or, for a story groomed before that line
existed, the URL on the latest `Plan:` comment. Read it over REST only, never with git (this skill never touches git):

```bash
gh api repos/<owner>/<repo>/issues/<id> --jq .body                       # its **Plan:** line: the plan's path
gh api repos/<owner>/<repo>/issues/<id>/comments --paginate --jq '[.[] | select(.body | startswith("Plan: "))] | last | .body'   # no **Plan:** line
gh api "repos/<owner>/<repo>/contents/<plan-path>?ref=<design.branch>" --jq .content | base64 -d \
  | sed -n '/^## QA/,$p' | grep -E '^[[:space:]]*-?[[:space:]]*type:[[:space:]]*(ui|api)[[:space:]]*$'   # a runner type, each base URL set
gh api repos/<owner>/<repo>/pulls/<pr> --jq .merge_commit_sha
gh api repos/<owner>/<repo>/issues/<id>/comments --paginate \
  --jq '[.[] | select(.body | contains("ai-agent: tester")) | select(.body | startswith("QA — #<id>"))
        | .body | split("\n")[1] | capture("Tested (?<sha>[0-9a-f]{40})").sha]'
gh api repos/<owner>/<repo>/compare/<merge-sha>...<tested-sha> --jq .status   # identical or ahead: covered
```

The first one that fails is the reason QA is skipped: not in testing, QA off (no runner's base URL set), no
`## QA` section, nothing in it a runner can check, or already QA'd at `<sha>`. `ship` reports that reason.

## Ship

`ship <story-id>` runs the phases in sequence, each in a fresh agent session. Resolve the start point first.

`--to-review` ends the chain at the reviewer's approval: where the routing below would dispatch the `deployer`, stop
instead and report `OUTCOME: staged` with `PR` and `STATUS: <tracker.statuses.review>`. Nothing else changes — the
routing, the review rounds and the gates are the same. A pull request already merged under `--to-review` is reported
the same way, staged, without dispatching anyone.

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
| `tracker.statuses.in_testing`, QA due (*`qa <story-id>`*) | `tester` |
| `tracker.statuses.in_testing` | report shipped and stop, naming why QA was skipped (QA off, no `## QA` section, nothing in it a runner can check, or already QA'd at `<sha>`); the move to `tracker.statuses.done` is the user's |
| `tracker.statuses.done` | report done and stop |
| a merged pull request, with the story in `tracker.statuses.review` or `tracker.statuses.deploying` | `deployer` |
| a merged pull request in any other status | stop; the status and the merge disagree |
| `tracker.statuses.backlog` or `tracker.statuses.triaged` | stop; ask the user to run `groom <id>` |
| a closed pull request that is not merged | stop and ask |
| an open pull request whose latest review is `Final — Changes requested` | stop; the `review.rounds` rounds are spent, the user fixes and reruns `review <pr>` |
| an open pull request whose latest deployer handoff is newer than the latest review with no commit since, `NEXT: review <pr>` | `reviewer` (the new head) |
| an open pull request whose latest deployer handoff is newer than the latest review with no commit since, `NEXT: implement <id>` | `developer` (the conflict handoff) |
| an open pull request whose latest review is `Round n — Changes requested (author)` on its head, answered by the author since (every finding rebutted, nothing pushed) | `reviewer` (the next round) |
| an open pull request whose latest review is `Round n — Changes requested (author)` on its head | `developer` (address the review) |
| an open pull request whose latest review is `<Round n|Final> — Approved` on its head | `deployer` |
| an open pull request, with the story in `tracker.statuses.review` | `reviewer` |
| an open pull request with no review, with the story in `tracker.statuses.in_progress` | `developer` (resume at the checks: it opened the PR and stopped before moving the story to review) |
| an open pull request in any other status | stop; the status and the pull request disagree |
| no pull request, with the story in `tracker.statuses.ready` or `tracker.statuses.in_progress` | `developer` |
| no pull request, with the story in `tracker.statuses.review` | `developer` (resume the push) |
| anything else | stop and ask |

Then follow each report's `NEXT`: developer `NEXT: review <pr>` → reviewer; reviewer `NEXT: implement <id>` →
developer; reviewer `NEXT: merge <pr>` → deployer; deployer `NEXT: review <pr>` → reviewer; deployer
`NEXT: implement <id>` → developer (the conflict handoff); deployer `NEXT: none` → `tester <id>` when the story is QA due, provided the deployer's report shows the story's
worktree and local branch removed; otherwise the chain ends with the story in `tracker.statuses.in_testing`, the QA
left to the user and the skip reason reported. A tester `OUTCOME: done` ends the chain, whatever its verdict: its
`NEXT` (`your QA: …`, `groom #<bug>`, or `revise <id> …`) is the user's. A gate is relayed and the same session resumed; `blocked` stops the chain.

The main thread only orchestrates: no code, commit, push, review, merge or board edit.

## Report

Report the mode, the phases run, the outcome, the pull request and plan links, the story status, the QA verdict and
report link (or why QA was skipped), any QA bug, the story's
worktree/branch cleanup, and what is left for the user. Do not repeat the agents' tool output.

## Stop and ask

Stop instead of guessing when: the mode or id is missing; the profile is missing or its platform is not GitHub; an
agent is not registered; an agent is blocked; `ship` cannot resolve the status or finds several pull requests; a gate
needs the user's answer. Never guess a story or a pull request.

## Done when

The mode's agent reported `done` and the report names the next action — after a `merge`, that report also shows the
story's worktree and local branch removed; after a `ship` of a story that was QA due, the tester's report is the last
one — or the reviewer handed a pass to the developer and the chain is at the
developer, or with `--to-review` the reviewer approved and the report is `OUTCOME: staged`, or the chain stopped on
`blocked` (including a branch the deployer could not delete), on a `Final` review, or on a gate, and the user knows
why.
