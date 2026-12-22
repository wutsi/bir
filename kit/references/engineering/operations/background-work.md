# Background work

A principle of the operations rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> A job has a cadence, a batch, an owner and a failure mode.

## Rules

- **OPS-7 (MUST).** Every job, consumer and webhook handler is idempotent and resumable: running it twice produces
  the same state; a crash mid-batch leaves the work recoverable.
- **OPS-8 (MUST).** Delivery is at-least-once; consumers deduplicate. An event carries identifiers and scope, never a
  serialized entity, so the consumer reads the current state rather than a stale copy.
- **OPS-9 (MUST).** Work is processed in bounded batches with a fair share per tenant, account or customer. No
  unbounded scan, no "load everything and filter in memory", no job that starves tenant B while it drains tenant A.
- **OPS-10 (MUST).** A scheduled job has an owner, a cadence, a failure alert and a documented catch-up. A job that
  stopped silently is an incident, not a backlog.
- **OPS-11 (MUST).** Long work leaves the request path: the request acknowledges, the work reports its outcome
  through a status, a notification or an event.
- **OPS-12 (SHOULD).** Work that must not happen twice — money, signature, publication — is guarded by a state
  transition or a unique key, not by timing or by hope.
- **OPS-13 (SHOULD).** A job that changes data is safe to run while the application is deploying: it checks the
  version it expects, or it is paused for the window.

## Anti-patterns

```kotlin
// Violates OPS-9 and OPS-11: every row, in one request, for every tenant.
fun resendAll() = repository.findAll().forEach { mailer.send(it) }
```

Also: a consumer that trusts the message order; a job whose only alert is "it usually runs"; a webhook that does its
work before acknowledging, so the provider retries it.

## Reviewer checks

- Run this twice: what changes the second time?
- What is the batch size, and what happens to tenant 10,000?
- Who is told when this job fails, and how do they catch up?
- Does this event carry an entity, or ids and scope?
