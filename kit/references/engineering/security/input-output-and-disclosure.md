# Input, output and disclosure

A principle of the security rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Validate what comes in, encode for where it goes, reveal only what the caller may know.

## Rules

- **SEC-1 (MUST).** Validate at the boundary against a stated rule: type, range, length, enumeration, ownership.
  Unknown or extra fields in a contract are refused, not ignored.
- **SEC-2 (MUST).** Encode for the sink: HTML, attribute, URL, SQL/query language, shell, log, e-mail. No query built
  by string concatenation, no unescaped user data in a template, no user data in a shell command.
- **SEC-3 (MUST).** Uploads are checked by content (not only by extension), capped in size, stored outside the served
  root, and served with a safe content type and disposition. A URL is fetched only from an allow-list, or not at all.
- **SEC-4 (MUST).** No personal data, secret, token, full document or raw prompt in logs, error messages, analytics
  or a third-party call that does not need it. The access log the privacy principles require (PRIV-8) is the only
  exception, and it carries identifiers, never content.
- **SEC-5 (MUST).** An error response names its error code and the fix, never the internals: no stack trace, no SQL,
  no provider payload, no file path.
- **SEC-6 (SHOULD).** Outbound calls are allow-listed by destination and bounded (see the operations principles);
  a user-supplied destination is a server-side request forgery waiting to happen.
- **SEC-7 (SHOULD).** A dependency or base-image update gets the same review as code; a scanner finding is fixed or
  waived with a reason and a date, never ignored silently.

## Reviewer checks

- What is the stated rule for each new input, and where is it enforced?
- Which sink does this user data end in, and is it encoded for that sink?
- Does any new log line, error or third-party payload carry data it does not need?
- Does this diff introduce a fetch of a user-supplied URL or a shell call with user data?
