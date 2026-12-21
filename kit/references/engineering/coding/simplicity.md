# Simplicity — Keep It Simple

A principle of the coding rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Add no complexity the requirement did not ask for.

"Simple" means few moving parts and nothing tangled — not "short", not "familiar", not "fewer files".

## Rules

- **KISS-1 (MUST).** Implement the simplest thing that satisfies the plan and its tests. Extra layers, generics,
  configuration flags, interfaces with one implementation and new dependencies are all complexity with a cost, paid by
  every future reader. A port whose second implementation is the in-memory or mock adapter its tests use has two: the
  test is a real case (DEEP-5). A seam with one adapter and no test crossing it with another is indirection.
- **KISS-2 (MUST).** Readability beats cleverness. No chained one-liners that need a comment to decode, no reflection
  where a direct call works, no clever type tricks.
- **KISS-3 (SHOULD).** Every new abstraction is justified by a requirement that exists *now* (see YAGNI-1). "It will be
  cleaner later" is not a justification; "the plan requires two implementations" is.
- **KISS-4 (SHOULD).** Do not add accidental complexity on top of essential complexity. The domain may be hard; your
  code adds nothing to it.
- **KISS-5 (SHOULD).** Prefer the pattern the module already uses over a better pattern you know. Consistency is a
  simplification for the reader.
- **KISS-6 (CONSIDER).** When two designs both pass the tests, choose the one you can explain in one paragraph, and say
  in the PR which one you chose and why.

## Reviewer checks

- Count the new abstractions in this diff. Is each one load-bearing today?
- Can I follow the happy path in one read, without opening another file? If not, is that essential or accidental?
- Is this "simple" only because it is familiar to its author?
