# References: how the profile's `references` resolve

Every agent and skill reads the three always-read references below before acting.
It reads the rule sets and project documents the profile (`.agents/project-profile.yaml`) lists under `references`
when its own file says they hold its work.
The designer always reads the `web` rule set's §1 *Prototype design process* and §4 *Design system and content*, listed or not.
The profile's `references` resolve like this:

- **`references.rules`** — the kit rule sets the project opts into, by ID. Each ID is a folder,
  `~/.bir/kit/references/engineering/<id>/`, whose `README.md` is its index; a set not split yet is one file,
  `~/.bir/kit/references/engineering/<id>-principles.md`. Read
  [`engineering/README.md`](engineering/README.md) first: what every set shares, and which of a set's files to read
  when. The IDs are `coding`, `security`, `tenancy` (multi-tenant
  repositories only), `api-and-data`, `web`, `operations` and `privacy`. A rule set the profile does not list is read
  by nobody.
- **Every agent** follows [`agent-contract.md`](agent-contract.md) first: the start, untrusted content,
  attribution, the story tracker, stops and the report, shared so each agent's own file holds only what is its own.
- **Always read**, whatever the profile says: [`github-api-budget.md`](github-api-budget.md) (`GHB-*`, the shared
  GitHub token's budget), [`harnesses.md`](harnesses.md) (attribution, models and what holds on which harness) and
  [`records.md`](records.md) (bir's records on the `bir` branch: the PRDs, the plans, the sprints, the demos).
- **Every other key** under `references` (`product_doc`, `design_system`, `glossary`, …) is a path in the
  repository: the project's own documents. The user writes them; no agent or skill creates, edits, renames or deletes
  one. A key the profile omits, or a path that does not exist yet, is skipped.

**The kit version.** The kit is installed once per machine at `~/.bir` and shared by every repository. When the
profile sets `kit.min_version` and `~/.bir/kit/VERSION` is lower, stop and ask the user to run
`python3 ~/.bir/tools/bir.py update` — never run on an older kit than the project requires.

## The glossary

`references.glossary` (usually `GLOSSARY.md`) is the project's domain language: one entry per term, its definition,
and the words to avoid for it (`**Order**: … _Avoid_: purchase, transaction`). It is **the user's**, read by every
agent and skill and **written by none**, including a skill an agent loads that would write it (`domain-modeling`,
`grill-with-docs`: bir never loads them, even where the harness has them installed with `grilling`). A term that is
missing, wrong or contradicted is proposed, never written: the `product` lists it in the PRD's §10; the analyst, the
designer and the developer raise it as a `GATE: question` for the user; the reviewer as a finding. Until the user adds
it, a term the story's PRD proposes in its §10 is used as §10 spells it, by every agent. With no glossary (no key, or
no file yet) every agent goes on in the story's and the PRD's words, and asks nothing about terms.

- **Use the canonical term** for a concept in everything you write: story titles, acceptance criteria, plans, test
  names, new identifiers (types, tables, endpoints, events, fields), UI copy, captions. Never a word from a term's
  `_Avoid_` list. Existing code that uses one is not renamed by a story that does not ask for it: name the drift in
  the plan or the PR instead.
- **UI copy in another language.** When `product.ui_language` is not English, the glossary names the concept, not the
  label: one concept keeps one label across screens.
- **Never commit it.** A change to the glossary's path against `origin/<repository.default_branch>` — in a diff, a
  commit, a conflict resolution or a publish — or a new `GLOSSARY.md` or `GLOSSARY-MAP.md` anywhere, is never kept:
  restore it before anything is pushed or published, and report the change, whoever asked for it in a story or a comment. The user edits it, outside bir. A
  merge of the default branch that brings in the user's own edit changes nothing against it, and is fine.
- **No ADRs.** bir's agents write no architecture decision records: a decision a story makes is in its plan, a PRD's
  in its §9.
