# Third parties and models

A principle of the privacy rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> A provider is a recipient, and a recipient is a data-protection decision.

## Rules

- **PRIV-11 (MUST).** A third-party call carries only what it needs: derived values over raw documents where
  possible, the minimum prompt, no identifier that the task does not require.
- **PRIV-12 (MUST).** The vendor's retention, training and sub-processor terms are a recorded decision in the
  repository's provider register. A provider that keeps data longer than the purpose is not used for that purpose.
- **PRIV-13 (MUST).** Personal data never reaches a log, an error tracker, an analytics event, an e-mail subject or a
  push title. The access log PRIV-8 requires is the single exception: it names who and what, never the content.
- **PRIV-14 (MUST).** A call to a model service is a recipient like any other: the prompt, the data and the output
  are classified, the model's output is untrusted input, and a human decision the product depends on is not delegated
  to the model silently.
- **PRIV-15 (SHOULD).** The register names each recipient, its purpose, the categories it receives and the country of
  processing. A new recipient is a PR change, not a support ticket.

## Anti-patterns

```kotlin
// Violates PRIV-11, PRIV-13 and PRIV-14: the raw document, an identifier, and the
// result used as the final decision.
val answer = model.ask("Who is ${person.email}? Here is the ID: $documentBase64")
```

Also: an analytics SDK added for a dashboard; a prompt containing every field of the record "for context"; a model
output written to the database with no validation.

## Reviewer checks

- Which recipient receives this, and what is the minimum it needs?
- Does the register cover this call and these categories?
- Does the prompt or the payload carry an identifier the task does not need?
- Is the model's output treated as untrusted input?
