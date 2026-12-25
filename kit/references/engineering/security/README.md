# Security principles

**Audience:** the `developer` agent before and after writing code, the `analyst` agent when the plan touches
authentication, authorization, trust boundaries or personal data, and the `reviewer` agent when reviewing a pull
request. Read [`../README.md`](../README.md) first: the levels, the deviation protocol, the binding rule (`BIND-1`),
plan defects and precedence are there, shared by every rule set.

**Binding.** Where a rule is phrased generically — "the identity resolver", "the signing key", "the public surface
list" — it binds to whatever the repository's and the touched module's agent instructions designate: which component
resolves the caller, which list enumerates the public surfaces, where secrets come from.

**The governing question.** *Can someone outside the trust boundary get something they were never granted, or keep
access after it was withdrawn?* None of these rules is about aesthetics. If a rule stops serving that question in a
specific case, say so rather than obeying its letter.

## The rules

Each rule in one line. Its principle file holds it in full, with its examples, anti-patterns and reviewer checks, and
wins where the two differ.

### Authentication and authorization: [`authentication-and-authorization.md`](authentication-and-authorization.md)

- **AUTH-1** (MUST): Every endpoint, route, command and job is authenticated by default; a public surface is an
  explicit, enumerated exception.
- **AUTH-2** (MUST): Authorization is enforced on the server, where the data is read or written, from the
  authenticated principal.
- **AUTH-3** (MUST): The check names the subject and the object; "any authenticated user" is a decision to be stated,
  not a default.
- **AUTH-4** (MUST): A caller asking for another party's object gets the not-found answer, not a forbidden that
  confirms it exists.
- **AUTH-5** (MUST): A role, membership or permission change takes effect on the next request.
- **AUTH-6** (MUST): A sensitive operation that belongs to a person is performed by that person, never by an operator
  on their behalf.
- **AUTH-7** (SHOULD): Every new route ships with the tests that call it without credentials and with insufficient
  ones.

### Trust boundaries: [`trust-boundaries.md`](trust-boundaries.md)

- **TRUST-1** (MUST): Only the service that issues a token or a session holds the key that verifies it.
- **TRUST-2** (MUST): A decoded-but-unverified token never authorizes a read or a write.
- **TRUST-3** (MUST): Verification checks signature, algorithm, expiry and issuer/audience as applicable, and rejects
  unsigned tokens and algorithm substitution.
- **TRUST-4** (MUST): Identity or scope selected by request data counts only on the surfaces the repository designates
  as public.
- **TRUST-5** (MUST): Secrets come from the environment or a secret store, never the repository, an image, a log line
  or a URL.
- **TRUST-6** (SHOULD): A webhook or callback endpoint authenticates itself with its own shared secret or signature
  before acting, and tolerates redelivery.

### Input, output and disclosure: [`input-output-and-disclosure.md`](input-output-and-disclosure.md)

- **SEC-1** (MUST): Validate at the boundary against a stated rule: type, range, length, enumeration, ownership.
- **SEC-2** (MUST): Encode for the sink: HTML, attribute, URL, SQL/query language, shell, log, e-mail.
- **SEC-3** (MUST): Uploads are checked by content, capped in size, stored outside the served root, and served with a
  safe content type and disposition.
- **SEC-4** (MUST): No personal data, secret, token, full document or raw prompt in logs, error messages, analytics or
  a third-party call that does not need it.
  The `PRIV-8` access log is the only exception, with identifiers only.
- **SEC-5** (MUST): An error response names its error code and the fix, never the internals.
- **SEC-6** (SHOULD): Outbound calls are allow-listed by destination and bounded.
- **SEC-7** (SHOULD): A dependency or base-image update gets the same review as code.

Tenant isolation (`TEN-*`) is its own rule set,
[`../tenancy/README.md`](../tenancy/README.md), for a multi-tenant repository.

## When the principles collide

| Conflict | Resolution |
| --- | --- |
| Security vs KISS | **Security wins.** The extra check is the requirement, not accidental complexity. |
| Security vs YAGNI | **Security wins.** A control the data's classification requires is not speculative. |
| Security vs DRY | **Security wins.** Two identical checks in different trust boundaries are not the same knowledge. |
| Security vs UX | **Neither trades the control for a click.** Prefer the flow that does not need the data; if the data is needed, ask for it properly. |
| This document vs another rule set | **The stricter rule wins.** A genuine tie follows [`decision.md`](../../principles/decision.md); nothing in another rule set licenses weakening a rule here. |
| Any rule vs a module boundary | **The boundary wins.** Isolation, authentication and signing are architecture, not style. |

When a case is genuinely not covered here, never pick a side silently.
Settle it as [`../../principles/decision.md`](../../principles/decision.md) says.

## Definition of done

Copy into the PR body when the story touches a trust boundary.

- [ ] Every new surface is authenticated by default and public only on purpose (AUTH-1)
- [ ] Each new read and write states who may perform it and enforces it on the server (AUTH-2, AUTH-3)
- [ ] Refusals do not disclose existence (AUTH-4); a new role or permission has its refusal test (AUTH-7)
- [ ] No consumer acts on an unverified token or on request-supplied identity (TRUST-1, TRUST-2, TRUST-4)
- [ ] Required secrets come from the environment and are absent from the diff (TRUST-5)
- [ ] Inputs are validated, outputs encoded, uploads capped (SEC-1, SEC-2, SEC-3)
- [ ] No personal data or secret added to a log, an error or a third-party call (SEC-4, SEC-5)
- [ ] A `Deviation:` line for every MUST that was not followed

## Reviewer protocol

- **Cite the rule, not your instinct.** "AUTH-3: this write never checks that the caller owns the row" is reviewable.
  "This feels unsafe" is not.
- **Blocking** is a MUST, or a rule whose violation cannot be reverted cheaply. **Finding** is a SHOULD without a
  stated reason. **Suggestion** is a CONSIDER. Nothing else blocks.
- **Judge the path, not the diff.** Follow the request, job or callback from entry to storage; a control that exists
  somewhere else in the codebase does not protect this path.
- **Do not accept "the UI does not show it".** The rule is about what the server allows, and the next client is not
  this UI.
