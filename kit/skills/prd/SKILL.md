---
name: prd
description: Use when the user says `prd <feature>`, or a feature needs a product requirements document before UI design or planning — the user asks for a PRD, a product brief, or a product-level description of a feature for the designer.
---

# PRD

A PRD is the product truth a designer and a planner build from. It is written **after** the questions are answered,
never instead of them.

## Entry — `prd <feature>`

Step 1 of the workflow: **`prd`** → `slice` → `groom` → `ship`.

When you are **not** the `product` agent, you are the entry point. Do not write the PRD yourself.

- A missing feature is a question for the user.
- A missing agent is a block, never a reason to do it yourself.

1. Dispatch the `product` agent in the foreground, with the feature in the user's words. Dispatch it as the `story`
   skill's *Dispatch* says (`~/.bir/kit/skills/story/SKILL.md`): the agent ID, the repository path, the harness and
   the model.
2. Relay each of its gates to the user: a question, the PRD's approval, or the prototype's paths. Resume the same
   session with the answer.
3. When it is done, report the PRD's path and its summary, then the next command:

```text
Next: slice PRD-NNN
```

When you **are** the `product`, the rest of this skill is your procedure.

## Inputs

**The profile.** Read `.agents/project-profile.yaml`, each `${NAME}` in it read from the environment.

**The product document.** When the profile names a `references.product_doc` and that file exists, read it before the
first question.

- Treat what it answers as settled.
- Link to it, rather than copy it.
- If the feature would contradict it, stop, and put the contradiction to the user.
- Never create or edit the product document.

**The glossary.** When the profile names a `references.glossary` and that file exists, read it before the first
question too.

- It is the domain language every PRD speaks (`~/.bir/kit/references/README.md`, *The glossary*).
- It is the user's. Never create, edit or overwrite it, nor let a skill you load do so.

**The issue.** Read the issue when one exists, and every file it references. Do not ask what they answer.

**The index.** Read `.bir/prd/README.md`, the PRD index, as the `product` agent brought it into its worktree. PRDs are
records on the `bir` branch (`~/.bir/kit/references/records.md`).

If a PRD already exists for this feature, update its folder. Do not fork it.

## 1. Intent — `brainstorming`

Invoke the `brainstorming` skill for the what and the why. It covers, in order:

1. the open questions, in the user's own words;
2. the approaches, with their trade-offs.

Its design doc is not written, and `writing-plans` is not invoked. Why: the PRD is the design artifact.

Keep its material for §1–§4 of the template.

## 2. Decisions — `grilling`

Invoke the `grilling` skill. The template is the frontier: every empty slot is an open decision.

- Ask the whole frontier in numbered rounds, each with your recommended answer.
- Settle §2, §5–§8 and §10 slot by slot.
- Record every settled decision in §9, with the user's reason.
- Record domain terms in §10.

Never load `grill-with-docs` or `domain-modeling`. Why: both write the glossary and ADRs as the interview goes.

Hold the language to the glossary yourself, read-only:

- **Challenge a conflict.** A word the user uses against its glossary meaning is a question in the next round. So is
  a word from a term's `_Avoid_` list. For example: "The glossary defines *cancellation* as X; you seem to mean Y.
  Which is it?"
- **Sharpen a fuzzy word.** An overloaded word (`account`: the customer or the user?) gets a canonical term proposed,
  with your recommendation.
- **Probe with scenarios.** Settle where one concept ends and the next begins with a concrete edge case, not a
  definition.
- **Propose, never write.** Every new or changed term goes in §10, as a proposed glossary change, for the user to
  make. A feature that contradicts a definition is put to the user, like a contradiction of the product document.

No ADR is written: a decision lives in §9.

Never fill a slot with a guess.

Some decisions change what gets built, and the user cannot answer them. Such a decision stays open:

- mark it blocking in §9;
- do not hand the PRD to design.

Neither phase re-asks what the product document or the other phase settled.

## 3. Write

**First check that the interview left the glossary alone.** In the worktree, this prints nothing:

```bash
git status --porcelain --ignored -- <references.glossary> ':(glob)**/GLOSSARY.md' ':(glob)**/GLOSSARY-MAP.md' ':(glob)**/docs/adr/**'
```

Anything it prints is a skill's write.

1. Undo it: `git restore` a tracked file, delete an untracked one.
2. Tell the user what was written.
3. Move the terms to §10.

Never commit or publish it.

**The folder.** Create `.bir/prd/<NNN>-<slug>/`, and write its `README.md` from `prd-template.md` in this directory.

- `NNN` is the next free three-digit number in `.bir/prd/README.md`. Never reuse one.
- The folder is `NNN-<slug>`.

The folder is the PRD's home:

| Path | Holds |
|---|---|
| `README.md` | the PRD |
| `prototype/` | the HTML the designer builds |
| `images/` | screenshots and diagrams the PRD embeds |
| `plans/` | the plans of the epic's stories |

Add the artifact folders as their content arrives.

**The index row.** Add or update the PRD's row in `.bir/prd/README.md`: number, slug, status, story link, prototype
path.

- Status is `draft` until the owner approves, then `ready`.
- The header's `**Status:**` always carries the same value as the index row's Status. Set both together.
- The `product` agent fills the prototype column after approving the prototype.
- When `.bir/prd/README.md` is not published yet:
  - start it as a copy of `docs/prd/README.md`, when that exists, so the numbers carry on (`records.md`, *Writing* 3);
  - else create it with those columns.

**The header.** Set the header's `UI: yes|no` during the interview. A `yes` makes §6 and §11 required, on top of §2
and §7, the template's designer-critical sections.

**The citation.** Cite the PRD as `PRD-NNN`, never by its path. Why: the id survives a folder rename. `slice` writes
the citation into the epic and stories it files.

**The writing.**

- English; UI copy examples in the profile's `product.ui_language`.
- One screen per row; one line per fact.
- Aim for 1,000–1,500 words. If the feature does not fit, it is several PRDs: split.
- Product level only: no requirement IDs, data schema, endpoints, status enums, estimates or test plans. The plan
  owns implementation.
- Name the metrics to instrument. Never invent a target, baseline or figure. The anti-fabrication rules in the
  product document apply.

## 4. Gate

1. Show the path and a five-line summary.
2. List §10's proposed glossary changes, for the owner to make themselves.
3. Ask for approval.

| The owner | Do |
|---|---|
| approves | set the index row's Status and the header's `**Status:**` to `ready`; when the PRD was written for an existing issue, cite `PRD-NNN` in it; then stop: never write the plan, a prototype, or code |
| does not approve | back to §2 |

Publishing is the `product` agent's: it publishes after the prototype.

## Red flags

| Thought | Reality |
|---|---|
| "I'll make reasonable assumptions" | That is a decision the user never made. Ask, or mark it blocking. |
| "A PRD is stronger with FR IDs and a data model" | That is the plan. The PRD states what users get and why. |
| "More detail helps the designer" | The designer needs screens, states, roles and data — not forty requirements. |
| "I'll add a prototype brief at the end too" | §6 is the brief; §11 only adds the module, directory and sample data. |
| "I know the target metric" | Name it; never invent a number. |
| "The product document is stale, I'll fix it" | Put the contradiction to the user. The product document has its own owner. |
| "I'll add the new term to the glossary now" | Propose it in §10. The glossary is the user's; no agent writes it. |
| "`grill-with-docs` asks better questions" | It also writes the glossary and ADRs. Use `grilling` and hold the language yourself. |
| "The prototype belongs in the module tree" | The PRD is the home: the designer builds in its `prototype/`; the implementation ports it to the module. |
