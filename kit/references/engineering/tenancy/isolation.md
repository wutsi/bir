# Isolation

A principle of the tenancy rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Isolation is the storage layer's job; a hand-written predicate is a second, drifting copy of it.

## Rules

- **TEN-1 (MUST).** Isolation is enforced by the mechanism the repository designates — applied to every tenant-scoped
  entity, table, collection or bucket — never by a manual predicate that duplicates it. A manual predicate is a
  finding: it will drift from what the mechanism actually filters.
- **TEN-2 (MUST).** Every storage operation runs inside an explicit tenant context. An unset context fails closed —
  no rows or an error — and never means "all tenants".
- **TEN-3 (MUST).** Background work, scheduled jobs, event consumers and callbacks set the tenant explicitly before
  touching data. A thread or a consumer inherits nothing, however it was started.
- **TEN-4 (MUST).** A tenant identifier taken from request data is accepted only on the public surfaces the
  repository designates. An authenticated request carrying a different tenant is refused, not honoured.
- **TEN-5 (MUST).** A cross-tenant reference is refused at the write boundary: a foreign key, a party id or a file
  path naming another tenant's row is an error, never an insertion.
- **TEN-6 (MUST).** Tests prove isolation: in tenant A, a list, a get-by-id and a search never return tenant B's rows.
  One test that runs as a single tenant proves nothing about isolation.
- **TEN-7 (SHOULD).** Reference data is global by explicit decision and documented as such; anything else is
  tenant-scoped by default.
- **TEN-8 (MUST).** A tenant-scoped table carries its tenant key from its first migration, together with the indexes
  its queries need. Adding isolation later means rewriting every row and every query. (Formerly DATA-4.)

## Anti-patterns

```kotlin
// Violates TEN-1 (if the entity is already filtered) and TEN-2 (if it is not):
// the tenant predicate looks like enforcement and is not.
repository.findByStatusAndTenantId(status, tenantId)
```

Also: a scheduled job that runs for "every row" with no tenant loop; an event consumer that uses the producer's
tenant context by accident; a fixture that seeds two tenants but asserts against one; a tenant read from a header on
an authenticated request.

## Reviewer checks

- Where is the tenant context set for this path: request, job, event, callback?
- Which entity, table or file this diff touches is tenant-scoped, and how is it marked?
- Does this query depend on a manual predicate, and what happens when the mechanism changes?
- Does the test ever run as a second tenant?
