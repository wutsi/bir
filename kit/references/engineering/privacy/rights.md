# Rights and lifecycle

A principle of the privacy rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Access, rectification, export and deletion are features, not favours.

## Rules

- **PRIV-16 (MUST).** Each right the product owes its users — access, rectification, export, deletion — has a route,
  an authorization rule and a test. It is not an operator's manual query.
- **PRIV-17 (MUST).** Deletion removes or anonymises the data across every store it reached — database, files, search
  index, caches, derived copies — and states what it cannot remove, such as backups under a retention policy.
- **PRIV-18 (MUST).** The legal basis (consent or other) is recorded with its version, timestamp and source. A new
  purpose re-asks; a reuse of an old consent for a different purpose is a finding.
- **PRIV-19 (MUST).** Production personal data is never copied into tests, a development database or a prototype.
  Fixtures are synthetic.
- **PRIV-20 (SHOULD).** A person can see what the product holds about them without contacting support, and correct
  what is wrong.
- **PRIV-21 (SHOULD).** An export is complete and machine-readable, and it is itself protected like the data it
  contains.

## Reviewer checks

- Which route exercises this right, and who may call it?
- When this row is deleted, which stores still hold it?
- Is this consent recorded with its version and purpose?
- Does any fixture or seed in this diff contain a real person?
