# Ship sprint: a gate nobody answers

Read when a gate's timer finishes on a gate still open (`SKILL.md`, *Unattended gates*).

The user's answer comes first. It goes to the session, as any gate's (*Reports*), and the timer's finish later does
nothing.

A timer that finishes on the gate its label names, still open, takes the agent's recommendations:

| The gate | Do |
|---|---|
| `GATE: question`, every line ending `→ recommended: …` or an acceptance-criteria change | resume the session with the text below and the lines, verbatim |
| `GATE: question`, a line ending `→ wait: …` or with no recommendation | keep the whole gate open for the user; say so in the run file and the report |
| `GATE: prototype` | resume with `Unattended: no answer within <n> minutes. The prototype you showed is approved as an assumed answer: record it.` |
| `GATE: plan` | take its yes: dispatch the `analyst revise <id>` the row says |
| `GATE: approval` | never times out: it is the product owner's |

The text for a `GATE: question`:

```text
Unattended: no answer within <n> minutes. Take your recommendations as assumed answers and record them (agent-report.md, An assumed answer):
```

A `GATE: plan` revision gates on its own when it changes a criterion. That gate has its own timer.

Log `gate.answer` with `decision=assumed` before the resume.

An answer the user sends after that is no longer the gate's. Tell them the gate was taken. A different answer is a
`revise <id>`, or a bug once the story is in testing.

Every assumed answer reaches the story's `## QA` checklist as an `Assumed — …` item. The user confirms it at QA, like
any other.
