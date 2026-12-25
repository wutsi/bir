# Coding principles

**Audience:** the `analyst` agent when the plan sets code structure, tests or
documentation, the `developer` agent before and after writing code, and the
`reviewer` agent when reviewing a pull request. Read
[`../README.md`](../README.md) first: the levels, the deviation protocol, the
binding rule (`BIND-1`), plan defects and precedence are there, shared by every
rule set.

**Binding.** Where a rule is phrased generically — "the module's formatter", "the repository's assertion library",
"the verification command" — it binds to whatever the repository's and the touched module's agent instructions
designate.

**The governing question.** *Can someone with no memory of your session safely change this code?*

## The rules

Each rule in one line. Its principle file holds it in full, with its examples, anti-patterns and reviewer checks, and
wins where the two differ.

### Modularity — Separation of Concerns: [`modularity.md`](modularity.md)

- **SOC-1** (MUST): A class or function has one concern, nameable as a single noun phrase with no "and" in it.
- **SOC-2** (MUST): Follow the module's existing layering; no layer reaches past the one behind it.
- **SOC-3** (MUST): Shared infrastructure lives in the module the repository designates for it, never copied into a
  second module.
- **SOC-4** (SHOULD): A change to one concern touches one package; a seam in the wrong place is said in the PR, not
  quietly widened.
- **SOC-5** (CONSIDER): Colocate tightly coupled parts of one component: conceptual separation, physical colocation.

### Clarity — Document your code: [`clarity.md`](clarity.md)

- **DOC-1** (MUST): Rename before you comment.
- **DOC-2** (MUST): No comment says *what* the code does, only *why* or a non-obvious rule; a library's public
  contract is the one exception.
- **DOC-3** (MUST): Documentation ships in the PR that changes the behaviour, where the feature lives (tests, plan,
  doc comment), never in the agent instructions files.
- **DOC-4** (SHOULD): One language per audience: the product's for what a user reads, the team's for code and docs,
  never mixed in a file.
- **DOC-5** (SHOULD): A function that needs more than two sentences of documentation is a KISS finding: split it.
- **DOC-6** (SHOULD): Prefer executable documentation, such as a test name that states the behaviour.
- **DOC-7** (MUST): An agent instructions file stays within its byte budget; a line survives only if no test, gate
  or code settles it.

### Unification — Don't Repeat Yourself: [`unification.md`](unification.md)

- **DRY-1** (MUST): Every piece of knowledge (a business rule, threshold, error code, format, user-visible string,
  status mapping) exists in exactly one place.
- **DRY-2** (MUST): Two identical blocks that change for different reasons stay separate.
- **DRY-3** (SHOULD): Rule of three: tolerate the second occurrence, abstract on the third.
- **DRY-4** (MUST): Contracts and shared infrastructure live in released modules; a change there is a release, never
  routed around.
- **DRY-5** (MUST): A shared abstraction must also pass SOC-1.
- **DRY-6** (SHOULD): Tests share fixtures and builders, not a private framework.

### Simplicity — Keep It Simple: [`simplicity.md`](simplicity.md)

- **KISS-1** (MUST): Implement the simplest thing that satisfies the plan and its tests; no layer, flag, one-adapter
  seam or dependency it does not need.
- **KISS-2** (MUST): Readability beats cleverness.
- **KISS-3** (SHOULD): Every new abstraction is justified by a requirement that exists now.
- **KISS-4** (SHOULD): Add no accidental complexity on top of the essential.
- **KISS-5** (SHOULD): Prefer the pattern the module already uses over a better one you know.
- **KISS-6** (CONSIDER): Of two designs that pass, choose the one you can explain in a paragraph, and say why in the
  PR.

### Confidence — Tests first: [`confidence.md`](confidence.md)

- **TDD-1** (MUST): For new behaviour, write the failing test first and report red → green in the PR.
- **TDD-2** (MUST): Tests assert observable behaviour through the public surface, not internals.
- **TDD-3** (MUST): Use the repository's test framework, assertion and mocking libraries and fixture conventions,
  never a second one.
- **TDD-4** (MUST): Every bug fix starts with a regression test that fails before the fix.
- **TDD-5** (MUST): Coverage is a gate, not a goal: no test only to touch a line.
- **TDD-6** (SHOULD): A refactor is its own step, only when the story or plan calls for one, with the tests green
  before and after.
- **TDD-7** (SHOULD): Test names state the behaviour and the condition.
- **TDD-8** (MUST): Every acceptance criterion has a unit or integration test named after its `AC<n>`, at the level
  it is about; an API criterion's goes through the endpoint.

### Focus — You Ain't Gonna Need It: [`focus.md`](focus.md)

- **YAGNI-1** (MUST): The story and its plan are the scope contract: nothing speculative.
- **YAGNI-2** (MUST): No dead, commented-out or "for future use" code.
- **YAGNI-3** (SHOULD): Extension points arrive with the second real case.
- **YAGNI-4** (SHOULD): Invent no backward compatibility nobody asked for.
- **YAGNI-5** (MUST): YAGNI is no excuse for a design that cannot be extended.
- **YAGNI-6** (SHOULD): No gold-plating: polish, validation, logging, metrics or refactors the plan did not ask for
  are follow-ups.

### Depth — Deep modules: [`depth.md`](depth.md)

- **DEEP-1** (SHOULD): A new module earns its interface by the deletion test; a pass-through wrapper is a finding.
- **DEEP-2** (SHOULD): Hide what callers need not know: fewer entry points, simpler parameters.
- **DEEP-3** (SHOULD): Small parts stay inside; never widen an interface only so a test can reach past it.
- **DEEP-4** (SHOULD): Accept dependencies rather than create them, and return results rather than mutate inputs.
- **DEEP-5** (SHOULD): Test across the seam by the dependency's kind: in-process, local stand-in, owned remote or
  third party.
- **DEEP-6** (SHOULD): Replace, don't layer: tests at a deepened interface replace those on the parts it absorbed.
- **DEEP-7** (CONSIDER): Design an interface twice, and say in the plan which won and why.

## When the principles collide

Rules conflict. Do not improvise; apply this order.

| Conflict | Resolution |
| --- | --- |
| DRY vs SOC | **SOC wins.** A shared abstraction spanning unrelated concepts is worse than the duplication. |
| DRY vs KISS | **Duplication wins until the third occurrence.** Unwinding a wrong abstraction costs more than the copy. |
| YAGNI vs SOC | **YAGNI wins.** Do not build a layer for a concern that does not exist yet. |
| SOC vs DEEP | **SOC judges the concern, DEEP the interface.** Split the implementation into single-concern parts behind one small interface; never split the interface to satisfy SOC-1. |
| DEEP vs TDD-6 | **Deepening is a refactor.** A reviewer flags a shallow module the change adds (DEEP-1); deepening existing code waits for a plan that asks for it. |
| YAGNI vs TDD | Never in conflict: tests are today's requirement, not speculation. |
| YAGNI-2 vs YAGNI-6 | **YAGNI-2 wins where the change can reach the code.** Dead code in a touched file or its immediate callers is deleted; a sweep past that is its own change. |
| TDD vs KISS | **Write the minimum to green, then stop.** Minimum-to-green may be ugly, deliberately, and it stays until a planned step cleans it (TDD-6). |
| KISS-1 vs KISS-5 | **The module's pattern wins for structure.** KISS-1 judges only the code the change adds inside it. |
| DOC vs KISS | Document the *why* only. Documenting the *what* duplicates the code (DRY-1). |
| This document vs another rule set | **The stricter rule wins.** A genuine tie follows [`decision.md`](../../principles/decision.md); nothing in another rule set licenses weakening a rule here. |
| Any principle vs a module boundary | **The boundary wins.** Contracts, shared modules, tenancy, authentication and signing are architecture, not style. |

When a case is genuinely not covered here, never pick a side silently.
Settle it as [`../../principles/decision.md`](../../principles/decision.md) says.

## Definition of done

Copy into the PR body.

- [ ] Each changed unit has one nameable concern (SOC-1)
- [ ] No new shared code outside its home module (SOC-3)
- [ ] No comment narrates what the code does; comments say only *why* (DOC-2)
- [ ] Behaviour changes are documented in the same PR, in tests/plan/doc comments — not in the agent instructions (DOC-3, DOC-7)
- [ ] Every business rule exists once (DRY-1); no wrong abstraction created (DRY-2)
- [ ] No abstraction, flag or dependency without a present requirement (KISS-1, YAGNI-1)
- [ ] No new pass-through module; tests cross the interface its callers use (DEEP-1, DEEP-3)
- [ ] A failing test was written first for each new behaviour (TDD-1); a regression test for each fix (TDD-4)
- [ ] Tests assert behaviour and fail if the behaviour is reverted (TDD-2)
- [ ] Every acceptance criterion has a unit or integration test named after its `AC<n>`; an API criterion's goes through the endpoint (TDD-8)
- [ ] No refactor rode along with the change; one the plan asked for kept the tests green before and after (TDD-6)
- [ ] No dead or speculative code (YAGNI-2, YAGNI-6)
- [ ] The repository's verification command passes locally
- [ ] A `Deviation:` line for every MUST that was not followed

## Reviewer protocol

- **Cite the rule, not your taste.** "KISS-3: this interface has one implementation and no requirement for a second" is
  reviewable. "I'd prefer it without the interface" is not.
- **Blocking** is a MUST, or a rule whose violation cannot be reverted cheaply. **Finding** is a SHOULD without a
  stated reason. **Suggestion** is a CONSIDER. Nothing else blocks.
- **Judge intent, not the checklist's letter.** A PR that ticks every box while producing an `OrderManager` has failed
  the governing question (above) — say so.
- **Do not demand a refactor the plan does not ask for (TDD-6)**, nor one the tests cannot protect. The missing safety
  net is a TDD finding first.
- **Do not widen the scope.** An improvement outside the story is a follow-up, not a review comment (YAGNI-6).
- **Approve when the code can be changed safely by a stranger**, not when it is perfect.
