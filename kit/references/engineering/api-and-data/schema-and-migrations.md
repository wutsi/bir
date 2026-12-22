# Schema and migrations

A principle of the api-and-data rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Production data cannot be `git checkout`-ed.

## Rules

- **DATA-1 (MUST).** Schema changes are versioned migration files, applied in order and reviewed as code. No manual
  DDL in any environment, no ORM auto-update, no "the migration runs on boot" surprise.
- **DATA-2 (MUST).** An applied migration is immutable. A mistake is fixed by a new forward migration; editing history
  works locally and lies everywhere else.
- **DATA-3 (MUST).** A migration is compatible with the code running on either side of the deployment: expand (add,
  nullable, backfill) first, deploy the code that uses it, contract (constrain, drop, rename) in a later release. One
  migration never breaks the previous release.
- **DATA-4.** Moved to the tenancy rule set ([`../tenancy/isolation.md`](../tenancy/isolation.md)) as TEN-8
  (a tenant key from a table's first migration); the ID is not reused.
- **DATA-5 (MUST).** A new constraint arrives only when the existing rows satisfy it: the backfill ships in the same
  or an earlier migration, in bounded batches, and the constraint is added after the data, not before it.
- **DATA-6 (MUST).** Destructive or locking work — drop, retype, large backfill, index build on a hot table — is its
  own story with a measured plan and explicit approval. It never travels inside a feature migration.
- **DATA-7 (SHOULD).** The migration runs against an empty database and against a populated one before the pull
  request merges, and its estimate on production-sized data is in the PR when it touches every row.
- **DATA-8 (SHOULD).** Seed and reference data are versioned data, not a hand-run script: the repository designates
  where they live, and the same set reaches every environment.
- **DATA-9 (SHOULD).** Every write loop is bounded and batched. A query that must scan is indexed or paginated, and
  its plan is stated in the PR.

## Anti-patterns

```sql
-- Violates DATA-3 and DATA-5: a deploy-time rewrite of every row, and a
-- constraint that fails on the first NULL the backfill has not fixed yet.
ALTER TABLE orders RENAME COLUMN total TO amount;
ALTER TABLE orders ALTER COLUMN amount SET NOT NULL;
```

Also: a migration whose name or order proves it ran after a code deploy instead of before; a backfill that locks the
table for minutes with no batching; a "temporary" column that stays for a year.

## Reviewer checks

- Which release of the code is running while this migration executes, and does it still work?
- Does this migration run on production-sized data inside the deployment window? What is the estimate?
- Is the new constraint true for every existing row, and where is that proven?
- Is the destructive step separate from the feature, and approved?
- Would rolling the deploy back break the schema?
