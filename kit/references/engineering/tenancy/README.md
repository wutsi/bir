# Tenancy principles

**Audience:** the `developer` agent before and after writing code, the `analyst` agent when the plan touches
tenant-scoped data, jobs or surfaces, and the `reviewer` agent when reviewing a pull request. Read
[`../README.md`](../README.md) first: the levels, the deviation protocol, the binding rule (`BIND-1`), plan defects
and precedence are there, shared by every rule set.

**Applies to:** a multi-tenant system — one deployment serving several isolated customers, organizations or
workspaces. A repository opts in by listing `tenancy` in the profile's `references.rules`; a single-tenant one does not list
it, and nobody reads it.

**Binding.** Where a rule is phrased generically — "the isolation mechanism", "the tenant context", "the public
surface list" — it binds to whatever the repository's and the touched module's agent instructions designate.

## The rules

Each rule in one line. Its principle file holds it in full, with its examples, anti-patterns and reviewer checks, and
wins where the two differ.

### Isolation: [`isolation.md`](isolation.md)

- **TEN-1** (MUST): Isolation is enforced by the mechanism the repository designates, never by a manual predicate that
  duplicates it.
- **TEN-2** (MUST): Every storage operation runs inside an explicit tenant context; an unset context fails closed.
- **TEN-3** (MUST): Background work, scheduled jobs, event consumers and callbacks set the tenant explicitly before
  touching data.
- **TEN-4** (MUST): A tenant identifier taken from request data is accepted only on the public surfaces the repository
  designates.
- **TEN-5** (MUST): A cross-tenant reference is refused at the write boundary.
- **TEN-6** (MUST): Tests prove isolation: in tenant A, a list, a get-by-id and a search never return tenant B's rows.
- **TEN-7** (SHOULD): Reference data is global by explicit decision and documented as such; anything else is
  tenant-scoped by default.
- **TEN-8** (MUST): A tenant-scoped table carries its tenant key from its first migration, together with the indexes
  its queries need.

## When the principles collide

| Conflict | Resolution |
| --- | --- |
| Tenant isolation vs DRY | **Isolation wins.** A cross-tenant abstraction is not a DRY win. |
| This document vs another rule set | **The stricter rule wins.** A genuine tie stops and asks. |
| Any rule vs a module boundary | **The boundary wins.** Tenancy is architecture, not style. |

## Definition of done

Copy into the PR body when the story touches tenant-scoped data.

- [ ] Every new tenant-scoped entity, table or file is marked, and its access runs in a tenant context (TEN-1, TEN-2)
- [ ] A new tenant-scoped table carries its tenant key and indexes from its first migration (TEN-8)
- [ ] Jobs, consumers and callbacks set their tenant themselves (TEN-3)
- [ ] Isolation is proven by a test that runs as a second tenant (TEN-6)

## Reviewer protocol

The security principles' reviewer protocol applies. One addition: **judge every entry point**. Follow each request,
job, event and callback that reaches the new data to the place its tenant context is set; one isolated path does not
make the others isolated.
