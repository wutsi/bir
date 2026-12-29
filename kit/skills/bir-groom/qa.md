# Analyst: the plan's QA and the story's checklist

The analyst follows this playbook in three places:

- when it writes a plan's `## QA` section (*3. Plan*);
- when it links the plan from the story (*5. Close the loop*);
- in *Revise*.

## The plan's `## QA` section

Every plan ends with a `## QA` section.
It holds the checks agreed now, before any code exists, that the `tester` or a
person runs on TEST after the deployment.

- The `tester` follows each `manual` script after the deployment, and ticks what
  passed. It does not run a `covered` entry's tests again.
  So write each step and each `expect` so that it can be followed as written.
- The user checks what the `tester` could not verify.
- `bir-verify <story-id>` gathers the evidence when the user asks. It ticks
  nothing.
- The section holds one fenced `yaml` list, with one entry per acceptance
  criterion, in the order of the `AC<n>` labels.
- An optional `**Environment:** sandbox` line comes before the list.

**The environment.**
Without that line, the `tester` checks the story on TEST when TEST is usable.
With it, the `tester` checks the whole story in the sandbox, even when TEST is
usable.
Write it only when the profile has `environment.sandbox`, and one of these
holds:

- a script opens a record that exists only in the sandbox;
- every `manual` entry checks only what a page displays, and `AGENTS.md` or the
  user sends such stories to the sandbox.

Never write it when an `expect` depends on the real backend, such as saved data
or a server rule, and `environment.sandbox.mocked` is `true`.
Why: a mock cannot prove it.
`sandbox` is the only value.

````markdown
## QA

**Environment:** sandbox

```yaml
- ac: AC1
  ...
```
````

For each criterion, first ask one question.
Could the deployed environment make it behave differently from the code's tests?
Configuration, a gateway or proxy, an integration, the logs, real data or a flow
across components can.

| The answer | The entry |
|---|---|
| **no**: the criterion is logic one module decides | `type: covered` |
| **yes** | `type: manual` |

**A `covered` entry** has `ac`, `title` and a one-line `note` saying why a check
on TEST would add nothing.

- It has no `expect`. The developer proves it with tests named after its label
  (`AC2 - …`).
- A criterion only a unit test can trigger (a lost lock race, a deadlock, a
  clock edge) is `covered`, never `manual`.

**A `manual` entry** is a script a person follows on TEST.
The criterion keeps its `AC<n>` test as well.

- The script checks only what TEST can change.
- A part the repository's tests reach stays with those tests.
- A criterion nothing in the repository can reach (the deployed log pipeline, a
  real email) says so in its `note`. It is the only kind without an `AC<n>`
  test.

A `manual` entry has these fields:

| Field | Meaning |
| --- | --- |
| `ac`, `type`, `title` | the criterion's label, `manual`, and one line shown in the story's checklist |
| `as` | which test account to use: when the profile has `environment.sandbox.personas`, one of its keys (`admin`), the role whose `description` fits; otherwise in words (`a first-time user`, `an admin of tenant 1`). Never a credential |
| `start` | where the person starts, as `<components[].name>: <path>`: the name of the component whose TEST deployment it is, never its `kind`. For example `app: /orders/new`, or `app: POST /v1/orders` with its body |
| `steps` | what to do, one action per line, in the product's words (`Click "Pay"`), never a selector |
| `expect` | what the person must see, one observable result per line: text visible, an element present or absent, a URL, a count, a status, a response field. Never an implementation detail, never a judgement ("looks good") |
| `prototype` | when the criterion ends on a screen the approved prototype shows: that page's repo-root path, to compare with |
| `viewports` | optional: the `environment.sandbox.viewports` names the criterion is about, when it is about some devices only (`[mobile]` for "on mobile the filters collapse into a sheet"); omitted, `bir-verify` uses the profile's defaults |
| `note` | optional: anything the person needs that the steps do not say |

**Every script is order-independent and re-runnable.**
It never relies on another script's data, or on an earlier run's.
A clean precondition (an empty list, a first-time user) comes from one of these:

- its own account;
- unique names;
- set-up and tear-down in its own steps;
- the steps of `environment.test.before`, when the profile has them.

Those steps run once for the story, before its first script.
Every script and viewport of the story shares their data.
So never write a script that uses up what another one needs.
Name in `note` the data the script needs from them.

**The account.**

- Take it from the story, or from the repository's `AGENTS.md`.
- When neither names one, ask the user which to use.
- Never invent an account, and never write a credential.
- An `environment.sandbox.personas` key names a role, not an account. The
  person runs the script with their own account of that role.
  `bir-verify <id>` runs it with the profile's test account, so the two never
  share one.
- A script whose precondition is a new user needs a persona with `fresh` for
  `bir-verify` to follow it.

**An older plan.**
A plan groomed before QA became manual may have entries of `type: ui` or
`type: api`.
Read each as `manual`: a person follows it the same way.

## Grooming a bug

A bug is labelled `tracker.issue_labels.bug` (default `bug`).
Its body says where its QA entry comes from:

| The body has | The entry comes from |
|---|---|
| `## Failing QA`, with or without `## Root cause` | the failing QA entry the user copied there |
| `## Root cause` only | `## Reproduction` and `## Expected`, which `bir-investigate` wrote |
| neither | ask the user, and recommend `bir-investigate <id>`; never guess |

**From `## Failing QA`:**

- Reuse its `start`, `steps` and `expect` verbatim, as a `manual` entry under
  the bug's own `AC<n>`: the criterion the fix restores.
- Give that entry `note: was #<story> AC<n>`.
- Add an entry only for a criterion the bug adds.

**From `## Reproduction`:** write the entry as for any other story.
Its steps are the reproduction's, and its `expect` lines come from
`## Expected`.

## The story's checklist

The story's description ends with this checklist and the link lines.
Its `**PRD:**` line, when it has one, stays where it is.
A `UI: yes` story's `**Prototype:**` line
(`~/.bir/kit/skills/bir-prototype/story.md`, *After approval*) comes just before
`**Plan:**`.
`**QA:**` opens the plan at its `## QA` section, the story's test plan:

```text
## QA

- [ ] AC1 — <title> (manual)
- [ ] AC2 — <title> (covered by tests)

**Prototype:** <paths>; delta: <what the delta adds, or none>
**Plan:** https://github.com/<owner>/<repo>/blob/bir/.bir/stories/<id>/plan.md
**QA:** https://github.com/<owner>/<repo>/blob/bir/.bir/stories/<id>/plan.md#qa
```

The checklist is the QA at a glance.
Its `AC<n>` items add nothing the plan does not say: the plan stays the source.
A `Decided — …` or `Assumed — …` item records an answer, and is not a check.

- It has one `- [ ] AC<n> — <title>` item per entry of the plan's `## QA`, in
  its order.
- Each item carries the entry's `title` verbatim.
- After a `covered` entry's item comes ` (covered by tests)`; after a `manual`
  one, ` (manual)`. A `ui` or `api` entry of an older plan is `manual`.

Who ticks an item:

| The item | Ticked by |
|---|---|
| `covered` | the deployer, when it moves the story to testing |
| `manual` | the `tester`, when its check passes, adding ` — verified on test` or ` — verified on sandbox`; otherwise the user, once they have checked it on TEST; they link the bug they filed when it fails |
| `Decided — …` or `Assumed — …` | the user, when they agree with the answer |

**On a revised plan**, rebuild the checklist from the plan:

- Every item has its suffix rebuilt from the entry's `type`.
- An item whose `AC<n>`, title and type are unchanged keeps its box and any text
  after the suffix, such as a bug link:
  `- [ ] AC3 — <title> (manual) — #6555`.
- Any other item starts unticked.
- An `- [ ] Assumed — …` item (`agent-report.md`, *An assumed answer*) is not
  from the plan. Neither is a `- [ ] Decided — …` item (`decision.md`).
  Keep both kinds, their boxes included, after the `AC<n>` items.
- On a story in `tracker.statuses.in_testing`, tick at once a `manual` entry
  that becomes `covered`: its tests are already merged.
