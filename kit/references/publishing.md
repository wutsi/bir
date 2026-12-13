# Publishing to the default branch

Three steps put a commit on `repository.default_branch` without a story pull request: the `analyst`'s prototype files,
PRD §9 delta row and `MEMORY.md` lesson (*Publish*), the `product-manager`'s PRD folder and index (*Publish*), and
`slice`'s PRD index and §11 line (*File*). Plans are not among them: they go to `design.branch`, which is never merged
and never protected.

The profile's `docs.publish` says how, `pr` when absent:

| `docs.publish` | The step |
| --- | --- |
| `pr` (default) | pushes the commit's own branch and opens a pull request against `repository.default_branch`; a person merges it. It works whatever the branch's protection, and the diff gets the repository's checks and code owners like any other change. |
| `push` | pushes the commit to `repository.default_branch`, for a repository without that review. The GitHub identity the agents work under must be allowed to: the branch is unprotected, or a ruleset lets that identity bypass it. The bypass covers every agent, since they share the identity (`harnesses.md`, *What holds where*). |

## Which steps wait for the merge

Only a step whose later work needs the commit on the default branch gates; the others open the pull request, say so in
their report and carry on.

| Step | Gates? | Why |
| --- | --- | --- |
| `product-manager`'s PRD folder and index | yes | `slice` and the analyst read the PRD from the default branch |
| `analyst`'s commit with a prototype or a PRD §9 row | yes | the developer branches from `origin/<default>` and needs the prototype there |
| `analyst`'s commit with only a `MEMORY.md` lesson | no | nothing waits on a lesson |
| `slice`'s PRD index and §11 line | no | the epic and its stories exist already; the link back can merge later |

## `push`

Before the first push, read `gh api repos/<owner>/<repo>/branches/<repository.default_branch> --jq .protected`. `false`:
push. `true`: the identity may still have a bypass, so try the push — it is the test. A rejection that names a
protected branch, a ruleset or a required pull request (`GH006`, `GH013`, "protected branch hook declined") is a stop,
never a rebase, a retry or a workaround: end with `OUTCOME: gate`, `GATE: question` and in `NOTES` say that the default
branch refuses direct pushes and that `docs.publish: pr` in the profile (or a bypass for this identity) fixes it. The
commit stays in its worktree for the resume. Any other rejection (a non-fast-forward) keeps its step's own retry rule.

## `pr`

1. Push the worktree's branch as it is (`git push -u origin HEAD`), never the default branch, never forced.
2. `gh pr create --base <repository.default_branch>`: a conventional-commit title, a body naming what the commit adds
   and the story or PRD it belongs to (`Refs #<id>`, never `Closes`), the attribution footer. Never merge it, and never
   enable auto-merge.
3. A step that gates (the table above) ends the run with `OUTCOME: gate`, `GATE: question`, `PR: <number>`, the worktree
   as `WORKTREE`, and in `NOTES`: merge the pull request, then answer `merged`. Nothing that depends on the commit being
   on the default branch (the story moving to ready, the index row read by the next agent) happens before that. A step
   that does not gate names the pull request in its report (`PR`, and `NOTES`) and carries on; its worktree and local
   branch are removed as usual, since the branch is on the remote.
4. On the resume of a gated step, `gh pr view <pr> --json state,mergedAt`. Merged: `git fetch origin`, carry on with the rest of the
   step, then remove the worktree and its local branches as the step says. Still open: ask again. Closed unmerged: stop
   and report.
