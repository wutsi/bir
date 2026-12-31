---
name: bir-deploy
description: Use when the user says `bir-deploy <pr-number>` — merge the approved pull request of one bir story, wait for its deployment, then close the story and move it to testing. A failed deployment rolls back and reverts the merge. Never merges a head no review approved (`bir-review`), except that revert, and verifies nothing (`bir-ship`).
---

# Deploy

A story in testing is merged, deployed and closed.

## Entry: `bir-deploy <pr-number>`

One phase of `bir-ship`, on its own.

When you are **not** the `deployer` agent, you are the entry point.
Do not do the work yourself.

**Argument:** `$ARGUMENTS` is one pull request number.
If it is missing, ask for it.
Never guess it.

Then run the `merge <pr-number>` mode of the `bir-story` skill
(`~/.bir/kit/skills/bir-story/SKILL.md`).
It owns the dispatch of the `deployer`, the gates and the report.

When you **are** the `deployer`, the rest of this skill is your procedure.
Your agent file says what you report.

## Route

The story is the issue `repository.story_ref` names in the PR body.
Work from the branch's worktree when one exists (`git worktree list`).

| Story status | PR | Start at |
|---|---|---|
| `tracker.statuses.review` | open | 1. Gate |
| `tracker.statuses.deploying` | merged, with the deployer's `Rollback:` comment | Stop: report the failed deployment, the rollback and the revert; never run them twice |
| `tracker.statuses.review` or `tracker.statuses.deploying` | merged | 3. Deploy, with its merge commit: a resume |
| `tracker.statuses.deploying` | open | Stop: the status and the merge disagree |
| `tracker.statuses.in_testing` or `tracker.statuses.done` | any | Shipped: when its worktree or local branch is left, read the branch (`head.ref`) and run 4.4; then report `done` |
| any | closed, not merged | Stop and ask |
| any other | any | Stop and ask |

## 1. Gate

```bash
gh api repos/<owner>/<repo>/pulls/<pr>
gh api repos/<owner>/<repo>/pulls/<pr>/files --paginate
gh api repos/<owner>/<repo>/pulls/<pr>/reviews --paginate
gh api repos/<owner>/<repo>/issues/<pr>/comments --paginate
```

1. **Base.** The PR's base is `repository.default_branch`, where the deployment
   runs start. Another base → stop.
2. **Plan.** Read the story's body and comments, and the plan it links, where
   its link points.

   ```bash
   gh api repos/<owner>/<repo>/issues/<id>
   gh api repos/<owner>/<repo>/issues/<id>/comments --paginate
   ```

   - The body holds the `**Plan:**` line and the acceptance criteria.
   - The link is `…/blob/<branch>/<path>`. The branch is the `bir` branch, or
     the retired design branch for an older plan.
   - Run `git fetch origin <branch>`, then `git show origin/<branch>:<path>`.
   - When the plan has a `Spec:` line, read the spec it names, on the same
     branch.
   - A plan absent from the branch → stop.
3. **Approval.** The latest review approves the current head:

   ```bash
   gh api repos/<owner>/<repo>/pulls/<pr>/reviews --paginate \
     --jq '.[] | select(.body | test("^(Round [0-9]+|Final) — ")) | {state, body, commit_id}' | tail -n 1
   gh api repos/<owner>/<repo>/pulls/<pr> --jq .head.sha
   ```

   The latest review is the reviewer's: the last whose body starts
   `Round <n> — ` or `Final — `.
   - A human's review is not one.
   - The empty review GitHub records for a thread reply is not one.

   It approves the head when both hold:
   - its body starts `Round <n> — Approved` or `Final — Approved`;
   - its `commit_id` is the head's SHA.

   Its `state` may be `COMMENTED`.
   Why: GitHub refuses `APPROVE` on a PR its author opened, so the body is the
   marker.

   No approval, or a commit after it → hand off with `NEXT: review <pr-number>`.
   Never merge a head no review approved.
4. **Mergeable.** Run
   `gh api repos/<owner>/<repo>/pulls/<pr> --jq '{mergeable, mergeable_state}'`
   (REST, GHB-2).

   | The answer | Do |
   |---|---|
   | `mergeable: false`, or `mergeable_state: "dirty"` | the conflict playbook, before the checks |
   | `mergeable: null` | GitHub is still computing it: poll about 10 times, 15 seconds apart; still null → stop and ask |

5. **Ordered files.** Git reports no conflict when two branches add different
   files with the same version. Run this for each entry of `conflicts.ordered`:

   ```bash
   git fetch origin
   python3 ~/.bir/kit/scripts/ordered-files.py check --base origin/<repository.default_branch> \
     --head origin/<branch> --paths '<glob>' --version '<version>'
   ```

   - Repeat `--paths` for each glob of the entry.
   - Add `--any-order` when the entry has `increasing: false`.

   | The last line | Do |
   |---|---|
   | `clear` | the next entry, then the checks |
   | `collision` | the conflict playbook's *Hand off*, before the checks |
   | nothing, or a crash | blocked, with the script's output in `NOTES` |
6. **Checks.** Run `gh pr checks <pr> --watch`, until all are green.
   - An empty list counts as green only after a second look, 60 seconds later.
   - A red check → `gh run view <run-id> --log-failed`, report it, and stop.
7. **Re-read.** Read the head and the latest review again. If either changed
   during the wait, start this section again. Then run step 5 again. Why:
   another pull request may have merged during the wait.

## 2. Merge

```bash
gh pr merge <pr> --<merge_method> --match-head-commit <approved-sha>
gh api repos/<owner>/<repo>/pulls/<pr> --jq .merge_commit_sha
```

`--match-head-commit` makes GitHub refuse the merge if the head moved.
So the approval stays exact.

- A null merge commit after a short retry → blocked.
- A merge refused for a conflict with the default branch → the conflict
  playbook, once.
- A merge refused for any other reason, branch protection included → blocked.

## 3. Deploy

1. Run `gh-board.sh set-status <id> "<tracker.statuses.deploying>"`. This is the
   only status move before the close.
   A story that never merged stays in review.

   Then run `python3 ~/.bir/kit/scripts/contradictions.py merged <id>`. It opens
   what the agents logged for this story
   (`~/.bir/kit/references/README.md`, *The contradictions log*).
   If it fails, give its error in `NOTES`, and carry on.
2. Wait for the runs the merge commit started:

   ```bash
   python3 ~/.bir/kit/scripts/deploy-runs.py watch --sha <merge-sha> --pr <pr> \
     --workflows "<deployment.workflows, comma-separated>" --restarts <deployment.restarts> \
     --footer "<attribution footer>"
   ```

   `--max-wait` (minutes, 120 by default) bounds the wait for one run, its
   restarts included.

   It restarts a `failure` or `timed_out` run within its cap, and comments on
   the PR for each restart.

   Act on its last line:

   | The last line | Do |
   |---|---|
   | `green <links>` | → 4. Close |
   | `none` | → 4. Close, with "No deployment run started": the merge started no workflow |
   | `red <url> <conclusion> attempt=<n> restarts=<k>` | → *A red run: roll back and revert*, below |
   | `unstable` | blocked: the set of runs never settled, or a workflow in `deployment.workflows` never started (it must run on every merge) |
   | `red <url> timeout …` | blocked: the run did not finish in time (a deployment waiting for a manual approval, say); the story stays in `tracker.statuses.deploying`, and `merge <pr-number>` resumes here once it has |
   | `blocked comment-failed <url>` | blocked: the restart comment could not be posted |
   | any other last line, or a crash | blocked, with the script's output in `NOTES` |

   **A red run: roll back and revert.**
   The deployment run is still red after its restarts.
   The story stays in `tracker.statuses.deploying`, and the issue open.
   Do these steps in order, then report `OUTCOME: blocked`.
   Post the pull request comment of step 3 before you report, even when a
   later step stopped.

   1. **Roll back.** Read the story's plan if you have not read it in this
      session (`1. Gate` step 2).
      Map its *File Structure* paths to components as `~/.bir/kit/PROFILE.md`
      says, with the components that depend on them.
      For each of those components, in profile order, when it sets
      `components[].rollback`, run the command in the repository clone.
      Record each exit status and its last lines, or `no rollback command`.
      A failed command does not stop the others, or the revert.
   2. **Revert.** Open the revert pull request at once:

      ```bash
      gh pr revert <pr> --title "Revert #<pr>" \
        --body $'Reverts #<pr> after its deployment failed: <failed run URL>\n\n<attribution footer>'
      ```

      - It prints the revert pull request's URL. Read its number from the URL.
      - Keep `Refs #<story-id>` out of its body: it must not match the story's
        pull requests.
      - Wait for its checks as in 1. Gate step 6. A red check stops the revert:
        leave the revert pull request open and report it.
      - Read its head, then merge it without a review. It is the exact inverse
        of the approved merge, and the user's standing instruction for a
        failed deployment:

        ```bash
        gh api repos/<owner>/<repo>/pulls/<revert-pr> --jq .head.sha
        gh pr merge <revert-pr> --<merge_method> --match-head-commit <revert-head-sha>
        ```

      - A failed `gh pr revert`, a refused merge, or a null merge commit stops
        the revert: report what it left, and never write a manual revert.
      - Read the revert's merge commit, then wait for its deployment:

        ```bash
        gh api repos/<owner>/<repo>/pulls/<revert-pr> --jq .merge_commit_sha
        python3 ~/.bir/kit/scripts/deploy-runs.py watch --sha <revert-merge-sha> \
          --pr <revert-pr> --workflows "<deployment.workflows, comma-separated>" \
          --restarts 0 --footer "<attribution footer>"
        ```

        Record its links. A revert deployment that is not green stops the
        report; never roll back or revert a second time.
   3. **Comment and report.** Comment on the pull request and the story with
      the failed run, the rollback result and the revert links.
      Start the pull request comment with `Rollback:`.
      Report `OUTCOME: blocked`, `STATUS: <tracker.statuses.deploying>`,
      `APPROVAL: yes`, `NEXT: bir-investigate <the failure>`, and the links in
      `NOTES`. A revert that did not merge reports `NEXT: -` and its open pull
      request in `NOTES`.

## 4. Close

Only once every selected run is green.

A resume skipped the gate.
So read the story's branch first:
`gh api repos/<owner>/<repo>/pulls/<pr> --jq .head.ref`.

1. **Close the issue:**
   `gh issue close <id> --comment $'<PR link>\n\nDeployed: <run links>\n\n<attribution footer>'`.
   - Write `No deployment run started` when none.
   - Quote it with `$'…'`, so the `\n` are line breaks.
2. **Tick the covered criteria:**
   `python3 ~/.bir/kit/scripts/qa-checklist.py tick-covered <id>`.
   - It ticks only the `- [ ] AC<n> — <title>` items marked
     ` (covered by tests)`, whose tests the merged PR carries.
   - A non-zero exit, or any other output, does not stop the close.
   - Then name the unticked items (its `unticked …` line) in `NOTES`. The user
     ticks them.
3. **Move the story:**
   `gh-board.sh set-status <id> "<tracker.statuses.in_testing>"`. The story is
   not Done: the `tester` or the user checks its `manual` QA items next.
4. **Clean up**, from the main worktree, not from inside the story's:
   `bash ~/.bir/kit/scripts/story-cleanup.sh <branch>`.

   Any non-zero exit is a stop:

   | Exit | Means |
   |---|---|
   | 2 | a dirty worktree |
   | 3 | the branch survives |
   | 4 | not run from the main worktree |

   Report the branch, and the worktree that holds it.
   Never report `done` while the local branch exists.
