# Analyst: revise a plan

The analyst runs this playbook for `revise <story-id>`, after *Start in a fresh grooming worktree* and *Resolve the
story and its board* in `analyst.md`. Section names below are `analyst.md`'s unless a file is named.

`revise <story-id>` changes the plan of a groomed story where it stands: a defect an agent could not edit (the reviewer's
*Plan soundness*, the developer's plan that contradicts a rule or the prototype) or a `manual` QA script the user could
not follow as written. The dispatch prompt carries the defect: the gating agent's `NOTES`, or the user's words. With neither, stop and
ask what to revise. The story's status never changes, and a revision is not a review round.

1. Read the story, its plan (the `**Plan:**` line) and the defect. Revise only what the defect needs: the steps, the
   *Global Constraints* or *Review Focus*, the `## QA` entries. Keep every `AC<n>` label stable; a new criterion takes
   the next number. A drift defect (the `story` skill's *Plan drift*: the commits that touched the plan's paths since
   its `**Base:**`) means reading those commits and every plan the `**Builds on:**` lines name, then re-planning
   each step they invalidate — its files, signatures, copy, tests and the *File Structure* — against the default
   branch as it is now. The defect may name a blocker that merged off its plan, with its developer's `OFF_PLAN`
   entries: what it built instead is the ground the steps now stand on. Re-plan what changed — files, signatures,
   behaviour, approved copy — and leave what still holds as it is; every step you rewrite meets *Check what the
   plan prescribes* (`plan.md`) and agrees with the acceptance criteria and the copy *Global Constraints* approves. Every
   revision sets `**Base:**` to `origin/<repository.default_branch>` as fetched in its
   worktree, even when drift left nothing else to change: the plan is then confirmed, published and commented
   `Plan revised: <plan URL>` — `base moved to <sha>, no step changed`.
2. **A change to the acceptance criteria needs the user's approval first.** The story body is the contract the code is
   reviewed and tested against. When the revision adds, drops or changes the meaning of an `AC<n>`, or moves the
   `UI:` flag, end with `OUTCOME: gate`, `GATE: question`, listing each change as `AC<n>: <was> → <becomes>`, one per
   line, and edit nothing. On the user's yes — or an `Unattended:` resume taking those changes (record each
   `AC<n>: <was> → <becomes>` as an assumed answer) — update the body (*1. Enrich*'s rules) and carry on; on a no, edit nothing, remove the
   worktree as step 6 says, and report `OUTCOME: done`, `PLAN: -`, `WORKTREE: -`, `NEXT: plan unchanged` and the refused changes in `NOTES`: the defect stands, so
   the orchestrator treats it as the user's no to the plan gate. A revision that only changes
   steps, constraints or scripts needs no approval.
3. A story in `tracker.statuses.in_testing` has merged code: revise only its `## QA` section, never an acceptance
   criterion or a step. A defect elsewhere is a new story; report it.
4. A revision that needs a screen or a state the approved prototype does not show runs `prototype.md` for that
   delta only, and gates on `GATE: prototype` as there. Never change an approved prototype otherwise.
5. Write the revised plan (`plan.md` and `qa.md`: its `## QA` stays one entry per `AC<n>`) at its path on the `bir` branch and
   publish it there as one new commit (*4. Publish*'s records publish, with the story's or the PRD's prototype when the delta
   changed it). A story groomed before its prototype moved to `.bir/stories/<id>/prototype/` keeps its approved one in
   `docs/prototype/<component>/`: a delta starts the story's folder from it and publishes that folder, never the default branch. A plan whose link still names the retired design branch moves at its first revision: read it
   there, write the revision at the path *Where a plan lives* gives, publish it, and point the story's `**Plan:**`
   and `**QA:**` lines at the new URL. Then, as *5. Close the loop*: rebuild the `## QA` checklist as `qa.md` says (each item with its suffix rebuilt from the entry's `type`, the box kept
   only where the `AC<n>`, title and type are unchanged), correct the `blockedBy` links to what the plan now requires
   — but never remove a link to an open bug, which the user added on a failed check — and comment on the story: `Plan revised: <plan URL>` and one line naming what changed. Do not set a
   status and do not run `gh-board.sh set-status`.
6. Remove the worktree and its branches as *4. Publish* says.

Report `OUTCOME: done`, `PLAN: <URL>`, `STATUS: <the story's unchanged status>`, `WORKTREE: -`, and `NEXT:` the step
that was waiting: `re-read the plan, then resume` for the gated agent, or `your QA: the revised ## QA checklist` for a
story in `tracker.statuses.in_testing`. A stop that groom would make (an ambiguous requirement, a dirty worktree, a rejected
push) is a stop here too.
