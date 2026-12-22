# Observability

A principle of the operations rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> If it failed and nobody saw it, it is still failing.

## Rules

- **OPS-14 (MUST).** Logs are structured, one event per line, with a correlation identifier, the scope (tenant,
  account, job) and the outcome. No personal data, secret or document content (see SEC-4); the access log PRIV-8
  requires is the exception, and it carries identifiers, never content.
- **OPS-15 (MUST).** Each critical path has the four signals: request rate, error rate, duration and saturation. A
  dependency failure shows up as errors, not only as slower responses.
- **OPS-16 (MUST).** Health checks distinguish liveness from readiness and do not synchronously call a slow optional
  dependency. A health check that lies is worse than none.
- **OPS-17 (SHOULD).** Alerts are actionable: a named owner, a first diagnostic step, and no alert that fires
  routinely enough to be ignored.
- **OPS-18 (SHOULD).** A new failure mode gets its log line or metric in the same PR as the code that can fail.

## Reviewer checks

- If this path fails in production, which log line or metric tells me, and does it name the object?
- Does the log line carry something it should not?
- Does the health check still answer when the dependency is down, and does it answer honestly?
