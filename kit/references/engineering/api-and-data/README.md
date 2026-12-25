# API and data principles

**Audience:** the `developer` agent before and after writing code, the `analyst` agent when the plan changes a
contract or the schema, and the `reviewer` agent when reviewing a pull request. Read [`../README.md`](../README.md)
first: the levels, the deviation protocol, the binding rule (`BIND-1`), plan defects and precedence are there, shared by
every rule set.

**Binding.** The repository's agent instructions and the touched module's name the shared contract module, the
migration tool, the release step and the compatibility rules. The placeholders — "the shared contract module", "the
migration tool", "the repository's release step" — bind to what the repository's agent instructions designate.

**The governing question.** *Can a client that has not been redeployed, and a database already in production, survive
this change?* If a rule stops serving that question in a specific case, say so rather than obeying its letter.

## The rules

Each rule in one line. Its principle file holds it in full, with its examples, anti-patterns and reviewer checks, and
wins where the two differ.

### Contracts: [`contracts.md`](contracts.md)

- **API-1** (MUST): The contract is the shared type plus its documented behaviour, and documented behaviour cannot
  change silently.
- **API-2** (MUST): Wire types are not persistence types: never expose an entity, an ORM proxy, a lazy association or a
  column name.
- **API-3** (MUST): Changes are additive by default; a breaking change has a stated path, and the consumer's migration
  is part of the plan.
- **API-4** (MUST): Error codes are part of the contract: stable identifiers, one meaning each, checked in the
  documented order.
- **API-5** (MUST): A shared contract change reaches its consumers deliberately, never routed around by copying or
  vendoring the type.
- **API-6** (MUST): An operation that can be retried is idempotent.
- **API-7** (SHOULD): Collections are paginated and bounded by default, and filters and sorts are part of the contract.
- **API-8** (SHOULD): The consumer's view is tested, and the API documentation changes in the same pull request as the
  behaviour.
- **API-9** (SHOULD): An external payload is mapped at the edge into the repository's own model.

### Schema and migrations: [`schema-and-migrations.md`](schema-and-migrations.md)

- **DATA-1** (MUST): Schema changes are versioned migration files, applied in order and reviewed as code.
- **DATA-2** (MUST): An applied migration is immutable; a mistake is fixed by a new forward migration.
- **DATA-3** (MUST): A migration is compatible with the code running on either side of the deployment: expand, deploy,
  then contract.
- **DATA-5** (MUST): A new constraint arrives only when the existing rows satisfy it.
- **DATA-6** (MUST): Destructive or locking work is its own story with a measured plan and explicit approval.
- **DATA-7** (SHOULD): The migration runs against an empty and a populated database before the pull request merges.
- **DATA-8** (SHOULD): Seed and reference data are versioned data, not a hand-run script.
- **DATA-9** (SHOULD): Every write loop is bounded and batched, and a query that must scan is indexed or paginated.

## When the principles collide

| Conflict | Resolution |
| --- | --- |
| API compatibility vs YAGNI | **Compatibility wins when a consumer exists.** A deprecation window is today's requirement, not speculation. |
| DATA safety vs speed | **Safety wins.** The deploy order is the plan; a migration does not get simpler because the story is urgent. |
| API-2 vs KISS | **The separate wire type wins.** Sharing the entity is the complexity, not the mapping. |
| DATA-6 vs SOC | **One concern per change.** A destructive migration is its own story, even when it shares a domain. |
| Contract clarity vs DRY | **One meaning per type.** A field reused for two purposes is a contract defect, not a reuse. |
| This document vs another rule set | **The stricter rule wins.** A genuine tie follows [`decision.md`](../../principles/decision.md); nothing in another rule set licenses weakening a rule here. |
| Any rule vs a module boundary | **The boundary wins.** Contracts and shared modules are architecture, not style. |

When a case is genuinely not covered here, never pick a side silently.
Settle it as [`../../principles/decision.md`](../../principles/decision.md) says.

## Definition of done

Copy into the PR body when the story touches a contract or the schema.

- [ ] Every changed contract field is either additive or has a stated migration path (API-3)
- [ ] Wire types are separate from storage, with no entity or column name exposed (API-2)
- [ ] Error codes keep their identifiers, meanings and check order (API-4)
- [ ] A shared contract change is compatible with consumers deploying on either side of it, or released before them (API-5)
- [ ] Every retryable operation has an idempotency key or a guarded transition (API-6)
- [ ] Collections are paginated; filters and sorts are contract (API-7)
- [ ] The API documentation changed in the same PR (API-8)
- [ ] Migrations are new files, forward-only, and compatible with the previous release (DATA-1, DATA-2, DATA-3)
- [ ] Constraints arrive after the backfill, in bounded batches (DATA-5)
- [ ] Destructive or locking work is separate and approved (DATA-6)
- [ ] The migration was run on an empty and a populated database (DATA-7)
- [ ] A `Deviation:` line for every MUST that was not followed

## Reviewer protocol

- **Cite the rule, not your preference.** "API-3: this removes `status` from the response and no consumer was
  migrated" is reviewable. "I'd keep it for compatibility" is not.
- **Blocking** is a MUST, or a rule whose violation cannot be reverted cheaply. **Finding** is a SHOULD without a
  stated reason. **Suggestion** is a CONSIDER. Nothing else blocks.
- **Trace one consumer.** A contract change is understood through a caller that is not in this diff; say which one
  you traced.
- **Read the migration as an operator.** Name the deploy order, the lock, the row count and the rollback before you
  accept it.
