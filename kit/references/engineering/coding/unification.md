# Unification — Don't Repeat Yourself

A principle of the coding rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Every piece of *knowledge* has one authoritative representation.

The unit is knowledge: a business rule, a threshold, an error code, a format. It is not text.

## Rules

- **DRY-1 (MUST).** Business rules, validation thresholds, error codes, date and amount formats, user-visible strings
  and status mappings exist in exactly one place. User-visible formatting goes through the module's formatter — never
  a hard-coded pattern or currency symbol.
- **DRY-2 (MUST).** Two identical blocks that change for different reasons stay separate. Naming the two rules
  differently in the PR is enough; unifying them is the bug.
- **DRY-3 (SHOULD).** Rule of three: tolerate the second occurrence, abstract on the third. Do not file a duplication
  finding against two occurrences of a genuinely business-rule-shaped thing — that is DRY-1.
- **DRY-4 (MUST).** Contracts and shared infrastructure live in released modules. A change there is a release — a
  deliberate step with its own version bump — never something to route around by copying the code or adding a
  dependency.
- **DRY-5 (MUST).** A shared abstraction must also pass SOC-1. An extraction that groups unrelated helpers is a DRY win
  and a SOC loss; SOC wins (*When the principles collide*, `README.md`).
- **DRY-6 (SHOULD).** Tests get shared fixtures and builders, not a private framework. Three lines of setup repeated
  in two tests do not need an abstraction.

## Anti-patterns

```kotlin
// Two copies, one knowledge: the maximum number of items per order.
// Correct fix: one constant used by the validation, the API message and the form.
const val MAX_ITEMS = 20
```

And the inverse: extracting `fun process(x: Any)` because two call sites looked alike this week.

## Reviewer checks

- If this rule changes tomorrow, how many places must I edit?
- Are these two blocks the same knowledge, or only the same shape?
- Does the new shared thing have a single concern, or is it a junk drawer?
