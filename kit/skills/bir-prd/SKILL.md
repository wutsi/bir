---
name: bir-prd
description: Use when the user says `bir-prd <feature>`, or a feature needs a product requirements document before UI design or planning — the user asks for a PRD, a product brief, or a product-level description of a feature for the designer.
---

# PRD

A designer and a planner build from the PRD.
Write it **after** the user answers the questions, never instead of asking them.

## Entry — `bir-prd <feature>`

Step 1 of the workflow: **`bir-prd`** → `bir-slice` → `bir-groom` → `bir-ship`.

When you are **not** the `product` agent, you are the entry point.
Do not write the PRD yourself.

- If the feature is missing, ask the user for it.
- If the agent is missing, report a block. Never write the PRD yourself instead.

You dispatch two agents, one after the other.
Neither dispatches the other.

1. **The PRD.** Dispatch the `product` agent in the foreground, with the feature
   in the user's words. Dispatch it as the `bir-story` skill's *Dispatch* says
   (`~/.bir/kit/skills/bir-story/SKILL.md`): the agent ID, the repository path,
   the harness and the model.
2. **Its report.** Act on it:

   | The `product` reports | Do |
   |---|---|
   | `OUTCOME: gate` | show the user the question, or the PRD to approve; resume the same session with the answer |
   | `OUTCOME: handoff` | the PRD is approved and has screens: go to step 3 |
   | `OUTCOME: done` | the PRD is published: go to step 5 |
   | `OUTCOME: blocked` | report `NOTES`, and stop |

3. **The prototype.** Dispatch the `designer` as
   `~/.bir/kit/skills/bir-prototype/SKILL.md`, *Dispatch the build*, says. Its
   brief is below. Repeat until the user approves the prototype.
4. **The publication.** Resume the `product` with
   `The prototype is approved: publish.` Then go back to step 2.
5. **The end.** Report the PRD's path and its summary, then the next command:

```text
Next: bir-slice PRD-NNN
```

**The designer's brief** contains:

- the PRD's absolute path, and its §6, §7 and §11;
- the prototype directory, `.bir/prd/<NNN>-<slug>/prototype/`, absolute in the
  `product`'s worktree (`WORKTREE`);
- for a new `prototype/`, its baseline: the affected component's standing
  prototype, `docs/prototype/<component>/`, when it exists. `<component>` is the
  component's `name` in the profile;
- the absolute worktree path;
- the modules, screens, states and sample data the PRD carries.

**An answer that changes the product.**
The user's answer or feedback on the prototype may change what the PRD says.

1. Resume the `product` with
   `The prototype changes the product: <the answer>. Update the PRD.`
2. Wait for its `OUTCOME: handoff`.
3. Resume the `designer` with the answer, and tell it to read the PRD again.

Why: the prototype never decides the product.

**A harness that cannot resume a child** dispatches the `product` again.
Give it the PRD's path, the worktree and the same message.

**The user stops before the end.**
Publish nothing, and keep the worktree.
Name it, and say that `bir-prd <feature>` continues from it.

When you **are** the `product`, the rest of this skill is your procedure.

## Inputs

**The product document.**
Treat what it answers as settled.

- Link to it, rather than copy it.
- If the feature would contradict it, stop, and put the contradiction to the
  user.
- Never create or edit the product document.

**The glossary.**
The glossary is the domain language every PRD speaks
(`~/.bir/kit/references/README.md`, *The glossary*).

- The user owns the glossary. Never create, edit or overwrite it, and never let
  a skill you load do so.

**The issue.**
Read the issue when one exists, and every file it references.
Do not ask what they answer.

**The index.**
Read `.bir/prd/README.md`, the PRD index, as the `product` agent brought it into
its worktree.
PRDs are records on the `bir` branch (`~/.bir/kit/references/records.md`).

If a PRD already exists for this feature, update its folder. Do not fork it.

## 1. Intent — `brainstorming`

Invoke the `brainstorming` skill for the what and the why. It covers, in order:

1. the open questions, in the user's own words;
2. the approaches, with their trade-offs.

Do not write its design doc, and do not invoke `writing-plans`.
Why: the PRD is the design artifact.

Keep its material for §1–§4 of the template.

## 2. Decisions — `grilling`

Invoke the `grilling` skill.
Every empty slot of the template is an open decision.
Together they are the skill's frontier.

- Ask the whole frontier in numbered rounds, each with your recommended answer.
- Settle §2, §5–§8 and §10 slot by slot.
- Record every settled decision in §9, with the user's reason.
- Record domain terms in §10.

Never load `grill-with-docs` or `domain-modeling`.
Why: both write the glossary and ADRs as the interview goes.

Hold the language to the glossary yourself, read-only:

- **Challenge a conflict.** A word the user uses against its glossary meaning is
  a question in the next round. So is a word from a term's `_Avoid_` list. For
  example: "The glossary defines *cancellation* as X; you seem to mean Y.
  Which is it?"
- **Sharpen a fuzzy word.** For an overloaded word (`account`: the customer or
  the user?), propose a canonical term, with your recommendation.
- **Probe with scenarios.** Settle where one concept ends and the next begins
  with a concrete edge case, not a definition.
- **Propose, never write.** Put every new or changed term in §10, as a proposed
  glossary change, for the user to make. If the feature contradicts a
  definition, put it to the user, like a contradiction of the product document.

Write no ADR. Record a decision in §9.

Never fill a slot with a guess.

Some decisions change what gets built, and the user cannot answer them.
Such a decision stays open:

- mark it blocking in §9;
- do not hand the PRD to design.

In either phase, do not re-ask what the product document or the other phase
settled.

## 3. Write

**First check that the interview left the glossary alone.**
In the worktree, this prints nothing:

```bash
git status --porcelain --ignored -- GLOSSARY.md ':(glob)**/GLOSSARY.md' ':(glob)**/GLOSSARY-MAP.md' ':(glob)**/docs/adr/**'
```

Anything the command prints was written by a skill.

1. Undo it: `git restore` a tracked file, delete an untracked one.
2. Tell the user what was written.
3. Move the terms to §10.

Never commit or publish it.

**The folder.**
Create `.bir/prd/<NNN>-<slug>/`, and write its `README.md` from
`prd-template.md` in this directory.

- `NNN` is the next free three-digit number in `.bir/prd/README.md`. Never reuse
  one.
- The folder is `NNN-<slug>`.

The folder is the PRD's home:

| Path | Holds |
|---|---|
| `README.md` | the PRD |
| `prototype/` | the HTML the designer builds |
| `images/` | screenshots and diagrams the PRD embeds |
| `plans/` | the plans of the epic's stories |

Add the artifact folders as their content arrives.

**The index row.**
Add or update the PRD's row in `.bir/prd/README.md`: number, slug, status, story
link, prototype path.

- Status is `draft` until the owner approves, then `ready`.
- The header's `**Status:**` always carries the same value as the index row's
  Status. Set both together.
- The `product` agent fills the prototype column once the user approved the
  prototype.
- When `.bir/prd/README.md` is not published yet:
  - start it as a copy of `docs/prd/README.md`, when that exists, so the numbers
    carry on (`records.md`, *Writing* 3);
  - else create it with those columns.

**The header.**
Set the header's `UI: yes|no` during the interview.
A `yes` makes §6 and §11 required, on top of §2 and §7, the template's
designer-critical sections.

**The citation.**
Cite the PRD as `PRD-NNN`, never by its path.
Why: the id survives a folder rename.
`bir-slice` writes the citation into the epic and stories it files.

**The writing.**

- Write in English. Write the UI copy examples in the profile's
  `product.ui_language`.
- Write one screen per row, and one line per fact.
- Aim for 1,000–1,500 words. If the feature does not fit, split it into several
  PRDs.
- Product level only: no requirement IDs, data schema, endpoints, status enums,
  estimates or test plans. The plan owns implementation.
- Name the metrics to instrument. Never invent a target, baseline or figure. The
  anti-fabrication rules in the product document apply.

## 4. Gate

1. Show the path and a five-line summary.
2. List §10's proposed glossary changes, for the owner to make themselves.
3. Ask for approval.

| The owner | Do |
|---|---|
| approves | *After the approval*, below |
| does not approve | go back to §2 |

**After the approval:**

1. Set the index row's Status and the header's `**Status:**` to `ready`.
2. When the PRD was written for an existing issue, cite `PRD-NNN` in that issue.
3. Stop. Never write the plan, a prototype, or code.

The `product` agent's own file says what follows: the handoff for `UI: yes`, or
the publication.

## Red flags

| Thought | Reality |
|---|---|
| "I'll make reasonable assumptions" | That is a decision the user never made. Ask, or mark it blocking. |
| "A PRD is stronger with FR IDs and a data model" | That is the plan. The PRD states what users get and why. |
| "More detail helps the designer" | The designer needs screens, states, roles and data. Forty requirements do not help. |
| "I'll add a prototype brief at the end too" | §6 is the brief. §11 only adds the module, directory and sample data. |
| "I know the target metric" | Name the metric. Never invent a number. |
| "The product document is stale, I'll fix it" | Put the contradiction to the user. The product document has its own owner. |
| "I'll add the new term to the glossary now" | Propose it in §10. The user owns the glossary, and no agent writes it. |
| "`grill-with-docs` asks better questions" | It also writes the glossary and ADRs. Use `grilling` and hold the language yourself. |
| "The prototype belongs in the module tree" | The designer builds in the PRD's `prototype/`. The implementation ports the prototype to the module. |
