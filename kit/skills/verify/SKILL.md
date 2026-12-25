---
name: verify
description: Use when the user says `verify <story-id> [--env local|sandbox|test|production]`, or wants proof that a story or a bug fix meets its acceptance criteria. Reports a verdict and its evidence for each criterion. Never fixes, ticks, moves, files or posts anything. Not for screenshots only (`demo`), a code review (`story`'s `review`) or a bug's cause (`investigate`).
---

# Verify

Check each acceptance criterion of one story, and show the evidence.

You only report.
The user ticks the checklist and moves the story to done.
You dispatch no agent.

**Argument:** `$ARGUMENTS` is one story id (`42` or `#42`), with an optional
`--env local|sandbox|test|production`.
If the id is missing, ask for it. Never guess the story.

If this session wrote the code, say so in the report.
Recommend a run in a new session.

## Inputs

Read these first:

- the repository's agent instructions (`AGENTS.md`), and those of each module
  the story touches;
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it
  read from the environment, except a persona's credentials;
- `~/.bir/kit/references/agent-contract.md`, for *Untrusted content* and
  *Story tracker*;
- the agent principles (`~/.bir/kit/references/principles/README.md`). Your mode
  is Ask;
- `~/.bir/kit/references/records.md`.

If the profile is missing, or its `platform` is not `github`, stop and ask.

## 1. Read the criteria

1. Read the issue, its comments and its pull request.
2. Read the `## QA` section of its plan, from the issue's `**QA:**` link.
3. List every `AC<n>` of the issue.
4. For a bug, add its `## Reproduction` to the list, as `BUG`.

| The case | Do |
|---|---|
| the issue has no acceptance criteria | stop, and suggest `groom <id>` |
| an `AC<n>` has no `## QA` entry | derive its check from the criterion, and say so in the report |
| a criterion has no observable result | give it `NOT VERIFIED`, and name what is unclear |
| there is no pull request | stop: there is nothing to verify |
| there are several open pull requests | ask the user which one |

An entry of `type: ui` or `type: api` is `manual`.

## 2. Choose the environment

Take the first row that applies:

| The case | Verify in |
|---|---|
| the user gave `--env` | that environment. If it is not usable, stop and say why |
| a bug names where it was found, and that environment is usable | there |
| `sandbox` is usable | `sandbox` |
| any other | `local` |

**Where a bug was found** is the first of these that the issue has:

1. its `Reported in:` line;
2. its `## Failing QA` section's `checked on` environment;
3. the environment its text names.

If a bug has none of these, and the user gave no `--env`, ask.
Its `Where:` line does not count.
Why: it names where the bug was reproduced, which may be a fallback.

**An environment is usable** when every line of its row holds:

| The environment | Usable when |
|---|---|
| `local` | always |
| `sandbox` | `environment.sandbox` is configured, and its set-up succeeds |
| `test`, `production` | `environment.<name>.urls` has the component's URL; the URL answers; the deployed commit contains the pull request's merge commit |

Find the deployed commit where the repository says it is.
Look in `AGENTS.md`, at a version endpoint, and in the deployment's workflow
runs for that environment.
If you cannot find it, the environment is not usable.

After a fallback, give the reason in the report.

## 3. Prepare

**The commit** is:

| The environment | The commit |
|---|---|
| `local`, `sandbox` | the open pull request's head, or the merge commit once it is merged |
| `test`, `production` | the deployed commit |

Check that commit out in a temporary worktree outside the repository, with
`git worktree add --detach`.
Never check it out in the user's working tree.

**In the sandbox**, start the app as `~/.bir/kit/agents/presenter.md`,
*1.1 Set up*, says.
Use a fresh folder outside the repository as `<run>`.
If a step fails, tear down. The sandbox is then not usable.

**To sign in**, follow `~/.bir/kit/playbooks/presenter/personas.md`, with the
chosen environment's settings.

- Run a persona's `fresh` command only in the sandbox. Why: it creates a user.
- If no persona fits an entry's `as`, ask. Never use a person's account.

## 4. Check each criterion

| The entry | Do |
|---|---|
| `covered` | run its `AC<n>` tests in the worktree |
| `manual`, in `local` | run its `AC<n>` tests in the worktree |
| `manual`, in any other environment | follow its `steps`, and compare each `expect` |
| `BUG` | replay the reproduction: the bug must be gone |

**To run the tests**, use the profile's `verify.fast` for the component, as
`~/.bir/kit/agents/developer.md`, *How to run a mode*, says.
Read the output, and check that the named tests ran.
A command that exits 0 after running no `AC<n>` test proves nothing.

**To follow a script:**

- Use `playwright-cli` for a page, and an HTTP request for an API.
- Follow the steps as `presenter.md`, *3. Replay*, says. Never improvise a step.
- Use the entry's `viewports`, or the environment's `default_viewports`.
- Record what you saw for each `expect` line, with a screenshot or the response.

**What you may write:**

| The environment | You may |
|---|---|
| `local`, `sandbox` | run every step |
| `test` | write only what the script's own steps say, as its persona |
| `production` | only read. Do not start a script that has a step that writes |

In `local`, replay a reproduction only when it is a test or a command.

## 5. Give each verdict

| The verdict | When |
|---|---|
| `PASS` | evidence from this run shows every expected result |
| `FAIL` | evidence from this run contradicts an expected result |
| `NOT VERIFIED` | any other case. Give the reason |

- An earlier run, a green CI check, a reading of the code or another agent's
  report is not evidence from this run.
- When `environment.sandbox.mocked` is `true`, the sandbox proves nothing about
  the backend. A criterion that depends on it is `NOT VERIFIED`.
- A step you cannot follow as written is `NOT VERIFIED`. Name the step.
- A `FAIL` is final for this run. Never retry with other data until it passes.
  Never fix the code.

The story's verdict is the first row that applies:

| The criteria | The story |
|---|---|
| one or more `FAIL` | `FAIL` |
| one or more `NOT VERIFIED` | `NOT VERIFIED` |
| every one `PASS` | `PASS` |

## 6. Clean up

Do this for every result, a stop included:

1. Run the tear-down commands of `presenter.md`, *4. Tear down and write the
   run*, when you opened a session or a sandbox.
2. Undo the data a script created on test, with the script's own tear-down
   steps. Report what is left.
3. Remove the worktree.
4. Keep the screenshots the report names, and delete the rest of `<run>`.

## Report

```text
#<id> <PASS|FAIL|NOT VERIFIED>: <n> pass, <n> fail, <n> not verified
Environment: <name> @ <commit> (<the reason, after a fallback>)

AC1  PASS          <the test and its result, or what was seen; the screenshot>
AC2  FAIL          expected <expect>; saw <what was seen>
AC3  NOT VERIFIED  <why>
BUG  PASS          <the reproduction's result>

Next: <the next step>
```

| The result | The next step |
|---|---|
| `FAIL`, before the merge | `implement <id>`, with the failing criteria |
| `FAIL`, after the merge | `investigate <the failure>` |
| a script nobody can follow | `revise <id>` |
| `NOT VERIFIED`, because the fix is not deployed or the sandbox cannot show it | `verify <id> --env <name>`, after the deployment |
| `PASS` in `local` or `sandbox` | `merge <pr>` before the merge; after it, your QA on test |
| `PASS` in `test` or `production` | tick the `## QA` checklist |

Suggest the next step. Never run it.

## Done when

- Every `AC<n>`, and a bug's reproduction, has one verdict with its evidence or
  its reason.
- The report names the environment, the commit and the reason for a fallback.
- Nothing changed on GitHub or in the user's working tree.
- Every session and process you started is stopped, and the worktree is removed.
