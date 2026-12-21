# Ship sprint: a gate nobody answers

Read when a gate's timer finishes on a gate still open (`SKILL.md`, *Unattended gates*).

The user's answer first: it goes to the session, as any gate's (*Reports*), and the timer's finish later does
nothing. A timer that finishes on the gate its label names, still open, takes the agent's recommendations:

- `GATE: question` — every line ends `→ recommended: …`, or is an acceptance-criteria change: resume the session with
  `Unattended: no answer within <n> minutes. Take your recommendations as assumed answers and record them
  (agent-report.md, An assumed answer):` and the lines, verbatim. A line that ends `→ wait: …`, or carries no
  recommendation, keeps the whole gate open for the user: say so in the run file and the report.
- `GATE: prototype` — resume with `Unattended: no answer within <n> minutes. The prototype you showed is approved as an
  assumed answer: record it.`
- `GATE: plan` — take its yes: dispatch the `analyst revise <id>` the row says. The revision gates on its own when it
  changes a criterion, and that gate has its own timer.
- `GATE: approval` never times out: it is the product owner's.

Log `gate.answer` with `decision=assumed` before the resume. An answer the user sends after that is no longer the
gate's: tell them the gate was taken, and that a different answer is a `revise <id>` or, once the story is in testing,
a bug. Every assumed answer reaches the story's `## QA` checklist as an `Assumed — …` item, which the user confirms at
QA like any other.
