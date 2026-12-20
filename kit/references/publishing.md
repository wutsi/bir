# Publishing to the default branch

One step puts a commit on `repository.default_branch` without a story pull request: the `analyst`'s standing prototype
files, for a UI story with no PRD (*Publish*). PRDs, their prototypes and index, and plans are not among them: they are
records on the `bir` branch, published by `kit/scripts/record.py`, which is never merged and never protected
([`records.md`](records.md)).

The profile's `docs.publish` says how, `push` when absent:

| `docs.publish` | The step |
| --- | --- |
| `push` | pushes the commit to `repository.default_branch`. The GitHub identity the agents work under must be allowed to: the branch is unprotected, or a ruleset lets that identity bypass it. The bypass covers every agent, since they share the identity (`harnesses.md`, *What holds where*). |
| `pr` | pushes the commit's own branch and opens a pull request against `repository.default_branch`; a person merges it. Use it when the default branch is protected and the identity has no bypass. |

## `push`

Before the first push, read `gh api repos/<owner>/<repo>/branches/<repository.default_branch> --jq .protected`. `false`:
push. `true`: the identity may still have a bypass, so try the push — it is the test. A rejection that names a
protected branch, a ruleset or a required pull request (`GH006`, `GH013`, "protected branch hook declined") is a stop,
never a rebase, a retry or a workaround: end with `OUTCOME: gate`, `GATE: question` and in `NOTES` say that the default
branch refuses direct pushes and that `docs.publish: pr` in the profile (or a bypass for this identity) fixes it,
the line ending `→ wait: a repository setting only the user can change` (`agent-report.md`), so an unattended sprint
never assumes it. The
commit stays in its worktree for the resume. Any other rejection (a non-fast-forward) keeps its step's own retry rule.

## `pr`

1. Push the worktree's branch as it is (`git push -u origin HEAD`), never the default branch, never forced.
2. `gh pr create --base <repository.default_branch>`: a conventional-commit title, a body naming what the commit adds
   and the story or PRD it belongs to (`Refs #<id>`, never `Closes`), the attribution footer. Never merge it, and never
   enable auto-merge.
3. End the run with `OUTCOME: gate`, `GATE: question`, `PR: <number>`, the worktree as `WORKTREE`, and in `NOTES`: merge
   the pull request, then answer `merged` — the line ending `→ wait: a person merges it`, so an unattended sprint
   never assumes it (`agent-report.md`). Nothing that depends on the commit being on the default branch (the story
   moving to ready) happens before that.
4. On the resume, `gh api repos/<owner>/<repo>/pulls/<pr> --jq '{state, merged_at}'`. Merged: `git fetch origin`, carry on with the rest of the
   step, then remove the worktree and its local branches as the step says. Still open: ask again. Closed unmerged: stop
   and report.
