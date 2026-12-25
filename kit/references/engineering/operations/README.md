# Operations principles

**Audience:** the `developer` agent before and after writing code that calls, schedules or deploys something, the
`analyst` agent when the plan adds an integration or a background job, and the `reviewer` agent when reviewing a pull
request. Read [`../README.md`](../README.md) first: the levels, the deviation protocol, the binding rule (`BIND-1`),
plan defects and precedence are there, shared by every rule set.

**Binding.** These generic terms bind to whatever the repository's agent instructions and project profile designate:
"the verification command", "the deployment workflow" and "the health check". Those files also name the health
endpoint and the configuration source.

**The governing question.** *When a dependency fails at 3 a.m., what does the customer see, and who finds out before
they complain?* If a rule stops serving that question in a specific case, say so rather than obeying its letter.

## The rules

Each rule in one line. Its principle file holds it in full, with its examples, anti-patterns and reviewer checks, and
wins where the two differ.

### Every external call is bounded: [`bounded-calls.md`](bounded-calls.md)

- **OPS-1** (MUST): Every network call has an explicitly set connect timeout and read timeout.
- **OPS-2** (MUST): Retry only what is safe to retry, with jittered exponential backoff, capped attempts and a budget
  below the caller's timeout.
- **OPS-3** (MUST): Concurrency to a dependency is bounded, so the application sheds load instead of exhausting
  threads, connections or memory.
- **OPS-4** (MUST): An optional integration degrades its own feature, never the application.
- **OPS-5** (SHOULD): A required dependency missing at startup fails fast with a message that names it.
- **OPS-6** (SHOULD): A call that can be slow has a stated budget in the plan and, where the flow allows, moves off
  the request path.

### Background work: [`background-work.md`](background-work.md)

- **OPS-7** (MUST): Every job, consumer and webhook handler is idempotent and resumable.
- **OPS-8** (MUST): Delivery is at-least-once and consumers deduplicate; an event carries identifiers and scope, never
  a serialized entity.
- **OPS-9** (MUST): Work is processed in bounded batches with a fair share per tenant, account or customer.
- **OPS-10** (MUST): A scheduled job has an owner, a cadence, a failure alert and a documented catch-up.
- **OPS-11** (MUST): Long work leaves the request path: the request acknowledges, and the work reports its outcome.
- **OPS-12** (SHOULD): Work that must not happen twice is guarded by a state transition or a unique key, not by
  timing.
- **OPS-13** (SHOULD): A job that changes data is safe to run while the application is deploying.

### Observability: [`observability.md`](observability.md)

- **OPS-14** (MUST): Logs are structured, one event per line, with a correlation identifier, the scope and the
  outcome, and no personal data, secret or document content.
  The `PRIV-8` access log is the exception.
- **OPS-15** (MUST): Each critical path has the four signals: request rate, error rate, duration and saturation.
- **OPS-16** (MUST): Health checks distinguish liveness from readiness and do not synchronously call a slow optional
  dependency.
- **OPS-17** (SHOULD): Alerts are actionable: a named owner, a first diagnostic step, and none that fires routinely.
- **OPS-18** (SHOULD): A new failure mode gets its log line or metric in the same PR as the code that can fail.

### Configuration and change safety: [`configuration.md`](configuration.md)

- **OPS-19** (MUST): Configuration is external and per environment, with a documented default or a fail-fast
  required designation for every key.
- **OPS-20** (MUST): The deploy order respects the data migrations.
- **OPS-21** (MUST): An operational or administrative surface is off in production unless deliberately enabled.
- **OPS-22** (MUST): A feature switch or compatibility shim is removed when its rollout ends.
- **OPS-23** (SHOULD): The capacity is stated: expected volume, memory per unit of work, and the point at which the
  design breaks.

## When the principles collide

| Conflict | Resolution |
| --- | --- |
| OPS vs KISS | **The timeout, the bound and the alert are not accidental complexity.** They are the feature's operating cost. |
| OPS vs YAGNI | **Observability and bounds for a shipped path are today's requirement**, not speculation. |
| OPS vs speed | **Ship the bounded version or do not ship.** An unbounded path is not a shortcut; it is a deferred incident. |
| OPS vs DRY | **One policy per dependency.** Two retry policies for the same provider is a defect, not reuse. |
| OPS-4 vs UX | **Degrade, do not fail.** A missing optional feature is a message; a missing database is a stop. |
| This document vs another rule set | **The stricter rule wins.** A genuine tie follows [`decision.md`](../../principles/decision.md); nothing in another rule set licenses weakening a rule here. |
| Any rule vs a module boundary | **The boundary wins.** |

When a case is genuinely not covered here, never pick a side silently.
Settle it as [`../../principles/decision.md`](../../principles/decision.md) says.

## Definition of done

Copy into the PR body when the story calls a provider, schedules work or changes deployment.

- [ ] Every network call has explicit timeouts (OPS-1)
- [ ] Retries are safe, bounded, jittered and inside the caller's budget (OPS-2)
- [ ] Concurrency to each dependency is bounded (OPS-3)
- [ ] Optional integrations degrade without taking the app down (OPS-4)
- [ ] Jobs, consumers and webhooks are idempotent, batched and fair (OPS-7, OPS-8, OPS-9)
- [ ] Every job has an owner, an alert and a catch-up (OPS-10)
- [ ] Long work is off the request path (OPS-11)
- [ ] Logs are structured and free of personal data beyond the audit identifiers PRIV-8 requires (OPS-14)
- [ ] The four signals exist for the new path (OPS-15)
- [ ] Health checks stay honest (OPS-16)
- [ ] Configuration has safe defaults and production defaults off (OPS-19)
- [ ] Deploy order and rollback are stated (OPS-20)
- [ ] Operational surfaces are off in production (OPS-21)
- [ ] No switch ships without a removal condition (OPS-22)
- [ ] A `Deviation:` line for every MUST that was not followed

## Reviewer protocol

- **Cite the rule, not the worry.** "OPS-1: this client is built without a read timeout" is reviewable. "This could
  hang" is not.
- **Blocking** is a MUST, or a rule whose violation cannot be reverted cheaply. **Finding** is a SHOULD without a
  stated reason. **Suggestion** is a CONSIDER. Nothing else blocks.
- **Read the failure, not the happy path.** Name the dependency, the failure mode, the user-visible effect and the
  signal.
- **Do not accept an untested operational surface.** A route, a job or a flag that ships enabled and unobserved is a
  finding even when the code is correct.
