# Ship sprint: a gate nobody answers

Read when a gate's timer finishes on a gate still open (`SKILL.md`, *Unattended gates*).

The user's answer comes first. Send it to the session, as for any gate (*Reports*). The timer's finish later does
nothing.

When a timer finishes and the gate its label names is still open, take the agent's recommendations:

| The gate | Do |
|---|---|
| `GATE: question`, every line ending `→ recommended: …` or an acceptance-criteria change | resume the session with the text below and the lines, verbatim |
| `GATE: question`, a line ending `→ wait: …` or with no recommendation | keep the whole gate open for the user; say so in the run file and the report |
| `GATE: prototype` | resume with `Unattended: no answer within <n> minutes. The prototype you showed is approved as an assumed answer: record it.` |
| `GATE: plan` | take its yes: dispatch the `analyst revise <id>` the row says |
| `GATE: approval` | never times out: only the product owner can answer it |

The text for a `GATE: question`:

```text
Unattended: no answer within <n> minutes. Take your recommendations as assumed answers and record them (agent-report.md, An assumed answer):
```

A `GATE: plan` revision gates on its own when it changes a criterion. That gate has its own timer.

Log `gate.answer` with `decision=assumed` before the resume.

An answer the user sends after that no longer reaches the gate. Tell the user that the recommendations were taken. If
their answer differs, it needs a `revise <id>`, or a bug once the story is in testing.

Every assumed answer reaches the story's `## QA` checklist as an `Assumed — …` item. The user confirms it at QA, like
any other.
