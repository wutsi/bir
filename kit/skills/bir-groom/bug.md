# Analyst: grooming an investigated bug

The analyst follows this playbook in *1. Enrich* of `SKILL.md`, for a bug
whose body has a `## Root cause` section.
The `bir-investigate` skill wrote that section.
Its `**Investigation:**` line links the full record: the ruled-out hypotheses
and the evidence.
Read it too (`~/.bir/kit/references/records.md`, *Reading*).
A bug investigated before has no such line, and holds them in its body.
The bug's QA entries follow `qa.md`, *Grooming a bug*.

## Check the root cause

Do not investigate again.
Check only that the finding still holds in the grooming worktree:

- the code or configuration that `## Root cause` names is still there;
- it still produces the failure as the section explains.

| The check | Do |
|---|---|
| it holds | enrich the bug |
| the faulty code is gone or changed | `GATE: question`, recommending `bir-investigate <id>` again |
| the code contradicts the explanation | `GATE: question`, with the contradiction, recommending `bir-investigate <id>` again |

Never plan a fix for a root cause that does not hold.

## Enrich

- Do not load `superpowers:brainstorming`. Why: the expected behavior is known,
  so there is no feature to explore.
- Keep every section the investigation wrote, and its `**Investigation:**` line,
  unchanged.
- Take the acceptance criteria from `## Expected` and `## Reproduction`. `AC1`
  is the behavior the fix restores.
- Add a criterion for each other place `## Impact` names with the same cause.
- When two fixes would behave differently for a user, decide which one, and
  record it (`~/.bir/kit/references/principles/decision.md`).
- Leave any other improvement out of scope, and name it there.

## Plan the fix

- The plan removes the root cause. A step that only hides the symptom is a plan
  defect.
- Its first code step writes the regression test from `## Reproduction`, and
  sees it fail (`TDD-4`).
- When the bug left wrong data behind, the plan repairs it. Otherwise it says
  that no data needs repair.
