# Engineering rule sets: how to read them

A rule set is the vocabulary the agents build, plan and review against
(`KISS-3`, not "I'd prefer it without the interface"). Each agent reads its own rule sets
([`../README.md`](../README.md), *Rules per agent*). This file holds what every
set shares: read it once, before any set.

## The shape of a rule set

A rule set is a folder, `engineering/<id>/`:

- **`README.md`, its index.** Its audience, its governing question, its bindings, **every rule in one line** (its ID,
  its level and the rule in a sentence, grouped under the principle file that holds it), then what spans the
  principles: when they collide, the definition of done and the reviewer protocol.
- **One file per principle.** The principle's rules in full, with their examples, its anti-patterns and its reviewer
  checks.

Every set is split this way.

## What to read, and when

- **Always:** this file, and the index of every set your agent reads
  (`../README.md`, *Rules per agent*).
- **A principle file** before a decision that turns on one of its rules, before a `Deviation:` from one, and before you
  cite one in a finding. The index line is a summary: the principle file holds the rule, and wins where they differ.
  - The `designer`: the `web` principles *Prototype design process* and
    *Design system and content* always, and `privacy` when the prototype shows
    personal data.
  - The `analyst` and the `developer`: the principle files of what the plan's
    steps or the code touch — a new module (*Depth*), a new abstraction
    (*Simplicity*, *Unification*), a test strategy (*Confidence*), a new field
    or flag (*Focus*).
  - The `reviewer`: for each set it reads, every principle file whose subject
    the diff touches. A diff that changes code touches every principle of the
    coding set; a diff of documentation only, none of them.

## Levels

Every rule carries an ID and one of three levels:

| Level | Meaning for the agent doing the work | Meaning for the reviewer |
| --- | --- | --- |
| **MUST** | Do it, or record a `Deviation:` (*Deviation protocol*). | Blocking finding. |
| **SHOULD** | Do it unless there is a reason not to. | Finding, unless the PR states the reason. |
| **CONSIDER** | Weigh it, decide, move on. | Suggestion at most. |

## Deviation protocol

You may break a MUST. You may not break it silently. Any deviation goes in the PR description, one line per rule, with
its reason:

```
Deviation: KISS-3 — added the dispatcher interface because the plan requires
two implementations (e-mail and messaging) in the same story.
```

A deviation with a real reason is engineering. A deviation without one is a finding.

**Security, privacy and tenancy.**
A deviation from a MUST of one of these three sets needs the user's approval
first ([`../principles/decision.md`](../principles/decision.md), *Always ask*).
Record the approval in a story comment.
The `Deviation:` line ends with `(approved by the user: <the comment's link>)`.

## Binding

These rules are project-agnostic. Before applying them, read the repository's agent instructions and the touched
module's: they supply the names, frameworks and invariants the rule sets deliberately omit. Where a rule is phrased
generically, it binds to whatever those files designate; each set's index names its own generic terms. If they are
silent, the binding is an open question: settle it as
[`../principles/decision.md`](../principles/decision.md) says.

**BIND-1 (MUST).** If the repository has no mechanism that a rule depends on, report it — do not invent one as part of
an unrelated story.

## Plan defect

A plan that requires a MUST violation is a plan defect, not an override: the plan is authoritative only where it does
not contradict a MUST. Raise it, and never inherit it.

- The developer raises it before starting.
- The reviewer raises it as `GATE: plan` (`checks.md` *Plan soundness*), never as a finding.

## Precedence and portability

The repository's agent instructions (`AGENTS.md`), the touched module's instructions and the story's plan win over a
rule set, except where the plan requires a MUST violation (*Plan defect*). A rule set wins over the agents' generic
defaults. When they disagree, they win and the rule set is wrong — fix it.

The rule sets are project-agnostic and meant to be reused by other repositories: they name no repository, module or
framework, and their code samples are illustrative. Repository values live in the repository's agent instructions and
in its project profile.

## The governing question

None of these rules is about aesthetics. Each set has one governing question, in its index, and each of its rules
answers it. If a rule stops serving that question in a specific case, say so rather than obeying its letter.
