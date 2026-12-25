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

- Every agent reads every file of this folder before it acts
  ([`../agent-contract.md`](../agent-contract.md), *Start*).
- The agent's own file adds what is its own, such as its mode. It never restates
  a rule.
- Cite a rule by its ID, as in `DEC-2`.
- The levels are those of the engineering rule sets
  ([`../engineering/README.md`](../engineering/README.md), *Levels*).

## Adding one

Add a principle only when every agent needs it.
A rule for one agent goes in that agent's file.
Why: every agent pays for this folder on every run.

1. Write one file per principle, with its own rule prefix.
2. Add its row to the table above.
3. Add the file to `TIGHT_FILES` in `kit/scripts/check_kit.py`.
