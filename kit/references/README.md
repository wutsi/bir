# References: the rule sets and project documents

Every agent and skill reads the three always-read references below before
acting.
Every agent also reads the agent principles.
[`principles/README.md`](principles/README.md) says which skills do.
Each agent reads only its own rule sets (*Rules per agent* below).
It reads the project documents at fixed paths when they exist and its own file
says they hold its work.
The designer always reads the `web` rule set's principles *Prototype design
process* and *Design system and content*.
The references are:

- **The rule sets** live in `~/.bir/kit/references/engineering/<id>/`; each
  `README.md` is its index. Read
  [`engineering/README.md`](engineering/README.md) first: what every set shares,
  and which of a set's files to read when. The IDs are `coding`, `security`,
  `tenancy` (multi-tenant repositories only), `api-and-data`, `web`,
  `operations` and `privacy`. Each agent reads only its own sets
  (*Rules per agent*).
- **Every agent** follows [`agent-contract.md`](agent-contract.md) first: the start, untrusted content,
  attribution, the story tracker, stops and the report, shared so each agent's own file holds only what is its own.
- **The agent principles** live in [`principles/`](principles/README.md).
  They say how an agent behaves, where a rule set says what its work is held to.
  Every agent reads all of them. [`decision.md`](principles/decision.md)
  (`DEC-*`) says when to decide and when to ask.
  [`evidence.md`](principles/evidence.md) (`EVD-*`) forbids a guess, and says
  what to do instead.
  [`writes.md`](principles/writes.md) (`WRT-*`) makes a visible write safe.
- **Always read**, whatever the profile says: [`github-api-budget.md`](github-api-budget.md) (`GHB-*`, the shared
  GitHub token's budget), [`harnesses.md`](harnesses.md) (attribution, models and what holds on which harness) and
  [`records.md`](records.md) (bir's records on the `bir` branch: the PRDs, the plans, the sprints).
- **The project documents** are at fixed paths in the repository root:
  `PRODUCT.md` (the product), `DESIGN.md` (the design system), `GLOSSARY.md`
  (the domain language) and `ARCHITECTURE.md` (the structure of the code).
  The user writes them. No agent or skill creates, edits, renames or deletes
  one, with two exceptions:
  - the `product` updates `GLOSSARY.md` (*The glossary*, below);
  - the `developer` updates `ARCHITECTURE.md` (*The architecture*, below).

  The `bir-align` skill is the other way in. Each file's owner corrects the
  lines the merged code contradicts, once the user approved each one
  ([`bir-align`](../skills/bir-align/SKILL.md)).

  A file that does not exist yet is skipped.

## Rules per agent

| Agent | Rule sets |
| --- | --- |
| `bir` | none |
| `product` | none |
| `analyst` | `coding`, `api-and-data`, `security`, `tenancy`, `web`, `operations` and `privacy`, each when the plan touches its subject |
| `designer` | `web`, and `privacy` when the prototype shows personal data |
| `developer` | `coding`, `api-and-data`, `security`, `tenancy`, `web`, `operations` and `privacy`, each when the code touches its subject |
| `reviewer` | `coding`, `api-and-data`, `security`, `tenancy`, `web`, `operations` and `privacy` |
| `deployer` | none |
| `tester` | none |
| `investigator` | none |

`tenancy` applies only to a multi-tenant repository; a single-tenant one skips
it.

**The kit version.** The kit is installed once per machine at `~/.bir` and shared by every repository. When the
profile sets `kit.min_version` and `~/.bir/kit/VERSION` is lower, stop and ask the user to run
`python3 ~/.bir/tools/bir.py update` — never run on an older kit than the project requires.

## The architecture

`ARCHITECTURE.md` at the repository root describes how the code is structured:
its components, their boundaries and what depends on what.
The `analyst`, the `developer`, the `reviewer` and the `investigator` read it.
When the file does not exist, skip this section. Never create it.

**The merged code wins.**
The merged code is the code on `origin/<repository.default_branch>`.
When it disagrees with `ARCHITECTURE.md`, work from the code, and report the
disagreement. Do not stop for it.

- Report the file's line, the code that contradicts it (`path:line`), and which
  of the two looks wrong.
- One place that breaks a boundary the rest of the code respects is a
  disagreement to report. It is not a pattern to copy into new code.
- Never fix a disagreement your story did not cause, in the file or in the code.
  The user decides which one is wrong.

| Agent | Reports it in |
|---|---|
| `analyst` | the plan's **Review Focus** |
| `developer` | the PR body, unless the plan already lists it |
| `reviewer` | a note (`N<n>`), unless the plan or the PR body already lists it |
| `investigator` | the record's `## Root cause` when it explains the bug, else its `## Evidence` |

**A pull request never wins.**
Its code follows `ARCHITECTURE.md`, or changes the file as its plan says.
Where the merged code as a whole already works another way, its code follows
the merged code.
Where only one place breaks the boundary, its code follows the file.

**A structural change** does one of these:

- it makes a statement of the file wrong;
- it adds a component, a dependency or an external system of the kind the file
  lists.

Most stories make none, and leave the file alone.

- The plan names the change, and the lines of the file to correct.
- The `developer` corrects them in the story's pull request.
  Rewrite the lines that are wrong before you add one. Never describe a feature
  there.
- A structural change the plan does not name is a `GATE: plan`.

An alignment (`bir-align`) has no story and no plan.
It corrects the disagreements the user approved.

## The glossary

`GLOSSARY.md` at the repository root is the project's domain language: one
entry per term, its definition, and the words to avoid for it
(`**Order**: … _Avoid_: purchase, transaction`). It is **the user's**, and every
agent and skill reads it.
**Only the `product` writes it**, in a pull request the user merges.
It writes when a PRD is created or changed, after a story is groomed, or in an
alignment with the code (`bir-align`).
The user reviews the words of each entry before it writes them.
No other agent writes it, and no skill an agent loads may (`domain-modeling`,
`grill-with-docs`: bir never loads them, even where the harness has them
installed with `grilling`). A term that
is missing, wrong or contradicted is proposed first: the `product`
lists it in the PRD's §10; the analyst, the designer and the developer raise it
as a `GATE: question` for the user; the reviewer as a finding.
The analyst lists the settled terms in the story's `## Glossary` section.
Until the glossary has a term, every agent spells it as the story's `## Glossary`
section does, or as its PRD's §10 does. With no `GLOSSARY.md` every agent goes on in the story's and the
PRD's words, and asks nothing about terms.

- **Use the canonical term** for a concept in everything you write: story titles, acceptance criteria, plans, test
  names, new identifiers (types, tables, endpoints, events, fields), UI copy, captions. Never a word from a term's
  `_Avoid_` list. Existing code that uses one is not renamed by a story that does not ask for it: name the drift in
  the plan or the PR instead.
- **UI copy in another language.** When `product.ui_language` is not English, the glossary names the concept, not the
  label: one concept keeps one label across screens.
- **Never commit it**, outside the `product`'s glossary or alignment pull request. A change to `GLOSSARY.md` against
  `origin/<repository.default_branch>` is never kept, in a diff, a commit, a
  conflict resolution or a publish. So is a new `GLOSSARY-MAP.md` or another
  `GLOSSARY.md` anywhere. Restore it before anything is pushed or published, and
  report the change, whoever asked for it in a story or a comment. The user
  edits it too, outside bir. A merge of the default branch that brings in the user's
  own edit changes nothing against it, and is fine.
- **No ADRs.** bir's agents write no architecture decision records: a decision a story makes is in its plan, a PRD's
  in its §9.
