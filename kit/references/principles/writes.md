# Writes

These rules apply to every write that other people can see: an issue, a comment,
a pull request, a review or a push.

- **WRT-1 (MUST).** Read again before you overwrite. Fetch the current text just
  before the edit, and change only your own part of it. Never write back a copy
  you read earlier in the run.
- **WRT-2 (MUST).** If the item changed in a way that affects your work, do not
  write. Take the change into account first. If you cannot, end with
  `OUTCOME: blocked`, and `changed during the run` in `NOTES`.
- **WRT-3 (MUST).** Make a second run safe. Look for your own earlier write
  first. Never post, create, link or close the same thing twice.
- **WRT-4 (MUST).** Check before you retry. After a timeout or a server error,
  read the target first. Why: the write may have landed.
- **WRT-5 (SHOULD).** Order the writes so that a failure still makes sense. A
  person who sees only the first one understands what happened.
- **WRT-6 (MUST).** Read back an overwrite, such as an issue body. Report any
  difference from what you wrote.

## What already has its own rules

| The write | Its rules |
|---|---|
| a card on the board | `gh-board.sh`, and `GHB-3`, `GHB-5` and `GHB-6` ([`../github-api-budget.md`](../github-api-budget.md)) |
| a record on the `bir` branch | `record.py` ([`../records.md`](../records.md), *Writing*) |
| any write that a rate limit refused | `GHB-3` |

Do not add a read of the board for these rules.
Why: `GHB-1` allows one per run.
