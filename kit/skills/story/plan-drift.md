# Story: plan drift

Read before a story's first developer dispatch (`SKILL.md`, *Plan drift*), and by `ship-sprint` for the same check.

A plan is written against the default branch as it was at grooming. Before a story's first developer dispatch — a
story with no pull request, no branch on `origin` and no local branch or worktree (`git worktree list`), in
`tracker.statuses.ready` or `tracker.statuses.in_progress` —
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
   it (`~/.bir/kit/playbooks/analyst/plan.md`, *What the plan stands on*), so the blocker landing as planned is the plan's ground arriving, not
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
