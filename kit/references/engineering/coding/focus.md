# Focus — You Ain't Gonna Need It

A principle of the coding rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Build what the story asks for, and nothing else.

## Rules

- **YAGNI-1 (MUST).** The story and its plan are the scope contract. No speculative fields, parameters, endpoints,
  enum values, configuration keys or feature flags. If you believe one is needed, propose it — do not ship it.
- **YAGNI-2 (MUST).** No dead code, no commented-out code, no "for future use" hooks. Delete what is unused; version
  control remembers it.
- **YAGNI-3 (SHOULD).** Extension points arrive with the second real case, not in anticipation of it (pairs with
  DRY-3).
- **YAGNI-4 (SHOULD).** Do not invent backward compatibility nobody asked for. A change to a shared contract is a
  release decision, not something to work around with an unused field.
- **YAGNI-5 (MUST).** YAGNI is not an excuse for a design that cannot be extended. Build today's requirement cleanly and
  in a way that does not preclude tomorrow's, without building tomorrow's.
- **YAGNI-6 (SHOULD).** Do not gold-plate the plan: no unrequested polish, extra validation, logging, metrics or
  refactors travelling with the story. File them as follow-ups.

## Reviewer checks

- Delete this addition: does any test fail? Does any line of the story break?
- Is there a requirement in the story for this, or a guess about the future?
- Did this PR grow beyond its plan? Which part of the diff is unrequested?
- Is dead, commented-out or "for later" code left where this change could remove it? (YAGNI-2)
