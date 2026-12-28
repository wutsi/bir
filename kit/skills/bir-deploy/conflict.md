# Deployer: conflict resolution

The deployer runs this playbook only for a head a review approved (its gate's
check), in one of these cases:

- the PR is not mergeable (`mergeable: false`, or `mergeable_state: "dirty"`);
- a merge was refused for a conflict with the default branch.

A version collision (the gate's *Ordered files*) goes straight to **Hand off**.
The deployer never renumbers a file.

A conflict never lets the deployer touch a head no review approved.

## 1. Count the passes

The branch on `origin` is the ledger, never the local branch.
Why: the local branch may be missing (its worktree removed, a sprint resumed
elsewhere) or behind, and would count too few.

`<max>` is the profile's `deployment.conflict_passes` (2 when absent).

```bash
git fetch origin
git rev-parse --verify -q origin/<branch>    # missing → stop and ask: there is nothing to count
git log --format=%B origin/<repository.default_branch>..origin/<branch> | grep -c '^Conflict-Pass: [0-9]\+/[0-9]\+' || true
```

`<max>` passes already on the PR, or `<max>` is 0 → **Hand off**.

## 2. Try the merge

Work in the story's worktree (`git worktree list`).
When it is gone, run `git worktree add <story-worktree-path> <branch>`, at the
path it had or the repository's worktree convention.

Check the worktree's head before the merge:

```bash
git rev-parse HEAD origin/<branch>
```

| The worktree's `HEAD` | Do |
|---|---|
| equals `origin/<branch>` and the approved head SHA | merge |
| only behind `origin/<branch>`, which equals the approved head SHA | `git merge --ff-only origin/<branch>`, then merge |
| anything else | stop and ask |

Why: a worktree behind gets its push rejected, and one ahead would push
unreviewed commits.

```bash
git merge --no-commit origin/<repository.default_branch>
```

| The merge | Do |
|---|---|
| already up to date | back to the gate; no pass is used; GitHub still reporting a conflict the second time → stop and ask |
| no conflict, but it brought changes (GitHub's merge state was stale) | `git merge --abort`, leave the worktree clean, and go back to the gate, which reads the merge state again; no pass is used; GitHub still reporting a conflict the second time → stop and ask |

Merge, never rebase.
The author's commits are not rewritten, and the push is never forced.

## 3. Classify every conflicted path

The allowlist is closed:

- A path matching the profile's `conflicts.generated` takes
  `origin/<repository.default_branch>`'s copy. Why: CI regenerates it on the
  default branch.
- Nothing else. `AGENTS.md` prose, source, tests, templates, migrations,
  workflows and build files are semantic, even when the edit looks small.

These are semantic → `git merge --abort`, then **Hand off**:

- a path outside the allowlist;
- an allowlisted file with a hunk outside its class.

## Resolve

`<n>` is this pass's number: 1 for the first resolution on the PR, 2 for the
second.

```bash
git add <resolved paths>
git commit -m "chore: merge <repository.default_branch> into <branch>" \
  -m "Conflict-Pass: <n>/<max>" -m "<co-author trailer>
AI-Agent: deployer
AI-Harness: <id>
AI-Model: <provider/model>"
git push origin <branch>
```

Push the story's branch only, never the default branch.

Comment on the PR, with the attribution footer:

- the resolved files;
- the pass number;
- `NEXT: review <pr-number>`.

Then end the run.
Why: the head moved, so the approval no longer covers it.
Never merge in this run.

Report `OUTCOME: handoff`, `APPROVAL: no`, `STATUS: <tracker.statuses.review>`,
`NEXT: review <pr-number>`.

## Hand off

1. Run `git merge --abort` if a merge is in progress. Leave the worktree clean.
2. Comment on the PR, with the attribution footer:
   - the conflicting paths, the script's `taken` and `behind` lines, or
     `budget spent: <n>/<max>`;
   - `git merge --no-commit origin/<repository.default_branch>`, for the author;
   - `NEXT: implement <id>`.
3. Report `OUTCOME: handoff`, `APPROVAL: no`,
   `STATUS: <tracker.statuses.review>`, `NEXT: implement <id>`. Put the semantic
   paths, the colliding files, or the spent budget, in `NOTES`.

Nothing is pushed, and no pass is used.

**A comment that cannot be posted**, in either case, is `OUTCOME: blocked`, with
the reason.
Why: the comment is the handoff the orchestrator resumes from.
