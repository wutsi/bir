# Every external call is bounded

A principle of the operations rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> An unbounded call is an outage waiting for its dependency to have a bad day.

## Rules

- **OPS-1 (MUST).** Every network call has a connect timeout and a read timeout, explicitly set. A request path makes
  no call without one; the library's default is not a decision.
- **OPS-2 (MUST).** Retry only what is safe to retry — an idempotent read or a write with a deduplication key — with
  exponential backoff and jitter, a capped number of attempts, and a total budget below the caller's own timeout.
- **OPS-3 (MUST).** Concurrency to a dependency is bounded — a pool, a semaphore, a queue with a maximum — so the
  application sheds load instead of exhausting threads, connections or memory.
- **OPS-4 (MUST).** An optional integration degrades its own feature, never the application. Startup and health checks
  do not depend on it, and its unavailability has a defined, user-visible fallback.
- **OPS-5 (SHOULD).** A required dependency missing at startup fails fast with a message that names it, rather than
  starting in a half-working state.
- **OPS-6 (SHOULD).** A call that can be slow has a stated budget in the plan (what the user waits for, what happens
  after) and, where the flow allows, moves off the request path.

## Anti-patterns

```kotlin
// Violates OPS-1, OPS-2 and OPS-3: a default timeout, a blind retry of a write,
// and one thread per call.
repeat(5) { client.postWithoutTimeout(payload) }
```

Also: a health check that calls a slow provider; a retry loop that multiplies with the caller's retry; a thread pool
whose queue is unbounded; a "temporary" bypass of the timeout that stays.

## Reviewer checks

- Which timeout applies to this call, and is it set here?
- Is this operation safe to retry, and what stops a duplicated effect?
- What bounds the concurrency of this path, and what happens when the bound is hit?
- Is this dependency optional? What does the user see when it is down?
