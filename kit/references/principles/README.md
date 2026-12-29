# Agent principles

An agent principle says how an agent behaves, whatever its role.
The engineering rule sets ([`../engineering/`](../engineering/README.md)) say
what the work is held to.
Each file of a rule set is also called a principle.
Here, the word always means an agent principle.

| Principle | Rules | Governs |
|---|---|---|
| [`decision.md`](decision.md) | `DEC-*` | when an agent decides, when it asks, and how it records a decision |
| [`evidence.md`](evidence.md) | `EVD-*` | what an agent may state as a fact, and what it does when it cannot find one |
| [`writes.md`](writes.md) | `WRT-*` | how an agent writes what other people can see |

## How to read them

- Every dispatched agent reads every file of this folder before it acts
  ([`../agent-contract.md`](../agent-contract.md), *Start*).
- The agent's own file adds what is its own, such as its mode. It never restates
  a rule.
- Cite a rule by its ID, as in `DEC-2`.
- A SHOULD is the default, unless your report gives the reason not to follow it.
- A MUST here has no deviation. The `Deviation:` line of the engineering rule
  sets never excuses one.
- An agent principle wins over an agent file, a playbook and a skill. Those may
  add a case to it, and never remove one.

## The skills

A skill that runs in the session reads these files too:

| Skill | Reads | Its mode |
|---|---|---|
| `bir-prototype`, `bir-slice`, `bir-verify`, `bir-demo` | all of them | Ask |
| `bir-retro` | `evidence.md` and `writes.md` | none: it lists its open questions in the retro |
| `bir-story` | all of them | none: it relays an agent's question, and never answers it |

The `bir` agent reads all of them for a sprint, and its mode is the same as
`bir-story`'s.

An entry skill leaves them to the agent or the skill it starts.
The entry skills are `bir-prd`, `bir-investigate`, `bir-groom`,
`bir-implement`, `bir-review`, `bir-deploy`, `bir-ship` and `bir-align`.

## Adding one

Add a principle only when every agent needs it.
A rule for one agent goes in that agent's file.
Why: every agent pays for this folder on every run.

1. Write one file per principle, with its own rule prefix.
2. Add its row to the table above.
3. Add the file to `TIGHT_FILES` in `kit/scripts/check_kit.py`.
