# Clarity — Document your code

A principle of the coding rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Code says *what*. Documentation says *why*, and only when the code cannot.

The reader has no memory of your reasoning, and the reader may be an agent working from the code alone.

## Rules

- **DOC-1 (MUST).** Rename before you comment. A comment compensating for a bad name is a rename request, not
  documentation.
- **DOC-2 (MUST).** No comment says *what* the code does. A comment above a line or a block that narrates it is a
  finding: name the thing instead — extract a function or a variable, or rename (DOC-1). A comment says only what the
  code cannot: *why* (a constraint from outside the code, a deliberate non-validation, an issue link) or a non-obvious
  rule (error codes in the order they are checked). The one exception is the public contract of a `kind: library`
  component: a doc comment on each public type and method, saying what it is for and what it guarantees.
- **DOC-3 (MUST).** Documentation updates ship in the same PR as the behaviour change. A stale doc is worse than no doc:
  delete it rather than leave it wrong. A feature's behaviour is documented where it lives — the names of its tests,
  its plan, and its doc comment where DOC-2 allows one — never in the agent instructions files (`AGENTS.md`). Those
  change only when a convention or a cross-cutting rule changes, and never narrate an endpoint, a page, a message's
  wording or a field: a paragraph that describes one feature is a finding, moved to a test or the plan, or dropped.
- **DOC-4 (SHOULD).** One language per audience: the product's language for anything a user reads (pages, e-mails,
  contracts), the team's working language for code, comments, logs and docs. Never mix the two inside a file.
- **DOC-5 (SHOULD).** If a function needs more than two sentences of documentation to be understandable, that is a KISS
  finding, not a documentation task. Split it.
- **DOC-6 (SHOULD).** Prefer executable documentation where the repository already has it: a test name that states
  behaviour beats a paragraph describing it.
- **DOC-7 (MUST).** An agent instructions file stays within its size budget, measured in bytes because that is what a
  session pays for it (the repository's instructions set the budget; a check enforces it). A line survives only if it
  is a rule an agent could break and no test or doc comment enforces it — a line a gate, a test or the code already settles
  is dropped. A change that would exceed the budget replaces or prunes text in the same PR rather than appending.

## Anti-patterns

```kotlin
// Increments the counter.            ← restates the code
counter++

// Skips the credit check for prospects: they have no history yet,
// and the check would reject a legitimate first contact (#1042).
if (customer.isProspect) return true
```

## Reviewer checks

- Does any comment describe *what* the next line or block does? That is a finding (DOC-2), not a note.
- Does the diff change behaviour that a README, the public documentation or a module's instructions describe, without
  touching it?
- If a README was edited, is every CI-managed block (badges, generated tables) intact?
