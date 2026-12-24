# Reviewer: a re-run and a re-review

The reviewer follows this playbook on a re-run, and on every review after
round 1.
Section names are `reviewer.md`'s.

## Where the re-run stands

On a re-run, resume from your own reviews on the PR: the ones whose body starts
`Round <n> — ` or `Final — `.
Read them with `gh api repos/<owner>/<repo>/pulls/<pr>/reviews --paginate`.

- A human's review is not a round.
- The empty review GitHub records for a thread reply is not a round.

Read these:

- the last round;
- whether its findings were addressed: commits after it, replies in its comment
  threads, a PR comment quoting their anchors;
- whether it approved the current head.

| Where it stands | Do |
|---|---|
| an approval of the head, with its checks green | the work is done |
| a `Round n — Changes requested (author)` on the head, with nothing pushed since, and no author answer newer than it (a review-thread reply or a PR comment carrying the developer's `ai-agent: developer` marker, its `created_at` after the review's `submitted_at`) | the pass is the author's: end with `OUTCOME: handoff`, `NEXT: implement <id>`, not a new review |
| a round the author answered without a push (every finding rebutted, none fixed) | the author's pass is done: review it as the next round, judging each answer (*2. Review*); never hand it back unreviewed |

**A conflict-resolution merge.**
A head moved after an approval by one of these commits:

- the deployer's `Conflict-Pass: <n>/<max>` commit;
- the author's `chore: merge <default> into <branch>` commit.

| The re-review | Then |
|---|---|
| finds nothing | not a new round: review it under the label of the pass it follows (the same `Round <n>` or `Final`), and do not reset the N+`Final` budget |
| finds something | the next round, or the end of the run on a `Final` |

The budget never resets.

- A clean conflict re-review does not consume a round.
- A re-review that finds something is the next round.

**After a `Final — Changes requested`, fixed since,** the next review starts a
new count.
It is `Round 1`.
Rounds are counted from that latest `Final` on.

## The author's answers

A comment whose footer names the `presenter` (`ai-agent: presenter`) is a demo.
It is never an author's answer, a finding or a plan link: skip it.

On a re-review, read the author's answers: the thread replies, and the PR
comments quoting an anchor.

- Drop a finding an answer satisfies.
- Repeat one that stands, with why.
- Never silently re-raise it.
- A note the author left alone is settled: drop it.
