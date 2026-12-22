# Trust boundaries

A principle of the security rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> A claim is data until the boundary verifies it.

## Rules

- **TRUST-1 (MUST).** Only the service that issues a token or a session holds the key that verifies it. A consumer
  that can read claims without verifying decides nothing from them: it uses them to ask the issuer, which verifies.
- **TRUST-2 (MUST).** A decoded-but-unverified token never authorizes a read or a write. The issuer's refusal ends
  the session at the consumer.
- **TRUST-3 (MUST).** Verification checks signature, algorithm, expiry and issuer/audience as applicable, and rejects
  unsigned tokens and algorithm substitution.
- **TRUST-4 (MUST).** Identity or scope selected by request data — header, path, query or body — counts only on the
  surfaces the repository designates as public. On an authenticated request the verified claim wins, and a conflicting
  request value is refused, never merged or preferred.
- **TRUST-5 (MUST).** Secrets come from the environment or a secret store: never the repository, never an image,
  never a log line, never a URL. A missing required secret stops the application from starting.
- **TRUST-6 (SHOULD).** A webhook or callback endpoint authenticates itself with its own shared secret or signature
  before acting, and tolerates redelivery (see API-6 and OPS-7).

## Anti-patterns

```kotlin
// Violates TRUST-2: the claims are decoded, never verified, and then trusted.
val userId = jwtDecoder.decode(token).subject
service.deleteEverythingOf(userId)
```

Also: a client application that "knows" the user is an admin because the menu says so; an identity or a scope read from
a header on an authenticated request; a token logged while debugging.

## Reviewer checks

- Where is this token verified, by the party that holds the key?
- If the claim is forged, what breaks first?
- Does this path accept an identity or a scope from request data, and why is that surface public?
