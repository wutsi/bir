# Sensitive data and access

A principle of the privacy rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Access follows the subject, not the operator's convenience.

## Rules

- **PRIV-6 (MUST).** A person's data is reachable by that person and by the role the repository designates for it.
  There is no operator "view as" that bypasses the access check, and no shared account that reaches everyone's data.
- **PRIV-7 (MUST).** A sensitive document or image is served through a short-lived, scoped, authenticated URL. Never a
  permanent public link, never an unauthenticated proxy, never a predictable path that only looks private.
- **PRIV-8 (MUST).** Access to sensitive data is logged with who, what, when and why — never the content — and that
  log is retained as long as the repository or the law requires.
- **PRIV-9 (MUST).** A sensitive action belongs to its subject: deletion, export, signature. An operator may enable,
  suspend, audit; an operator does not perform the action on the subject's behalf.
- **PRIV-10 (SHOULD).** Sensitive data at rest is encrypted or stored encrypted by the provider, and backups follow
  the same access rules as the live store.

## Anti-patterns

```kotlin
// Violates PRIV-7 and PRIV-8: a guessable, permanent, unauthenticated document URL,
// opened with no trace.
return "/files/identity/$caseId/front.jpg"
```

Also: an admin page that lists every case's documents; a download URL with no expiry; a support tool that reads the
document instead of the extracted fields.

## Reviewer checks

- Who may read this, and where is that check?
- Is the URL short-lived, scoped and authenticated?
- Would the subject be surprised by who can see this?
- Does the access leave a trace without copying the content?
