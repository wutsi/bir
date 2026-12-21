# Reviewer: a re-run and a re-review

The reviewer follows this playbook on a re-run, and on every review after round 1. Section names are `reviewer.md`'s.

## Where the re-run stands

On a re-run, resume from the PR's reviews: your own, the ones whose body starts `Round <n> — ` or `Final — `, read with
`gh api repos/<owner>/<repo>/pulls/<pr>/reviews --paginate` (a human's review, or the empty one GitHub records for a
thread reply, is not a round). The last round, whether
its findings were addressed (commits after it, replies in its comment threads, a PR comment quoting their anchors), and
whether it approved the current head. An approval of the head, with its checks green, means the work is done. A
`Round n — Changes requested (author)` on the head with nothing pushed since and no author answer newer than it — a
review-thread reply or a PR comment carrying the developer's `ai-agent: developer` marker, its `created_at` after the
review's `submitted_at` — is the author's: end with `OUTCOME: handoff`, `NEXT: implement <id>`, not a new review. One
the author answered without a push (every finding rebutted, none fixed) is the author's pass done: review it as the
next round, judging each answer (*2. Review*), never hand it back unreviewed. A head moved by a conflict-resolution merge after an
approval — the deployer's `Conflict-Pass: <n>/<max>` commit or the author's `chore: merge <default> into <branch>` commit —
is not a new round when it finds nothing: review it under the label of the pass it follows — the same `Round <n>` or
`Final` — and do not reset the N+`Final` budget. A re-review that finds something is the next round (or ends the run,
on a `Final`): the budget always advances. After a `Final — Changes requested`, fixed since, the next review starts a
new count: it is `Round 1`, and rounds are counted from that latest `Final` on.

## The author's answers

A comment whose footer names the `presenter` (`ai-agent: presenter`) is a demo: never an author's answer, a finding
or a plan link — skip it. On a re-review, read the author's answers — the thread replies and the PR comments quoting an anchor. Drop a finding an
answer satisfies; repeat one that stands, with why; never silently re-raise it. A note the author left alone is
settled: drop it.
