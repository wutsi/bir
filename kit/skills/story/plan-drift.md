# Story: plan drift

Read before a story's first developer dispatch (`SKILL.md`, *Plan drift*). `ship-sprint` reads it for the same check.

A plan is written against the default branch as it was at grooming. Check that the code it plans on has not changed
since.

**When.** Before a story's first developer dispatch. That is a story with all of these:

- no pull request;
- no branch on `origin`;
- no local branch or worktree (`git worktree list`);
- a status of `tracker.statuses.ready` or `tracker.statuses.in_progress`.

## 1. Read the plan

Read the plan where its `**Plan:**` line points (`git fetch origin <branch>`, `git show origin/<branch>:<path>`).

**Its base** is the `**Base:** <sha>` line.

A plan without one was groomed before the line existed. Its base is the default branch's last commit before the plan's
last commit on its branch:

```bash
git rev-list -1 --before="$(git log -1 --format=%cI origin/<branch> -- <path>)" origin/<repository.default_branch>
```

**Its paths** are the paths the plan changes or stands on:

- every path in *File Structure*, the files it creates included;
- a path *Global Constraints* names as one the plan reads or relies on.

A path the plan names only to keep it unchanged is not one of its paths. Examples are an **Untouched** or
out-of-scope list, and "no other … changes". A commit there changes nothing the plan stands on.

## 2. List the commits

Run `git fetch origin <repository.default_branch>`, then:

```bash
git log --format='%h %s' <base>..origin/<repository.default_branch> -- <paths>
```

## 3. Sort and act

If the command prints nothing, there is no drift. Dispatch the developer.

If it prints a commit, there is drift. Sort each commit first.

**A commit is expected** when both hold:

- it came from the merged pull request of a story that one of the plan's `**Builds on:**` lines names;
- that story merged on its plan.

The commit's pull request branch is
`gh api repos/<owner>/<repo>/commits/<sha>/pulls --jq '.[] | select(.merged_at) | .head.ref'`. For that story, it is
`branch.pattern` with its id.

To know whether the blocker merged on its plan, read its developer's `OFF_PLAN` entries. Look for an entry that names a
step of the blocker's plan whose files the commit touched.

- If there is such an entry, the blocker merged off its plan.
- If there is none, the blocker merged on its plan.

Why: the plan was written against the code as that blocker's plan leaves it
(`~/.bir/kit/playbooks/analyst/plan.md`, *What the plan stands on*). A blocker that merges as planned adds the code the
plan expects.

Only a sprint keeps a developer's `OFF_PLAN` entries. They are in `ship-sprint`'s events log, as its `phase.note` lines
of `kind=off-plan`. Outside a sprint, nothing shows the blocker merged on its plan, so its commits are unexplained.

**Every commit expected.** Do not revise. Dispatch the developer.

- The plan's base and its `**Builds on:**` lines stay as they are.
- Why: the check runs once, and the blocker is still what the plan builds on.

**Any other commit.** Dispatch `analyst revise <id>` with this defect:

1. `The default branch moved under the plan since <base>:`.
2. The unexplained commits, one per line.
3. For a blocker that merged off its plan: `#<blocker> merged off its plan:`, then each of those `OFF_PLAN` entries,
   one per line. Why: the plan's steps may no longer fit what the blocker built instead.

Leave the expected commits out. The analyst need not re-plan what its blocker's plan already said.

Do not ask the user to approve a drift revision. The plan's intent is the same, and only the code under it changed. The
analyst gates on its own when the revision would change an acceptance criterion.

| The analyst | Do |
|---|---|
| a gate | relay it |
| `done` with `NEXT: plan unchanged` (the user refused the criteria change) | stop and report: the plan no longer fits the code |
| `done` with any other `NEXT` (`NEXT: implement <id>` included) | dispatch the developer |

## Stop and ask

- a base that is not an ancestor of the default branch;
- a plan whose paths cannot be read.

## Once per first dispatch

The check runs once per first dispatch. These never repeat it:

- a resumed developer;
- a review round;
- a conflict handoff. The developer resolves a conflict at merge (its *Address a conflict handoff*).
