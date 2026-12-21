# Developer: address a conflict handoff

The developer runs this playbook on the resume, when the latest review is `<Round n|Final> — Approved` on the head and
the deployer's handoff comment is newer than it. Section names below are `developer.md`'s.

Reached on the resume when the latest review is `<Round n|Final> — Approved` on the head and the deployer's handoff
comment is newer than it (its `createdAt` against the review's `submittedAt`). The deployer resolved what it could and
left you the rest; nothing is pushed. The story stays in `tracker.statuses.review`.

1. Work in the story's worktree: `git fetch origin`, then `git merge origin/<repository.default_branch>`.
2. Resolve every conflict under *2. Implement*'s rules — the plan is the authority for what each side meant; a semantic choice the
   plan does not settle is your judgment, recorded in the merge commit's body. Build and test the resolution; never
   trust a textual merge.
3. Commit `chore: merge <default_branch> into <branch>` (attribution trailers), run *4. Push and open the PR*'s push gate exactly as for any
   push, push, and wait for the checks green.
4. Report `NEXT: review <pr-number>`.
