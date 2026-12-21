# Confidence — Tests first

A principle of the coding rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> The test defines the behaviour; the code is written to satisfy it.

## Rules

- **TDD-1 (MUST).** For new behaviour, write the failing test first, and report the red → green sequence in the PR. If
  you wrote the code first, say so — the reviewer will judge the tests harder.
- **TDD-2 (MUST).** Tests assert observable behaviour through the public surface, not private internals. A test that
  breaks when the implementation is refactored but the behaviour is unchanged is a defect in the test.
- **TDD-3 (MUST).** Use the test framework, assertion library, mocking library and fixture conventions the repository
  already uses. Never introduce a second one, and never mix assertion styles inside a file.
- **TDD-4 (MUST).** Every bug fix starts with a regression test that fails before the fix.
- **TDD-5 (MUST).** Coverage is a gate, not a goal. Never write a test whose only purpose is to touch a line, and never
  claim quality from a coverage number.
- **TDD-6 (SHOULD).** A refactor is a step of its own, not the epilogue of every green test. When the story or the plan
  calls for one, the existing tests pass before and after, and the PR names the suite that proved it. Never refactor
  code merely because you touched it (YAGNI-1, YAGNI-6).
- **TDD-7 (SHOULD).** Test names state the behaviour and the condition: `"rejects an order without a total"`, not
  `"testCreate2"`.
- **TDD-8 (MUST).** Every acceptance criterion has at least one test in the repository's unit or integration tests,
  named after its label (`AC2 - rejects an order without a total`), at the level the criterion is about: a unit test
  for logic one class or module decides; an integration test through the endpoint, with the application's own
  configuration, for what an API answers (a status, an error code, a field present or absent, a permission, tenant
  isolation). A manual QA check after the deployment is a second check, never the only one. The one exception is a
  criterion nothing in the repository can reach (the deployed log pipeline, a real email): the plan's `## QA` note
  says so.

## Reviewer checks

- If I revert the production change, does a test fail? Name it.
- Does any test assert an implementation detail rather than a behaviour?
- Are there new public branches with no test, or tests that only execute code?
- Does the diff refactor code the plan did not ask about? Name the planned step that covers it (TDD-6).
- Which test proves each acceptance criterion? Name it by its `AC<n>`; an API criterion's goes through the endpoint (TDD-8).
