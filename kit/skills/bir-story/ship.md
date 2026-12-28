# Story: the `ship` chain

Read for `ship <story-id>`.
`bir-ship-sprint` reads it for a story's start point and its routing.
A section name in *italics* is `SKILL.md`'s, unless it is a heading here.

`ship <story-id>` runs the phases in sequence, each in a fresh agent session.
Resolve the start point first.

## `--to-review`

`--to-review` ends the chain at the reviewer's approval.

- Where the routing below would dispatch the `deployer`, stop instead.
- Report `OUTCOME: staged`, with `PR` and `STATUS: <tracker.statuses.review>`.
- Nothing else changes: the routing, the review rounds and the gates are the
  same.

If the pull request is already merged under `--to-review`, report it as staged
too.

- Dispatch no one.
- Report the story's actual `STATUS`.
- A story in `tracker.statuses.deploying` has a deployment left. Its `NEXT` is
  `merge <pr>`, which resumes it.

## Read the state

Read the story's status once, through the shared board snapshot (GHB-1).
Read the issue and the pull request over REST (GHB-2):

```bash
bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project>   # writes the cache, prints its path
bash ~/.bir/kit/scripts/gh-board.sh status <id>
gh api -X GET search/issues -f q='repo:<owner>/<repo> is:pr "<repository.story_ref with the id>" in:body' \
  --jq '.items[] | {number, state, merged_at}'
gh api repos/<owner>/<repo>/pulls/<pr>/reviews --paginate \
  --jq '.[] | select(.body | test("^(Round [0-9]+|Final) — ")) | {body, commit_id, submitted_at}' | tail -n 1
gh api repos/<owner>/<repo>/pulls/<pr> --jq .head.sha
gh api repos/<owner>/<repo>/issues/<pr>/comments --paginate \
  --jq '.[] | select(.body | contains("ai-agent: deployer")) | {body, createdAt: .created_at}' | tail -n 1
```

**The latest review** is the reviewer's: the last one whose body starts
`Round <n> — ` or `Final — `.

- A human's review is not one.
- The empty review GitHub records for a thread reply is not one.
- `--paginate` runs `--jq` once per page. So every command here selects item by
  item and takes the last line.
  Never use `.[-1]`, `last` or `max` inside `--jq`.

**A deployer handoff** is the newest pull request comment carrying the
deployer's footer.

- It wins over a review only when its `createdAt` is later than the review's
  `submitted_at`, and the head has not moved since.
- With no review row, the handoff cannot win.
- Otherwise the review rows below decide.

Replace the id in `repository.story_ref`. Stop and ask when:

- the issue has no project item, or more than one;
- the search returns several pull requests.

## Route on the latest review

Route on the latest review's body and `commit_id`.
The head is `gh api repos/<owner>/<repo>/pulls/<pr> --jq .head.sha`.

| The latest review | Dispatch |
|---|---|
| `<Round n|Final> — Approved` on the head | the deployer |
| `Final — Changes requested` on the head | none: stop, the cap is reached |
| `Round n — Changes requested (author)` on the head | the developer, always (below) |
| any other review whose head has moved since | the reviewer (after a `Final`, it starts a new count) |

The developer judges whether its pass is done.
Its own start table checks that every finding has its answer.

- If every finding has an answer, it reports `OUTCOME: done`,
  `NEXT: review <pr-number>`. The chain goes to the reviewer.
- If a finding has no answer, it addresses that finding.
- Why: an interrupted rebuttal pass must not reach the reviewer with findings
  unanswered.

## The start point

Resolve the start point in this order. The first row that matches wins.

| State | Start with |
|---|---|
| `tracker.statuses.in_testing`, the story's local branch or worktree still there (`git worktree list`, `git branch --list <branch>`) | `deployer` (`merge <pr>`): its own route retries the cleanup |
| `tracker.statuses.in_testing`, and *The tester* says to dispatch it | `tester` |
| `tracker.statuses.in_testing` | report shipped and stop, with the verdict of the tester's last comment and the QA left to the user (`SKILL.md`, *Your QA*) |
| `tracker.statuses.done` | report done and stop |
| an issue with an open sub-issue (`sub_issues_summary`: `completed` below `total`) | stop; it is an epic: ship its stories (a shipped story's open sub-issue is a QA bug: the rows above report it first) |
| a merged pull request, with the story in `tracker.statuses.review` or `tracker.statuses.deploying` | `deployer` |
| a merged pull request in any other status | stop; the status and the merge disagree |
| `tracker.statuses.backlog` or `tracker.statuses.triaged` | stop; ask the user to run `bir-groom <id>` |
| a closed pull request that is not merged | stop and ask |
| an open pull request whose latest review is `Final — Changes requested` on its head | stop; the `review.rounds` rounds are spent, the user fixes and reruns `review <pr>` |
| an open pull request, with the story in `tracker.statuses.review`, whose latest deployer handoff is newer than the latest review with no commit since, `NEXT: review <pr>` | `reviewer` (the new head) |
| an open pull request, with the story in `tracker.statuses.review`, whose latest deployer handoff is newer than the latest review with no commit since, `NEXT: implement <id>` | `developer` (the conflict handoff) |
| an open pull request, with the story in `tracker.statuses.review`, whose latest review is `Round n — Changes requested (author)` on its head | `developer` (address the review, or report its pass done) |
| an open pull request, with the story in `tracker.statuses.review`, whose latest review is `<Round n|Final> — Approved` on its head | `deployer` |
| an open pull request, with the story in `tracker.statuses.review` | `reviewer` |
| an open pull request with no review, with the story in `tracker.statuses.in_progress` | `developer` (resume at the checks: it opened the PR and stopped before moving the story to review) |
| an open pull request in any other status | stop; the status and the pull request disagree |
| no pull request, with the story in `tracker.statuses.ready` or `tracker.statuses.in_progress` | `developer`, after *Plan drift* |
| no pull request, with the story in `tracker.statuses.review`, its branch on `origin` | `developer` (resume the push) |
| no pull request, with the story in `tracker.statuses.review`, no branch on `origin` | stop and ask |
| anything else | stop and ask |

## Follow each report's `NEXT`

| The report | Do |
|---|---|
| developer `NEXT: review <pr>` | dispatch the reviewer |
| reviewer `NEXT: implement <id>` | dispatch the developer |
| reviewer `NEXT: merge <pr>` | dispatch the deployer |
| deployer `NEXT: review <pr>` | dispatch the reviewer |
| deployer `NEXT: implement <id>` | dispatch the developer (the conflict handoff) |
| deployer `NEXT: none` | *The tester*, below |
| tester, `OUTCOME: done` | end the chain, as below |

Go on from the deployer only when its report shows the story's worktree and
local branch removed.

**The chain ends** with the story in one of these:

- `tracker.statuses.done`, when the tester moved it there;
- `tracker.statuses.in_testing`, with what is left to the user (*Your QA*).

Relay each gate, and resume the same session. On `blocked`, stop the chain.

## The tester

The `tester` verifies the deployed story, ticks what passed, and moves a fully
verified story to `tracker.statuses.done`.
Dispatch it as `tester <story-id>`.

**An environment is configured** when the profile has `environment.test.urls` or
`environment.sandbox`.

**No environment is needed** when both hold:

- the script below prints `manual=0`: every criterion is covered by tests;
- the issue does not have the label `tracker.issue_labels.bug`. Why: the tester
  replays a bug's reproduction.

`manual=unknown` is not 0.

Read what is left for the tester:

```bash
python3 ~/.bir/kit/scripts/qa-checklist.py state <id>   # none|pending|applied|ready unticked=<n> manual=<n>, or unknown
```

| The word | Dispatch the tester |
|---|---|
| `ready` | yes |
| `none` or `pending` | when an environment is configured, or when none is needed |
| `applied` | no |
| `unknown` | no: stop, and report that GitHub could not be read |

- The rule is the same after the deployer's `done` and from the start-point
  table.
- It holds even when `unticked` is 0. Why: a story whose tester was blocked must
  be verified when the user runs `bir-ship <id>` again.
- In a sprint, treat `unknown` as a tester's `blocked`. It never stops the run.
- If an environment is needed and none is configured, end the chain. Say that
  nothing was verified, because the profile has neither
  `environment.test.urls` nor `environment.sandbox`.

| The tester reports | Do |
|---|---|
| `OUTCOME: done` | end the chain, whatever the verdicts. Report its `STATUS`, its `NEXT`, the count of each verdict and the comment's URL |
| `OUTCOME: blocked` | stop the chain. Say that the story is deployed and not verified, why, and that `bir-ship <id>` tries again |
