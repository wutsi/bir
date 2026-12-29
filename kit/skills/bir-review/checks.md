# Reviewer: what to check

The reviewer checks the diff against this list in *2. Review* of `SKILL.md`,
in this order.

## Plan soundness

The plan is the spec the code is held to. Ask:

- Does it deliver the story's acceptance criteria?
- Does it mandate anything the repository rules forbid?
- Does it mandate anything a reasonable user would reject?

A plan defect is not the author's to fix. Neither of you may edit the plan.

- Report it as `OUTCOME: gate`, `GATE: plan`, `NEXT: revise <id>`, naming the
  plan line.
- The `analyst` then revises it, and you resume.
- Never pass the code, and never bend the code to a bad plan.
- The revision is not a round.

## Plan alignment

- Is every planned behavior present?
- Are deviations justified improvements?

**The decisions.**
Read the `Decided: …` lines of the story's comments and of the pull request.
When there is one, read the story's PRD too: its epic's `**PRD:**` link
(`~/.bir/kit/references/records.md`).

- A decision that contradicts the PRD, a criterion or the approved prototype is
  a finding.
- An open question the diff settles with no recorded decision is a finding
  (`DEC-3`).
- A decision you would have made differently is a note, never a finding.

## Evidence

Hold the diff and the pull request's text to
`~/.bir/kit/references/principles/evidence.md`.
Each of these is a finding:

- The code uses an endpoint, a field, a configuration key or a library call that
  you cannot find in the repository or in its documentation (`EVD-1`).
- The pull request claims a result that the diff or the checks contradict
  (`EVD-4`).
- A `Not verified: …` line covers an acceptance criterion.

Look it up yourself before you raise one.
Name where you looked.

## Code quality

- separation of concerns;
- error handling;
- edge cases;
- no duplication that should be shared.

## Architecture

- integration with the surrounding code;
- security;
- tenancy/authorization;
- performance.

**The project's architecture**, when `ARCHITECTURE.md` exists
(`~/.bir/kit/references/README.md`, *The architecture*).
Read it at `origin/<repository.default_branch>`, and compare the diff with it.

| The case | Is |
|---|---|
| the diff breaks a boundary the file describes, and the plan does not name the change | a finding: the code follows the file, or the change goes back to the plan |
| the diff makes a structural change the plan names | no finding: log it with `--after-merge` |
| the merged code already disagreed with the file before this diff | no finding: log it |

When the plan itself breaks a boundary and does not name the change, that is a
plan defect. Report it as *Plan soundness* says.

**The project documents.**
A diff that touches `PRODUCT.md`, `DESIGN.md`, `GLOSSARY.md` or
`ARCHITECTURE.md` at the repository root is a finding.
Why: only an alignment changes them, once the user approved each line.

Log what the diff makes wrong or missing in one of them, with `--after-merge`
(`~/.bir/kit/references/README.md`, *The contradictions log*).
It is never a finding or a note.

## Testing

- Tests verify real behavior, not mocks.
- The edge cases and failure paths are tested.
- The coverage gate holds, where `verify.coverage_gate` is true (the
  component's, else the profile's).

Every acceptance criterion has a unit or integration test named after its label
(`AC2 - …`).

- That test proves it through real behavior.
- An API criterion's test goes through the endpoint (`TDD-8`).
- A missing or weak one is an Important finding, unless the plan's `## QA` note
  says nothing in the repository can reach the criterion.
- For a `covered` criterion, that test is the only check.

A `covered` criterion the deployed environment could change (configuration, a
gateway, an integration, the logs) is a plan defect, reported as *Plan
soundness* says.

## Production readiness

- migrations, when the schema changed;
- backward compatibility;
- documentation;
- no obvious bug.

A change to a `kind: library` component's contract is checked in every component
that depends on it (`components[].depends_on`).
It stays compatible with whichever of them deploys first (`API-3`, `API-5`).

## Domain language

What the diff adds is named in one of these:

- the glossary's terms (`GLOSSARY.md`, when the file exists);
- the terms of the story's `## Glossary` section;
- the names the story's PRD proposes in its §10.

A word from a term's `_Avoid_` list:

| Where | Is |
|---|---|
| a published API, a schema, an event, a field or UI text | a finding: it is hard to revert, or a user sees it |
| an internal name or a comment | a note |

A diff that adds another `GLOSSARY.md`, or a `GLOSSARY-MAP.md`, is a finding
(`~/.bir/kit/references/README.md`, *The glossary*).

Existing code the diff does not change is out of scope.

## Instructions hygiene

- A diff to an `AGENTS.md` that describes one feature's behaviour is an
  Important finding. That behaviour is an endpoint, a page, a message, a field
  or an error sentence. Move it to a doc comment, a test or the plan (`DOC-3`).
- A file over its size budget after the diff is a finding too (`DOC-7`).

## Conflict resolution

It applies to these commits:

- a `Conflict-Pass` commit;
- the author's `chore: merge <default> into <branch>` commit that resolved a
  conflict.

Compare the merge commit against both parents: no side's intent is dropped.

A `Conflict-Pass` commit's resolved paths are also all on the allowlist of the
deployer's conflict playbook (`~/.bir/kit/skills/bir-deploy/conflict.md`).
The author's merge has no allowlist.
