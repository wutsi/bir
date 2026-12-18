# Manual QA: remove the tester agent

**Status:** approved 2026-12-18 · **Supersedes:** [`2026-12-11-qa-tester-design.md`](2026-12-11-qa-tester-design.md)

## Intent

QA after a deployment becomes a person's job, on purpose: the people on the project should spend their attention on
the specs (acceptance criteria, agreed QA scripts) and on verifying the deployed result, not on reading an agent's
report. The QA tests are still defined up front, from the acceptance criteria, at grooming time.

## Goals

- The analyst still ends every plan with a `## QA` section: one entry per acceptance criterion, agreed before code.
- Two entry types only:
  - `covered` — the code's tests prove it (`AC<n> - …` tests, TDD-8 unchanged); a `note` says why TEST adds nothing.
  - `manual` — a script a person runs on TEST: where to start, the steps, what to see (`expect`), and the approved
    prototype page when the criterion ends on one.
- The story's `## QA` checklist stays: the deployer ticks `(covered by tests)` items when it moves the story to testing
  (already true since v0.3.1); the person ticks the manual items.
- A failed manual check: the person files the bug. Grooming a bug reuses the failing script from its body.

## Non-goals and anti-goals

- No QA agent, no runner, no automated check on TEST, no evidence branch, no bug filed by an agent.
- Not a loss of rigour: every criterion still has an `AC<n>` test (TDD-8) and an agreed QA entry.

## Approaches

- **A — remove it all (picked).** Delete the tester, `references/qa/`, the `qa` profile block, the Playwright/Hurl
  installs, `qa <id>` and ship's QA phase. The manual-script format moves into the analyst's instructions.
- B — keep a small `qa` block (TEST URL, account names) for manual scripts: keeps config no agent reads. Scripts carry
  paths instead.
- C — keep the tester, off by default (roughly today): works against the intent.

## Decisions

- Removed: `kit/agents/tester.md`, `kit/references/qa/` (README, ui, api), the profile's `qa` block (schema and
  template), `tester` from the agent lists, `bir`'s Hurl and Playwright/Chromium install for the tester, the `story`
  skill's `qa <id>` mode, `ship`'s and `ship-sprint`'s QA phase and queue, and every `check_kit.py` check that exists
  only for the tester, with their tests.
- The manual-script fields (`ac`, `type`, `title`, `start`, `steps`, `expect`, `note`, `prototype`) are defined in
  `kit/agents/analyst.md`; `as` (a test account) stays as a free-text note of which account to use.
- Old plans: a `ui` or `api` entry is read as `manual` by whoever runs it; nothing breaks.
- Old profiles: a `qa` block is accepted by the schema as unused and `bir doctor` reports it as obsolete, to delete.
- `tracker.issue_labels.bug` stays: grooming recognises a bug by it; its description no longer names the tester.
- Changelog: a breaking `## Unreleased` entry; the release is a minor bump.
- The deck "How the bir agents ship software" is updated: no tester, QA is manual.

## Left to the builder

Wording across `LIFECYCLE.md`, `WORKFLOW.md`, READMEs and the skills; which `check_kit.py` checks still guard
something (keep the `covered`/checklist ones, re-pointed at analyst and deployer).

## Decisions after the process review (2026-12-18)

- `revise` never removes a link to an open bug: the user added it on a failed check.
- A rebuilt checklist item takes its suffix from the entry's type; the tick survives only an unchanged `AC<n>`, title
  and type. On a story in testing, `manual` → `covered` is ticked at once (its tests are merged).
- A bug's body carries `## Failing QA` (the entry, what was observed); grooming reuses its script under the bug's own
  `AC<n>`, as `manual`.
- A manual `start` names the component (`web: /orders/new`); the test account comes from the story or `AGENTS.md`,
  else the analyst asks.
- A bug link sits after the item's suffix; the deployer matches the suffix right after the title.
- `check_kit` also flags a project copy of the tester and an `agent_models.<harness>.tester` key, skips `${NAME}`
  values inside the obsolete `qa` block, and requires ` (covered by tests)` in both the analyst and the deployer.
- Out of scope, for a separate change: process gaps found on `main` that predate this change (the plan-gate loop on a
  refused criterion change, the deployer's worktree check during a sprint, its cleanup order, the "no approved head"
  gate, re-queuing dropped sprint stories).
