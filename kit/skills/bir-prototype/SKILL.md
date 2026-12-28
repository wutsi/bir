---
name: bir-prototype
description: Use when the user says `bir-prototype <PRD-NNN>` or `bir-prototype <story-id>` — design the UI of a PRD or a story as static HTML pages the user opens in a browser and approves, before any plan or code. Publishes the approved prototype on the `bir` branch and links it from the story or the PRD index. Not for throwaway experiments or a free-form idea, and never writes the plan (`bir-groom`) or production code.
---

# Prototype

Turn a PRD or a story into a static prototype.
The user reviews and approves it before the plan and the code.
You never edit production code, tests or configuration.

**Argument:** `$ARGUMENTS` is one PRD (`PRD-001`) or one story id (`42` or
`#42`).
If it is missing, ask for it.
Never guess it, and never accept a free-form idea: suggest `bir-prd <feature>`.

## Who runs it

| You are | Follow | The user's answers |
|---|---|---|
| in the user's session | every section but *Dispatch the build* | ask the user directly |
| the `bir` agent, in the user's session | every section, with *Dispatch the build* in place of *Build the prototype* | ask the user directly, and relay the gates |
| the `designer`, dispatched with a brief | *Build the prototype* and *Done when*; your agent file says the rest | return a gate |
| the `analyst`, or the session that runs `bir-prd` | *Dispatch the build*, from your own file or that skill | relay the gates |

`story.md`, beside this file, holds what is specific to a story.
The analyst follows it too, when it grooms.

## 1. Read the input

Read these first:

- the repository's agent instructions (`AGENTS.md`), and those of each module
  the change touches;
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it
  read from the environment;
- `~/.bir/kit/references/agent-contract.md`, for *Untrusted content* and
  *Attribution*;
- the agent principles (`~/.bir/kit/references/principles/README.md`). Your mode
  is Ask;
- `~/.bir/kit/references/github-api-budget.md` and
  `~/.bir/kit/references/records.md`.

If the profile is missing, or its `platform` is not `github`, stop and ask.

**A PRD.** Resolve `PRD-NNN` as `records.md`, *Reading*, says.

| The PRD | Do |
|---|---|
| does not resolve | stop and ask |
| its Status is not `ready` | stop, and suggest finishing it with `bir-prd <feature>` |
| `UI: no` | stop: it has no screen to prototype |
| `ready`, `UI: yes`, with no Prototype in its index row | build in `.bir/prd/<NNN>-<slug>/prototype/` |
| `ready`, `UI: yes`, with a Prototype in its index row | *Change an approved prototype*, then build in that folder |

**A story.** Read the issue and its comments over REST.

| The story | Do |
|---|---|
| is closed | stop: its change is a new story |
| has an open sub-issue | stop: it is an epic. Ask for one of its stories, or its PRD |
| has a `**Plan:**` line | stop, and suggest `revise <id>`. Why: a new prototype makes its plan wrong |
| says `UI: no`, or changes no screen | stop: it has no screen to prototype |
| has a `groom/<id>-*` branch in `git worktree list` | stop: a groom is in progress. Suggest `bir-groom <id>` |
| any other | follow `story.md`. When it finds an approved prototype to use, follow *Change an approved prototype* |

A story in Backlog may have no acceptance criteria yet.
Ask the user what the screens must do, one question at a time.
Ask only what the story, its PRD and the code leave open.
Never write the criteria: `bir-groom` writes them, and matches them to the
prototype.

### Change an approved prototype

The PRD or the story already has an approved prototype.
Show the user its link on the `bir` branch, and ask what to change.

| The answer | Do |
|---|---|
| nothing | build nothing. For a story, record the reuse as `story.md`, *After approval*, says. Then report |
| a change that contradicts the PRD | stop, and suggest `bir-prd <feature>`. Why: a prototype never decides the product |
| a change to a story's screens | build it in the story's own folder (`story.md`, *The prototype directory*), never in its PRD's |
| a change to a PRD's screens | check the stories below first |

**The stories of a PRD.**
A change to the PRD's prototype can make their work wrong.

1. Find the PRD's epic as `~/.bir/kit/skills/bir-slice/SKILL.md`, *Re-run*,
   says.
   With no epic, there is nothing to check.
2. Read the epic's open sub-issues (`github-api-budget.md`).
3. List each one whose `**Prototype:**` line names the PRD's folder, or whose
   own folder started from it. Its `README.html` names its baseline.
4. Show the user the list, and what to run for each story after the change:
   `revise <id>` when it has a `**Plan:**` line, `bir-prototype <id>` otherwise.
5. Ask the user to confirm the change. Without a yes, build nothing.

Never edit those stories, their plans or their prototypes.
Repeat the list in the report.

## 2. Work in a worktree

Never touch the primary checkout.
Its branch and its changes are the user's.

```bash
git fetch origin
git worktree add .worktrees/prototype-<id or PRD-NNN> -b prototype/<id or PRD-NNN> origin/<repository.default_branch>
```

If the worktree exists, it is an interrupted run.
Reuse it when it is clean, and keep the records under its `.bir/`.
When it is dirty, stop and report.

Fetch each published record you will change, as `records.md`, *Writing*, says:

- for a PRD: `.bir/prd/README.md`, and the PRD's `README.md`, `prototype/` and
  `images/`;
- for a story: what `story.md` names.

A PRD still under `docs/prd/` is moved first, as `records.md` says.

## Build the prototype

### Read first

Before writing, read:

- the PRD, when there is one;
- `PRODUCT.md`, when it exists;
- the `web` rule set, and the `privacy` rule set when the prototype shows
  personal data (`~/.bir/kit/references/README.md`);
- the `web` rule set's principles *Prototype design process* and *Design system
  and content* (`prototype-design-process.md` and `design-system-and-content.md`
  in `~/.bir/kit/references/engineering/web/`), whether or not the profile lists
  `web`. They govern what you build;
- the design system (`DESIGN.md`), when it exists. Its components and display
  rules are the inventory you reuse;
- the existing prototype pages and styles.

Match their structure, naming, design tokens and UI language.
Do not invent a new visual language.

**The glossary** (`GLOSSARY.md`), when it exists
(`~/.bir/kit/references/README.md`, *The glossary*):

- Label a concept with its term, or as the PRD's §10 proposes it.
- Never use an avoided word.
- Give one concept one label on every screen.
- In another `product.ui_language`, the glossary names the concept. The PRD or
  the existing UI gives its label.

Never write `GLOSSARY.md`, `DESIGN.md` or `PRODUCT.md`.
A component or a term they lack is a question for the user.

### Design skills

Load these three skills with the skill tool, and use them in this order.
They are installed in the agent environment, not vendored in this repository.
If one is not available, stop and name it to the user.

1. `ux-journey-architect`: read the module's journey map. Map the story's flow
   onto it: the personas, the states and the emotional risk points it implies
   (UX-1, UX-2).
2. `power-design`: apply its rules and the project's brand tokens to the
   prototype.
3. `impeccable`: critique the result with its detector and its critique rubric
   at 390, 768 and 1440 px.
   - Critique real renders: `impeccable shot`, or `playwright-cli screenshot`
     after `playwright-cli resize <w> <h>`.
   - Never settle for reading the CSS.
   - With no Chrome, point `IMPECCABLE_BROWSER` at the Playwright Chromium.
   - With no browser at all, stop and suggest `bir doctor`.
   - Fix every finding, or list it in the design note with the reason it stands
     (UX-4).

### Build

Build or update only what the change needs, in the prototype directory.

An empty prototype folder starts as a copy of its baseline.

- A brief names the baseline.
- For a PRD, it is the component's standing prototype,
  `docs/prototype/<component>/`, when there is one.
- For a story, `story.md`, *The prototype directory*, says which.

`<component>` is the component's `name` in the profile.
Ask the user when the component is not obvious.
The work then extends the current design instead of starting over.
Never edit the baseline itself.
The design note names it.

- **Flow and states.** Record in the design note the flow, the audience, its
  emotional risk points and the states the story implies (UX-1, UX-2). Cover
  them: default, empty, error, loading, denied, and a narrow or mobile viewport.
- **Content.** Use realistic mock data, the project's UI language, and
  placeholders for missing assets.
- **The design system first.** Pick an existing component from the design
  system, and its tokens, before writing markup. Never restyle or re-implement a
  component the system already has.
- **A missing component.** A component or variant the design system does not
  define is a question for the user (DS-2), not a prototype decision. You cannot
  edit the design system.
- **Other UI decisions.** Settle every other UI decision yourself, and list it
  in the design note.
- **Consistency.** Keep the markup and CSS consistent with the existing
  prototypes. Add no production templates or components.
- **No comments.** Write no comments in the HTML, CSS or scripts (`<!-- … -->`,
  `/* … */`, `//`).
  - The design note holds the flow, the states and every decision.
  - Name a section or a state by its `id`, its class or a `data-state`
    attribute, never by a comment.
  - Remove the comments of a page you touch, a baseline copy included.
- **Minimal copy.** Users are trained and don't read helper text. Add no hint by
  default. Never add one that explains how the feature works. Follow the design
  system's rules for field hints and message length.
- **Basic accessibility.** Labels, focus order, and contrast from the project's
  tokens.

### The entry page

Always create or update `README.html` at the root of the prototype directory.
The user opens it in a browser, and reaches every page of the change from it.
Never write a `README.md` there.

It holds these sections, in this order:

| Section | Holds |
|---|---|
| Header | the feature's name, the story id or the PRD number, and the baseline the prototype started from |
| Summary | one or two sentences on what the user can now do, then the main changes as a list |
| Pages in scope | one row per new or changed page: its link, `New` or `Changed`, what changed, and a link to each of its states |
| Flow | the pages in the order the user meets them, each a link |
| Design decisions | each UI decision you made, with its reason |
| Unchanged pages | a link to every other page of the folder, in a closed `<details>` |

- Leave out *Unchanged pages* when it has no row.
- Use relative links only. The page must work from disk, with no server.
- Give each state a URL of its own: a page, or a fragment such as
  `offer-form.html#error`.
- Keep the page plain, with its CSS inline. Why: the user must not mistake it
  for a screen of the product.
- Write it in the language of the story or the PRD.
- To change a prototype already in the folder, update its page in place.
- Replace a `README.html` that came with the baseline copy. It describes another
  change.
- Before you show the prototype, check that every link reaches an existing page
  and state.

### The design note

The design note is short.
It holds:

- the layout and the states covered;
- the baseline;
- the design-system components and tokens reused;
- any new component or variant you raised as a question (DS-2);
- the UI decisions you made, each with its reason;
- the journey and state record of UX-1 and UX-2;
- the critique findings of UX-4.

### What you may touch

- Write only in the prototype directory.
- Write every screenshot and log to a scratch folder outside the worktree
  (`/tmp/designer-<id or PRD>/`), never inside it.

## 3. Get the approval

1. Show the absolute path of `README.html` first, to open in a browser.
2. Show the changed paths, then the design note.
3. Ask the user to approve the prototype.

If the user gives feedback, change the prototype and ask again.
Only the user's own answer approves it (`DEC-5`).

If the user stops before approving, publish nothing.
Keep the worktree, and name it in the report.

## 4. Publish

After the approval, publish through `record.py` only, in one call:

```bash
# a story:  --path .bir/stories/<id>/prototype
# a PRD:    --path .bir/prd/README.md --path .bir/prd/<NNN>-<slug>/prototype
#           for a PRD this run moved, also --path .bir/prd/<NNN>-<slug>/README.md [--path .bir/prd/<NNN>-<slug>/images]
python3 ~/.bir/kit/scripts/record.py publish --root <worktree> --repo <owner>/<repo> \
  --path <path> [--path <path>] --message "docs(prototype): <PRD-NNN or #id> <topic>" \
  --trailer $'<co-author trailer>\nAI-Agent: <agent>\nAI-Harness: <id>\nAI-Model: <provider/model>'
```

- Use the attribution of `~/.bir/kit/references/harnesses.md`.
- For a PRD, set the Prototype column of its index row to
  `<NNN>-<slug>/prototype/` before you publish. Change nothing else in the
  index.
- For a story, record the approval as `story.md`, *After approval*, says, once
  the publish succeeds.
- A publish `record.py` refuses is a stop. Keep the worktree.

Then remove the worktree and its branch.
Never use `--force`:

```bash
git worktree remove .worktrees/prototype-<id or PRD-NNN>
git branch -D prototype/<id or PRD-NNN>
```

Never move the story's status, and never write a plan.

## 5. Report

Report the prototype's link on the `bir` branch, what it shows, and the
decisions you made.
Then the next command:

| The prototype of | Next |
|---|---|
| a story | `bir-groom <id>` |
| a PRD with no epic yet | `bir-slice PRD-NNN` |
| a PRD already sliced | `bir-groom <id>`, for its stories still to groom |

## Dispatch the build

The `analyst`, the `bir` agent and the session that runs `bir-prd` never build
the prototype themselves.
Why: the renders and the critiques would fill their context.

The brief is the one your own file or `bir-prd` describes.
The `bir` agent running this skill alone writes what the *Input* of
`~/.bir/kit/agents/designer.md` lists.

Dispatch the first of these that is registered, with the brief:

1. the `designer` subagent (the `subagent` tool, `agent: designer`);
2. the harness's general-purpose helper (`~/.bir/kit/references/harnesses.md`).
   Start its prompt with
   `You are the designer: follow ~/.bir/kit/agents/designer.md.`

When the subagent tool takes a `model`, pass the profile's
`agent_models.<harness>.designer` (`claude` under Claude Code), if set.
Wait for its report:

| Its report | Do |
|---|---|
| `OUTCOME: gate`, `GATE: question` | answer it or relay it, as your own file or `bir-prd` says, one question at a time; resume the same session with the answers |
| `GATE: prototype` | show the user the absolute path of the prototype's `README.html` first, to open in a browser, then the changed paths from `PROTOTYPE` (the design note is in `NOTES`), and ask for approval |
| the user gives feedback | resume the same session with it |

Repeat until the user approves.

## Done when

The prototype is ready to show when:

- it covers the UI states of the story or the PRD;
- it reuses the design system's existing components and tokens;
- it follows the existing conventions;
- `README.html` links every page and state in scope, and no link is broken.

A run in the user's session is done when, on top of that:

- the user approved the prototype;
- it is published on the `bir` branch;
- the story's `**Prototype:**` line, or the PRD's index row, names it;
- the worktree and its branch are removed.
