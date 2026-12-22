# Contracts

A principle of the api-and-data rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> A contract is what someone else already depends on, whether or not you documented it.

## Rules

- **API-1 (MUST).** The contract is the shared type plus its documented behaviour: status codes, error codes,
  ordering, nullability, units, time zone. Behaviour that is not in the contract is not promised; behaviour that is
  cannot change silently.
- **API-2 (MUST).** Wire types are not persistence types. Never expose an entity, an ORM proxy, a lazy association or
  a column name: the moment storage is the contract, every migration becomes an API change and every API change a
  migration.
- **API-3 (MUST).** Changes are additive by default: a new optional field, a new endpoint, a new enumeration value
  consumers must tolerate. Removing, renaming, retyping, narrowing or tightening is a breaking change with a stated
  path — version, parallel field, deprecation window — and the consumer's migration is part of the plan.
- **API-4 (MUST).** Error codes are part of the contract: stable identifiers, one meaning each, checked in the order
  the boundary documents, and documented where the contract is. A human-readable message may change; the code may not.
- **API-5 (MUST).** A shared contract change reaches its consumers deliberately. Built from source, it ships in the
  same change as the consumers that use it, and stays compatible with whichever side deploys first when they deploy
  separately (API-3). Released, it is bumped, released, then deployed, never consumed as an unpublished snapshot. Never
  route around the shared module by copying the type or vendoring it.
- **API-6 (MUST).** An operation that can be retried is idempotent: a creation carries a client-supplied key, a money
  movement and a state change are guarded by a transition, a webhook redelivery produces the same state, not a second
  effect.
- **API-7 (SHOULD).** Collections are paginated and bounded by default. Filters and sorts are part of the contract,
  not an accident of the current query.
- **API-8 (SHOULD).** The consumer's view is tested: a contract test, a generated example, or the consumer's own test
  against the published artifact. The API documentation changes in the same pull request as the behaviour.
- **API-9 (SHOULD).** An external payload is mapped at the edge into the repository's own model. A vendor's field
  names, enums and quirks stop at the adapter; they never reach the contract.

## Anti-patterns

```kotlin
// Violates API-2: the response is the table.
fun get(id: Long): OrderEntity = repository.findById(id)
```

Also: removing an enum value "because nothing uses it" while an old consumer still sends it; a nullable field that
becomes non-nullable without a default; an error code whose meaning changes between endpoints; a contract type with
`@JsonIgnore` on the field that made it correct.

## Reviewer checks

- Name the consumers of this type. Does the change keep each of them working without redeploying?
- Is any storage detail visible in the payload — id type, column name, lazy association, database default?
- What does a retry of this request do? Where is the deduplication?
- Did the error code change, or its meaning, or its order of checks?
- Does a shared-module change stay compatible with consumers deploying on either side of it — or, if it is released, was
  it released before this PR, never consumed as an unpublished version?
