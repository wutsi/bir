# QA runners

The `tester` agent runs a story's QA scripts after its deployment. Its core does not depend on the kind of test: it
checks the story, confirms the change is live, runs each script, publishes the evidence, writes one report and files
one bug on a failure. How a script is *run*, and what evidence it brings back, is a runner's job: one file per type,
in this folder.

| Runner | Type | Tests |
| --- | --- | --- |
| [`ui.md`](ui.md) | `ui` | a web page, in a browser, through Playwright |
| [`api.md`](api.md) | `api` | an HTTP API, through [Hurl](https://hurl.dev): the asserts are exact, the runner judges nothing |

## The script

The analyst writes the scripts at grooming, in the plan's `## QA` section: one fenced `yaml` list, one entry per
acceptance criterion. Every type shares these fields; a runner adds its own (its *Script fields*):

| Field | Meaning |
| --- | --- |
| `ac` | the criterion's label in the story body (`AC1`, `AC2`, …) |
| `type` | a runner's file stem in this folder (`ui`), `manual` or `covered` |
| `title` | one line, shown in the report |
| `expect` | the observable results, in plain language: text visible, an element present or absent, a URL, a count, a status, a response field |
| `note` | for `manual`: why no runner can check it; for `covered`: why a check on TEST would add nothing to the code's tests |

Every script is **order-independent and re-runnable**: it never relies on what another script, or an earlier run, left
behind. A clean precondition comes from its own account, unique names, or set-up and tear-down in its own steps.

The story's description carries the same entries as a `## QA` checklist, one `- [ ] AC<n> — <title>` item each: the
analyst writes it from the plan, the tester ticks what its run decided and links a failure's bug, the user ticks a
`manual` item once checked. The plan stays the source; the checklist only shows where QA stands.

## Picking a runner

The tester reads each script's `type` and loads `~/.bir/kit/references/qa/<type>.md`. `manual`, or a type with no
runner file here, is reported as *○ manual: not checked by the agent*. That is how a test type the kit does not
support yet degrades.

`covered` is reported as *◇ covered: checked by the code's tests, not by the agent*. It is for a criterion the deployed
environment cannot change: logic one module decides, that its own tests prove, with nothing on TEST (configuration, a
gateway, an integration, the logs, real data) to make it behave differently. Every criterion, `covered` or not, has
unit or integration tests carrying its label (`AC2 - …`, `TDD-8`), so the reviewer finds them by name; a script is a
second check on TEST. A `covered` entry has `ac`, `type`, `title` and `note`, and no
`expect`: nothing is observed on TEST.

## What every runner defines

A runner file has these five sections, in this order. `check_kit.py` fails a runner missing one.

- `## Script fields`: the fields this type adds to the shared ones.
- `## Profile block`: the `qa.<type>` keys it reads from `.agents/project-profile.yaml`.
- `## Prerequisites`: what the tester checks before running any script of this type, and the exact install command it
  reports when one is missing. A missing prerequisite ends the run `blocked`, with no report and no bug.
- `## How to run`: how one script becomes an execution, what the tester may adapt (how it finds things) and what it
  never may (`expect`).
- `## Evidence`: the files one script produces, their names, and the caption of its report row.

## Row states

Every runner reports each script as one of these:

| State | Meaning |
| --- | --- |
| ✓ passed | every `expect` held |
| ✗ failed | the product does not do what an `expect` says |
| ? could not check | a step could not be performed after the runner's retries, an `expect` is not observable as written, or the script broke the re-runnable rule. A script problem, never a product bug |
| ○ manual | `type: manual`, or its type's runner off (no `qa.<type>` block, or an empty base URL) |
| ◇ covered | `type: covered`: the code's tests check it, labelled with its `AC<n>` |

## Adding a type

1. Write `<type>.md` here with the five sections.
2. Add its `qa.<type>` block to `kit/project-profile.schema.json` and `templates/project-profile.yaml`.
3. Add a row to the table above.

The analyst picks a type from the runners present here, so no agent changes.
