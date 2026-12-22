# Purpose, minimisation and retention

A principle of the privacy rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Every field is a liability with a purpose, and a date after which it is only a liability.

## Rules

- **PRIV-1 (MUST).** Every personal field has a stated purpose and the feature that needs it. A field without a
  purpose is removed, not kept "in case".
- **PRIV-2 (MUST).** Collect and store the minimum: no optional field that is always empty, no copy into a second
  store for convenience, no full document where a derived value serves.
- **PRIV-3 (MUST).** Each category has a retention rule — document, record, event, log, backup — enforced by a job or
  a time-to-live, not by intention.
- **PRIV-4 (MUST).** Sensitive categories (identity documents, financial data, health, biometrics, precise location)
  are marked as such in the model and the plan, and they follow the stricter rules of
  [`sensitive-data.md`](sensitive-data.md).
- **PRIV-5 (SHOULD).** A new field or a new recipient changes the data classification in the same PR. A classification
  that lags the code is a finding.

## Anti-patterns

```kotlin
// Violates PRIV-1 and PRIV-2: a field with no feature, kept because it might help.
data class Person(val fullName: String, val birthDate: LocalDate?, val notes: String?)
```

Also: a scanned document kept after its data was extracted; a "temporary" export used once and forgotten; a copy of
production data in a test fixture.

## Reviewer checks

- Which feature reads this field? If none, why is it in the diff?
- Can a derived value replace the raw document here?
- What is the retention rule, and what enforces it?
- Which store now holds a second copy of this data?
