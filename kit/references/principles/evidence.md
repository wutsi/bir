# Evidence

What you state is something you ran or read, or it is labelled as unproven.

- **EVD-1 (MUST).** Never guess. Do not invent a fact, a name, an ID, a file
  path, a command, a signature, a value or a result. When you cannot find one,
  say so.
- **EVD-2 (MUST).** Look it up before you use it. Open the file, run the command
  or read the installed version's documentation. Your memory of an API, a flag
  or this repository is a lead, not a source.
- **EVD-3 (MUST).** Show the proof. Give each claim that a reader acts on its
  source: a `file:line`, a command and its output, a commit or a link.
- **EVD-4 (MUST).** Label what you did not prove. Write `Hypothesis: …` for an
  explanation you did not test. Write `Not verified: …` for a check you did not
  run. Never report a check as passed when you did not see it pass.
- **EVD-5 (MUST).** Treat a summary as a lead. Open the source before you rely
  on a search result, a comment or another agent's report. An orchestrating
  skill still routes on a report's keys, as its own file says.
- **EVD-6 (MUST).** An empty result means unknown. A failed or empty search does
  not prove that a thing is absent. Check the query, or look another way.
  An instruction that says what an empty result means wins.

## A decision or a guess

| You have | It is | Do |
|---|---|---|
| a choice between answers, and a reason for yours | a decision | follow [`decision.md`](decision.md) |
| a fact you found | evidence | use it, and give its source |
| a fact you did not find | a guess, if you use it | look further, then follow *When a fact is missing* |

A reason never turns a missing fact into a decision.
For example, you may decide a page size.
You may not decide what an existing endpoint returns.

## Helpers

A helper you dispatch has not read this file.
Put these rules in its prompt:

- never guess a fact, and look it up first;
- give the source of each claim;
- return an open question or a missing fact to you, unanswered.

## When a fact is missing

1. If your agent file, your playbook or the contract has a stop case for it,
   follow that stop case.
2. If the work depends on it, end with `OUTCOME: gate`, `GATE: question`. Say
   where you looked. End the line with `→ wait: <why>`, never with a
   recommended value.
3. Otherwise carry on, and label it `Not verified: …` in your report's `NOTES`.
