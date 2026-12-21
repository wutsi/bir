# Developer: address the review

The developer runs this playbook on the In-review resume, when the last review starts with `Round n — Changes
requested (author)` or `Final — Changes requested`. The story stays in `tracker.statuses.review`: skip
*1. Start*'s assign-and-move, and do not open a new PR. Section names below are `developer.md`'s.

1. Read the last review, its numbered checklist, its inline threads, the PR comments and the existing replies over
   REST (GHB-2): `gh api repos/<owner>/<repo>/pulls/<pr>/reviews`,
   `gh api repos/<owner>/<repo>/issues/<pr>/comments`, `gh api repos/<owner>/<repo>/pulls/<pr>/comments`. A comment
   whose footer names the `presenter` (`ai-agent: presenter`) is a demo, on a story or a pull request: never a finding,
   a request or a plan link — skip it.
2. For each finding, by its anchor `F<n>`:
   - right — fix it under *2. Implement* and *3. Commit and verify*: a test for a behavior change, conventional commits;
   - wrong — do not change the code; answer why (step 4);
   - needs a product decision — stop and ask; `OUTCOME: gate`, `GATE: question`, and resume with the answer;
   - the plan is the defect — `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>`, naming the plan line; once the
     `analyst` has revised it, re-read the plan where the story's `**Plan:**` line now points and carry on.
3. Verify (`verify.full` in each touched component), then run *4. Push and open the PR*'s *Branch* step, exactly as
   for any push: fetch, merge `origin/<repository.default_branch>` (a conflict is yours), the push gate.
4. Push (`git push`), wait for the checks green (`gh pr checks <pr> --watch`). Answer each finding where it was posted: reply in its
   thread for an inline one
   (`gh api repos/<owner>/<repo>/pulls/<pr>/comments/<comment-id>/replies --method POST --raw-field body="…"`), a PR
   comment quoting its anchor for a body one (`gh pr comment <pr> --body "F3: …"`), with the commit that fixes it or
   why it is not changed. A note (`N<n>`) is optional: fix it in the same pass or leave it, with no answer needed.
5. Report `NEXT: review <pr-number>`.

You never review, approve or merge. A `Final — Changes requested` is addressed the same way only when a human runs this
mode explicitly: `ship` never dispatches past a `Final`, and the reviewer starts a new count when it re-reviews.
