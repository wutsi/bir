# Developer: address the review

The developer runs this playbook on the In-review resume, when the last review
starts with `Round n — Changes requested (author)` or
`Final — Changes requested`.
Section names below are `developer.md`'s.

The story stays in `tracker.statuses.review`.

- Skip *1. Start*'s assign-and-move.
- Do not open a new PR.

1. **Read the review** over REST (GHB-2): the last review, its numbered
   checklist, its inline threads, the PR comments and the existing replies.
   - `gh api repos/<owner>/<repo>/pulls/<pr>/reviews --paginate`
   - `gh api repos/<owner>/<repo>/issues/<pr>/comments --paginate`
   - `gh api repos/<owner>/<repo>/pulls/<pr>/comments --paginate`

   A comment whose footer names the `presenter` (`ai-agent: presenter`) is a
   demo, on a story or a pull request.
   It is never a finding, a request or a plan link: skip it.
2. **Sort each finding**, by its anchor `F<n>`:

   | The finding | Do |
   |---|---|
   | right | fix it under *2. Implement* and *3. Commit and verify*: a test for a behavior change, conventional commits |
   | wrong | do not change the code; answer why (step 4) |
   | needs a product decision | decide it and record it (`~/.bir/kit/references/principles/decision.md`); when *Always ask* lists it, `OUTCOME: gate`, `GATE: question`, and resume with the answer |
   | the plan is the defect | `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>`, naming the plan line; once the `analyst` has revised it, re-read the plan where the story's `**Plan:**` line now points, and carry on |

3. **Verify** with the targeted tests of *3. Commit and verify*.
   Then run *4. Push and open the PR*'s *Branch* step, exactly as for any push:
   fetch, merge
   `origin/<repository.default_branch>` (a conflict is yours), the push gate.
4. **Push and answer.**
   1. Push (`git push`).
      Run *4. Push and open the PR*'s *Checks* until it passes.
   2. Answer each finding where it was posted, with the commit that fixes it, or
      why it is not changed:

      | The finding | Answer |
      |---|---|
      | inline | reply in its thread (`gh api repos/<owner>/<repo>/pulls/<pr>/comments/<comment-id>/replies --method POST --raw-field body="…"`) |
      | in the body | a PR comment quoting its anchor (`gh pr comment <pr> --body "F3: …"`) |

   A note (`N<n>`) is optional.
   Fix it in the same pass, or leave it.
   It needs no answer.
5. **Report** `NEXT: review <pr-number>`.

You never review, approve or merge.

A `Final — Changes requested` is addressed the same way only when a human runs
this mode explicitly.

- `ship` never dispatches past a `Final`.
- The reviewer starts a new count when it re-reviews.
