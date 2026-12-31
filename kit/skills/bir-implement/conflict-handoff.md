# Developer: address a conflict handoff

The developer runs this playbook on the resume, when both hold:

- the latest review is `<Round n|Final> — Approved` on the head;
- the deployer's handoff comment is newer than it (its `created_at` against the
  review's `submitted_at`).

Section names below are `SKILL.md`'s.

The deployer resolved what it could, and left you the rest.
Nothing is pushed.
The story stays in `tracker.statuses.review`.

1. Work in the story's worktree: `git fetch origin`, then
   `git merge --no-commit origin/<repository.default_branch>`.
2. Resolve every conflict under *2. Implement*'s rules.
   - The plan is the authority for what each side meant.
   - For a soft overlap, read the plan's `**Overlaps:**` lines and the other
     story's plan.
   - A semantic choice the plan does not settle is your judgment. Record it in
     the merge commit's body.
   - When that choice is an open question, record it as
     `~/.bir/kit/references/principles/decision.md` says too.
   - Build and test the resolution. Never trust a textual merge.
3. Run *4. Push and open the PR*'s *Ordered files* check, and renumber what it
   reports. A version collision is a handoff with no conflicting path: the merge
   is then clean, and this step is the resolution.
4. Commit `chore: merge <default_branch> into <branch>`, with the attribution
   trailers.
5. Run *4. Push and open the PR*'s push gate, exactly as for any push.
   Push, and run its *Checks* until it passes.
6. Report `NEXT: review <pr-number>`.
