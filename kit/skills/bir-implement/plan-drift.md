# Developer: plan drift

The developer follows this file on a story's first run (*1. Start* of
`SKILL.md`).
In a sprint, the `developer` follows it for `drift <id>`, before the story's
`implement` run.
It then reports the result as *A sprint's reads* of
`~/.bir/kit/agents/developer.md` says.

A plan is written against the default branch as it was at grooming.
Check that the code it plans on has not changed since.

## 1. Read the plan

Read the plan where its `**Plan:**` line points (`git fetch origin <branch>`,
`git show origin/<branch>:<path>`).

**Its base** is the `**Base:** <sha>` line.

A plan without one was groomed before the line existed.
Its base is the default branch's last commit before the plan's last commit on
its branch:

```bash
git rev-list -1 --before="$(git log -1 --format=%cI origin/<branch> -- <path>)" origin/<repository.default_branch>
```

**Its paths** are the paths the plan changes or stands on:

- every path in *File Structure*, the files it creates included;
- a path *Global Constraints* names as one the plan reads or relies on.

A path the plan names only to keep it unchanged is not one of its paths.
Examples are an **Untouched** or out-of-scope list, and "no other … changes".
A commit there changes nothing the plan stands on.

## 2. List the commits

Run `git fetch origin <repository.default_branch>`, then:

```bash
git log --format='%h %s' <base>..origin/<repository.default_branch> -- <paths>
```

## 3. Sort and act

If the command prints nothing, there is no drift. Carry on.

If it prints a commit, there is drift. Sort each commit first.

**A commit is expected** when both hold:

- it came from the merged pull request of a story that one of the plan's
  `**Builds on:**` lines names;
- that story merged on its plan.

The commit's pull request branch is
`gh api repos/<owner>/<repo>/commits/<sha>/pulls --jq '.[] | select(.merged_at) | .head.ref'`.
For that story, it is `branch.pattern` with its id.

To know whether the blocker merged on its plan, read its developer's `OFF_PLAN`
entries.
Look for an entry that names a step of the blocker's plan whose files the commit
touched.

- If there is such an entry, the blocker merged off its plan.
- If there is none, the blocker merged on its plan.

Why: the plan was written against the code as that blocker's plan leaves it
(`~/.bir/kit/skills/bir-groom/plan.md`, *What the plan stands on*).
A blocker that merges as planned adds the code the plan expects.

Only a sprint keeps a developer's `OFF_PLAN` entries.
They are in the sprint's events log, as its `phase.note` lines of
`kind=off-plan`.
The `Events:` line of the `drift <id>` prompt gives the log's path.
Outside a sprint, nothing shows the blocker merged on its plan, so its commits
are unexplained.

A commit from a story the plan's `**Overlaps:**` lines name is never expected.
Why: the plan did not build on its code; the analyst re-plans against it.

**Every commit expected.** Ask for no revision. Carry on.

- The plan's base and its `**Builds on:**` lines stay as they are.
- Why: the check runs once, and the blocker is still what the plan builds on.

**Any other commit.** The plan needs a revision, with this defect:

1. `The default branch moved under the plan since <base>:`.
2. The unexplained commits, one per line.
3. For a blocker that merged off its plan: `#<blocker> merged off its plan:`,
   then each of those `OFF_PLAN` entries, one per line. Why: the plan's steps
   may no longer fit what the blocker built instead.

Leave the expected commits out.
The analyst need not re-plan what its blocker's plan already said.

- On a story's first run, the developer reports `OUTCOME: gate`, `GATE: plan`,
  `NEXT: revise <id>`, with the defect in `NOTES`. It has moved nothing and
  created no worktree. Once the plan is revised, it carries on in *1. Start*.
- For `drift <id>`, the developer reports `revise`, with the defect. The sprint
  has the plan revised.

Do not ask the user to approve a drift revision.
The plan's intent is the same, and only the code under it changed.
The analyst gates on its own when the revision would change an acceptance
criterion.

## Stop and ask

- a base that is not an ancestor of the default branch;
- a plan whose paths cannot be read.

## Once per story

The check runs once, on the first run or for `drift <id>`.
These never repeat it:

- a sprint's `implement` run, whose prompt has the line `Drift: checked`;
- a resumed developer, after a plan revision included;
- a review round;
- a conflict handoff. The developer resolves a conflict at merge (its *Address a
  conflict handoff*).
