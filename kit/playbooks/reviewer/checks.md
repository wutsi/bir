# Reviewer: what to check

The reviewer checks the diff against this list in *2. Review* of `reviewer.md`, in this order.

- **Plan soundness** — the plan is the spec the code is held to: does it deliver the story's acceptance criteria, and
  does it mandate anything the repository rules forbid or a reasonable user would reject? A plan defect is not the
  author's to fix (neither of you may edit the plan): report it as `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>`,
  naming the plan line, so the `analyst` revises it and you resume — never pass the code, and never bend the code to a
  bad plan. The revision is not a round.
- **Plan alignment** — is every planned behavior present, are deviations justified improvements?
- **Code quality** — separation of concerns, error handling, edge cases, no duplication that should be shared.
- **Architecture** — integration with the surrounding code, security, tenancy/authorization, performance.
- **Testing** — tests verify real behavior, not mocks; the edge cases and failure paths; the coverage gate where
  `verify.coverage_gate` is true (the component's, else the profile's).
  Every acceptance criterion has a unit or integration test named after its label (`AC2 - …`) that proves it through
  real behavior, an API criterion's through the endpoint (`TDD-8`): a missing or weak one is an Important finding —
  for a `covered` criterion it is the only check — unless the plan's `## QA` note says nothing in the repository can
  reach it.
  A `covered` criterion the deployed environment could change (configuration, a gateway, an integration, the logs) is
  a plan defect, reported as *Plan soundness* says.
- **Production readiness** — migrations when the schema changed, backward compatibility, documentation, no obvious
  bug. A change to a `kind: library` component's contract is checked in every component that depends on it
  (`components[].depends_on`), and stays compatible with whichever of them deploys first (`API-3`, `API-5`).
- **Domain language** — what the diff adds is named in the glossary's terms (`references.glossary`, when the file
  exists), or as the story's PRD proposes them in its §10. A word from a term's `_Avoid_` list in a published API, a schema, an event, a field or UI text is a
  finding (it is hard to revert, or a user sees it); in an internal name or a comment it is a note. A diff that touches
  the glossary's path, or adds a `GLOSSARY.md` or `GLOSSARY-MAP.md`, is a finding: the glossary is the user's, never
  changed in a PR (`~/.bir/kit/references/README.md`, *The glossary*). Existing code the diff does not change is out of scope.
- **Instructions hygiene** — a diff to an `AGENTS.md` that describes one feature's behaviour (an endpoint, a page, a
  message, a field, an error sentence) is an Important finding: move it to a doc comment, a test or the plan (`DOC-3`).
  A file over its size budget after the diff is a finding too (`DOC-7`).
- **Conflict resolution** — for a `Conflict-Pass` commit, or the author's `chore: merge <default> into <branch>`
  commit that resolved a conflict, compare the merge commit against both parents: no side's intent is dropped. A
  `Conflict-Pass` commit's resolved paths are also all on the allowlist of the deployer's conflict playbook
  (`~/.bir/kit/playbooks/deployer/conflict.md`); the author's merge has no allowlist.
