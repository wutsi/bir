# Authentication and authorization

A principle of the security rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Deny by default; grant by name.

## Rules

- **AUTH-1 (MUST).** Every endpoint, route, command and job is authenticated by default. A public surface is an
  explicit, enumerated exception in the component the repository designates. Adding a public route is a reviewable act,
  never a side effect of adding a route.
- **AUTH-2 (MUST).** Authorization is enforced on the server, where the data is read or written, from the
  authenticated principal. Never in the client, never from a request field, never by hiding a control: a hidden button
  is not a permission.
- **AUTH-3 (MUST).** The check names the subject and the object: "the caller owns this resource" or "the caller holds
  the role that may act on this kind of resource". "Any authenticated user" is a decision to be stated, not a default.
- **AUTH-4 (MUST).** A caller asking for another party's object gets the repository's not-found answer, not a
  forbidden that confirms the object exists. Information disclosure is a finding like any other.
- **AUTH-5 (MUST).** A role, membership or permission change takes effect on the next request. Cached claims must not
  outlive the grant they encode, or the revocation must be explicit.
- **AUTH-6 (MUST).** A sensitive operation that belongs to a person — signing, deleting one's own data, exporting
  one's own record — is performed by that person. An operator may enable, suspend or audit it; an operator does not
  perform it on the person's behalf.
- **AUTH-7 (SHOULD).** Every new route ships with the tests that call it without credentials and with insufficient
  ones. The refusal is part of the behaviour, so it is part of the test.

## Anti-patterns

```kotlin
// Violates AUTH-2: the server trusts the form.
fun delete(id: Long, isAdmin: Boolean) {
    if (isAdmin) repository.deleteById(id)
}
```

Also: an `if (user.role == ADMIN)` scattered through a domain instead of one access service; an authorization rule
implemented only in the template; a check disabled "for local development" that ships.

## Reviewer checks

- Which line refuses this call when the caller is the wrong one? If that line is in the client, it is absent.
- Is this route on the public list, and is that deliberate and documented?
- Does the refusal leak whether the object exists?
- Does the diff add a new principal, role or permission without the test that proves the refusal?
