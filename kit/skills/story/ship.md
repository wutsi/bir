# Story: the `ship` chain

Read for `ship <story-id>`. `ship-sprint` reads it for a story's start point and its routing. A section name in
*italics* is `SKILL.md`'s, unless it is a heading here.

`ship <story-id>` runs the phases in sequence, each in a fresh agent session. Resolve the start point first.

## `--to-review`

`--to-review` ends the chain at the reviewer's approval.

- Where the routing below would dispatch the `deployer`, stop instead.
- Report `OUTCOME: staged`, with `PR` and `STATUS: <tracker.statuses.review>`.
- Nothing else changes: the routing, the review rounds and the gates are the same.

A pull request already merged under `--to-review` is reported staged too.

- Dispatch no one.
- Report the story's actual `STATUS`.
- A story in `tracker.statuses.deploying` has a deployment left. Its `NEXT` is `merge <pr>`, which resumes it.

## Read the state

Read the story's status once, through the shared board snapshot (GHB-1). Read the issue and the pull request over
REST (GHB-2):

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

**The latest review** is the reviewer's: the last one whose body starts `Round <n> — ` or `Final — `.

- A human's review is not one.
- The empty review GitHub records for a thread reply is not one.
- `--paginate` runs `--jq` once per page. So every command here selects item by item and takes the last line.
  Never use `.[-1]`, `last` or `max` inside `--jq`.

**A deployer handoff** is the newest pull request comment carrying the deployer's footer.

- It wins over a review only when its `createdAt` is later than the review's `submitted_at`, and the head has not
  moved since.
- With no review row, the handoff cannot win.
- Otherwise the review rows below decide.

Replace the id in `repository.story_ref`. Stop and ask when:

- the issue has no project item, or more than one;
- the search returns several pull requests.

## Route on the latest review

Route on the latest review's body and `commit_id`. The head is `gh api repos/<owner>/<repo>/pulls/<pr> --jq .head.sha`.

| The latest review | Dispatch |
|---|---|
| `<Round n|Final> — Approved` on the head | the deployer |
| `Final — Changes requested` on the head | none: stop, the cap is reached |
| `Round n — Changes requested (author)` on the head | the developer; the reviewer when the author already answered it (below) |
| any other review whose head has moved since | the reviewer (after a `Final`, it starts a new count) |

**The author answered a review without a push** when one of these, carrying the developer's footer
(`ai-agent: developer`), is newer than the review's `submitted_at`:

- a review-thread reply;
- a pull request comment.

```bash
gh api repos/<owner>/<repo>/pulls/<pr>/comments --paginate \
  --jq '.[] | select(.body | contains("ai-agent: developer")) | .created_at' | sort | tail -n 1
gh api repos/<owner>/<repo>/issues/<pr>/comments --paginate \
  --jq '.[] | select(.body | contains("ai-agent: developer")) | .created_at' | sort | tail -n 1
```

## The start point

Resolve the start point in this order. The first row that matches wins.

| State | Start with |
|---|---|
| `tracker.statuses.in_testing` | report shipped and stop, with the QA left to the user (`SKILL.md`, *Your QA*); the move to `tracker.statuses.done` is the user's |
| `tracker.statuses.done` | report done and stop |
| an issue with an open sub-issue (`sub_issues_summary`: `completed` below `total`) | stop; it is an epic: ship its stories (a shipped story's open sub-issue is a QA bug: the rows above report it first) |
| a merged pull request, with the story in `tracker.statuses.review` or `tracker.statuses.deploying` | `deployer` |
| a merged pull request in any other status | stop; the status and the merge disagree |
| `tracker.statuses.backlog` or `tracker.statuses.triaged` | stop; ask the user to run `groom <id>` |
| a closed pull request that is not merged | stop and ask |
| an open pull request whose latest review is `Final — Changes requested` on its head | stop; the `review.rounds` rounds are spent, the user fixes and reruns `review <pr>` |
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

## Follow each report's `NEXT`

- developer `NEXT: review <pr>` → reviewer.
- reviewer `NEXT: implement <id>` → developer.
- reviewer `NEXT: merge <pr>` → deployer (the demo first, below).
- deployer `NEXT: review <pr>` → reviewer.
- deployer `NEXT: implement <id>` → developer (the conflict handoff).
- deployer `NEXT: none` → the chain ends, with the story in `tracker.statuses.in_testing` and the QA left to the user
  (*Your QA*). This holds only when the deployer's report shows the story's worktree and local branch removed.

A gate is relayed, and the same session resumed. `blocked` stops the chain.

The presenter is the exception. Its gate and its `blocked` are reported, never relayed or waited on (*The demo before
testing*).

### The demo before testing

With `demo.auto: true` in the profile, the chain runs the demo on the approved head right before the merge. So the
story reaches testing with its screenshots.

Wherever the routing dispatches the `deployer`, dispatch `presenter demo <id>` first. Those places are:

- a reviewer's `NEXT: merge <pr>`;
- the start-point table's approved head.

Skip the demo when the story already has a presenter comment for this head:

```bash
gh api repos/<owner>/<repo>/issues/<id>/comments --paginate \
  --jq '.[] | select(.body | contains("ai-agent: presenter")) | select(.body | contains(" head=<head> -->")) | .id' | wc -l
```

Then dispatch the deployer, **whatever the presenter reported**. A demo never blocks the merge.

- Its comment URL, its `blocked` reason or its gate's question goes in the report, beside the QA left to the user.
- A new head approved again (a conflict resolved, a new round) gets a new demo the same way. Its comment supersedes the
  earlier one.
- `--to-review` stops before the deployer, so it runs no demo.
- Without `demo.auto`, nothing here applies.
