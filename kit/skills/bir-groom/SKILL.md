---
name: bir-groom
description: Use when the user says `bir-groom <story-id>` — get a backlog or triaged story ready to build: acceptance criteria, an approved prototype for a UI story, and its plan, ending in Ready.
---

# Groom

A developer builds from the story, its prototype and its plan.

## Entry: `bir-groom <story-id>`

A step of the workflow: `bir-prd` → `bir-slice` → **`bir-groom`** → `bir-ship`.

When you are **not** the `analyst` agent, you are the entry point.
Do not groom the story yourself.

**Argument:** `$ARGUMENTS` is one story id (`42` or `#42`).
If it is missing, ask for it.
Never guess the story.

**A PRD or an epic id** (`PRD-001`, an epic's number) is not groomed in one go
yet.

1. List the epic's stories still in Backlog or Triaged, in the epic's order.
2. Ask the user which one to start with.

Find a PRD's epic as `~/.bir/kit/skills/bir-slice/SKILL.md`, *Re-run*, says.
If you find none, or several, ask the user.

Then follow `~/.bir/kit/agents/bir.md` from its *Groom a story* to its end, as
the `bir` agent would.
It owns the dispatches of the `analyst` and the `designer`, the gates and the
next command.

When you **are** the `analyst`, the rest of this skill is your procedure.
Your agent file says which sections each mode runs, and what you report.

## Start in a fresh grooming worktree

Grooming never touches the repository's primary checkout.
Its branch, its dirtiness and its lag are the user's: never inspect or correct
them.
Do all the work in a throwaway worktree cut from GitHub's default branch, and
publish from it.
A stale or dirty checkout then cannot contaminate the plan.

```bash
git fetch origin
git worktree add .worktrees/<id>-<topic> -b groom/<id>-<topic> origin/<repository.default_branch>
```

`<topic>` is a short slug of the story title: lowercase, accents removed,
non-alphanumeric runs collapsed to `-`, at most 40 characters.

- Run every command and edit every file inside that worktree.
- The primary checkout only hosts the directory, through `git worktree add` and
  the removal in §4.

The directory or branch may already exist, from an interrupted groom:

| The existing worktree | Do |
|---|---|
| clean (`git -C <worktree> status --porcelain` prints nothing) | reuse it |
| clean, and the default branch moved since | bring it forward: `git -C <worktree> merge --ff-only origin/<repository.default_branch>` (a grooming branch has no commits of its own) |
| dirty, or the fast-forward refuses | stop and report |

Never force, reset or recreate it.

A record already under `.bir/` in a reused worktree is the interrupted run's
work.
Keep it, and skip its fetch (`records.md`, *Writing*).

## Resolve the story and its board

Read the repository, the issue and the board as the contract's *Story tracker*
says.
The statuses you check or set are `tracker.statuses.backlog`,
`tracker.statuses.triaged` and `tracker.statuses.ready`.
A story still missing after a refresh is a stop and ask which project it belongs
to.

A story links a plan through a `**Plan:**` line in its description.
A story groomed before that line existed links it through a `Plan:` comment.

When grooming:

| The story | Do |
|---|---|
| has an open sub-issue: `completed` is below `total` in the issue's `sub_issues_summary` (REST) | `OUTCOME: blocked`: it is an epic, and one of its stories is groomed instead |
| in `tracker.statuses.backlog` or `tracker.statuses.triaged`, with no plan | groom it |
| in another status | stop and report its status |
| in backlog or triaged, linking a plan that is not published where its link points (*Where a plan lives*) | `GATE: question`, recommending: move the story to `tracker.statuses.ready`, then run `revise <id>`; or say what to do with the stale link; never create a second plan |
| in backlog or triaged, its plan published, and its §5 visibly incomplete (no `**Plan:**` line in its body, or only the status move left) | a §5 interrupted: finish every step of *5. Close the loop* still undone, and report |
| in backlog or triaged, its plan published, and its §5 complete | `GATE: question`: the user may have moved it back on purpose; ask whether to move it to `tracker.statuses.ready` |

Ask when the board has no backlog or triaged option.

When revising:

| The story | Do |
|---|---|
| in `tracker.statuses.ready`, `tracker.statuses.in_progress`, `tracker.statuses.review` or `tracker.statuses.in_testing`, linking a plan | revise it |
| in `tracker.statuses.deploying` or `tracker.statuses.done` | `OUTCOME: blocked`: its code is merged, so a change is a new story |
| in any other status | `OUTCOME: blocked` |

## 1. Enrich

**An investigated bug** is an issue labelled `tracker.issue_labels.bug` whose
body has a `## Root cause` section.
Enrich it as `~/.bir/kit/skills/bir-groom/bug.md` says, instead of
brainstorming.
The rest of this section still applies to it.

**In Decide mode**, do not load `superpowers:brainstorming`.
Why: it interviews the user, and the PRD already did.

- Explore the story from its PRD, its prototype, its sibling stories and the
  code.
- Settle each open question, and record it (`DEC-3`).

**In Ask mode**, use `superpowers:brainstorming` to explore the story.

- Ask every question whose answer changes what gets built.
- Ask only what the story, the PRD, the prototype and the code leave open.
- Never invent a product decision.
- Ask them together, as one `GATE: question` (`agent-report.md`).

In both modes, decide minor implementation details yourself, and record them as
assumptions.

The enriched story body is the design artifact.
Write nothing under `docs/superpowers/specs/`, and commit nothing there.
In Ask mode, the story the user confirms satisfies the brainstorming skill's
design-doc gate.

Keep the reporter's original text and the comments. Add:

- **Context:** why, who, which components (the profile's `components[].name`),
  pages and endpoints.
- **Acceptance criteria:** testable, as Given/When/Then, observable behavior, no
  implementation detail. Label each one `AC<n>`, in order (`AC1`, `AC2`, …). The
  plan's QA scripts cite a criterion by that label.
- **Dependencies, risks, assumptions, out of scope.** *Dependencies* names every
  story-level prerequisite: the stories whose merged work the plan builds on. §5
  turns each open prerequisite, and each hard overlap of plans, into a
  `blockedBy` link.
- **`UI: yes|no`:** whether the story changes user-facing UI. When the story has
  a PRD, the PRD decides:

| The story's PRD | `UI:` |
|---|---|
| `UI: no` | `no` |
| `UI: yes`, and the slice reaches a screen of the PRD's §6 | `yes` |
| `UI: yes`, and the slice reaches no §6 screen (a schema-only or e-mail slice) | `no` |

**The glossary.**
These rules apply when `GLOSSARY.md` exists
(`~/.bir/kit/references/README.md`, *The glossary*).

- Write the title, the context and the criteria in its terms.
- Check the criteria and the user-facing copy of the approved prototype against
  the glossary and the PRD's §10.
- Never use a word from a term's `_Avoid_` list.
- A concept the story needs that the glossary does not define is a question for
  the user (`GATE: question`), with the term you recommend.
- A story that uses a term against its definition is a question too
  (`GATE: question`), with the term you recommend.
- Ask every such question at grooming, before the plan and Ready.
- In that question, give the whole entry: the term, its meaning and its words to
  avoid.
- Never invent a term, and never edit the glossary. The user settles the entry;
  an alignment writes it after the merge.
- List each term the user settled in a `## Glossary` section of the story.
- Use a term the story's PRD proposes in its §10 as §10 spells it. Resolve the
  PRD as `~/.bir/kit/skills/bir-prototype/story.md` says.

The `## Glossary` section comes before the `## QA` checklist, and has the
columns of a PRD's §10.
`Change` is `add` or `change`:

```text
## Glossary

| Term | Meaning | Avoid | Change |
|---|---|---|---|
```

- Leave out a term the PRD's §10 already proposes.
- Write no section when there is no term to list.
- Log each term of this story that the glossary lacks or defines otherwise, the
  PRD's §10 terms it uses included
  (`~/.bir/kit/references/README.md`, *The contradictions log*).
  Use `--missing '<term>'` for an `add`, `--line` for a `change`, and
  `--after-merge`. An alignment then writes them, once the code has them.

Update the description with `gh issue edit`.
Read it again just before, and keep what changed since your first read
(`WRT-1`).
Shorten the title too, when a clearer one fits.
Write the body to `/tmp/analyst-<owner>-<repo>-<id>.md` first, and pass it with
`--body-file`.
Never commit the temp file.

## 2. Prototype (when `UI: yes`)

Skip this step for `UI: no`.

Follow `~/.bir/kit/skills/bir-prototype/story.md`.
It says whether an approved prototype already shows the story.

| The story | Do |
|---|---|
| an approved prototype shows every criterion | record the reuse as `story.md`, *After approval*, says, then go on to *3. Plan* |
| needs a new prototype or a delta | prepare the directory and the brief as `story.md` says, then hand off |

**The handoff.** End with the handoff report of your agent file.
Keep the worktree. Publish nothing, and write no plan.
Your dispatcher has the `designer` build the prototype, and gets the user's
approval.
It then resumes you, or dispatches you again with the worktree:

| It says | Do |
|---|---|
| `The prototype is approved: plan.` | `story.md`, *After approval*, then *3. Plan* |
| `The prototype changes the story: <the answer>. Update the story.` | update the story as *1. Enrich* says, and the brief, then hand off again |
| anything else, an `Unattended:` resume included | it approves nothing: hand off again |

- An answer that contradicts the PRD is a question for the user.
- In a reused worktree, a brief with no approval is handed off again. Do not ask
  again what the story already answers.

## 3. Plan

Use `superpowers:writing-plans`.
Pass it the enriched story body, and for `UI: yes` the approved prototype as the
design.
Write the plan as `~/.bir/kit/skills/bir-groom/plan.md` says.
Write its `## QA` section as `~/.bir/kit/skills/bir-groom/qa.md` says.

Write the plan to `.bir/stories/<id>/plan.md`, for every story, with or without
a PRD.
The filename is part of the contract.
If the skill proposes its dated filename, use this name instead.

### Where a plan lives

A plan is a record.
You write it under `.bir/` in your worktree, where it is ignored and never
committed with the code.
You publish it to the same path on the repository's `bir` branch, with
`~/.bir/kit/scripts/record.py` (*4. Publish*).
Its link is
`https://github.com/<owner>/<repo>/blob/bir/.bir/stories/<id>/plan.md`.

An older plan lives where its story's `**Plan:**` line points:

- in `.bir/plans/` or `.bir/prd/<NNN>-<slug>/plans/`, on the `bir` branch;
- on the retired design branch its link names.

Read any plan where its link points (`…/blob/<branch>/<path>`):
`git fetch origin <branch>`, then `git show origin/<branch>:<path>`.
Never write to the retired design branch again.

### The story's PRD

1. Read the story's parent: `gh issue view <id> --json parent`, the one GraphQL
   read left (GHB-2). Without a sub-issue link, use its `Part of #N` line.
2. Read the epic body's `**PRD:**` link.

| The story | Its PRD |
|---|---|
| its epic cites one PRD | that PRD |
| no epic, or its epic cites none | none |
| a QA bug (labelled `tracker.issue_labels.bug`, default `bug`) whose parent is a story | its own `**PRD:**` line, for its prototype; without one, its prototype comes from the component's standing prototype |
| its epic cites several PRDs | stop and ask |
| its PRD does not resolve (`records.md`) | stop and ask |

Never guess the PRD.

Stop once the plan is written. Do not offer to execute it.

## 4. Publish

Work in the grooming worktree from *Start in a fresh grooming worktree*, with a
clean tree.
The plan and the prototype are under the ignored `.bir/`, so they never show in
it.
Grooming commits nothing to the default branch.

Publish the records to the `bir` branch through `record.py` only, in one call:

- the plan;
- the story's prototype, `.bir/stories/<id>/prototype/`, when this run built or
  changed it.

Never publish the designer's brief, a PRD's `prototype/`, its `README.md` or the
index.
Never publish the whole `.bir/stories/<id>/`. Why: it holds the brief.

```bash
git -C <worktree> status --porcelain

# the records, on the bir branch, at the same paths: the plan, plus
#   --path .bir/stories/<id>/prototype   (when this run built or changed it)
python3 ~/.bir/kit/scripts/record.py publish --root <worktree> --path .bir/stories/<id>/plan.md \
  --repo <owner>/<repo> --message "docs(<scope>): add the <topic> plan" \
  --trailer $'Refs #<id>\n<co-author trailer>\nAI-Agent: analyst\nAI-Harness: <id>\nAI-Model: <provider/model>'
```

- A tree with changes is a stop: report them. Never `git add -A`, never
  `--autostash`.
- `record.py` retries once, on the new tip, a publish that races another.
- A publish it still refuses is a stop: no access, or a `bir` branch bir did not
  write. The story never reaches Ready.
- A revised plan is a new commit on the `bir` branch, at its path.
- The plan and the prototype are never on the story branch or in the PR.

After the publish succeeds, remove the worktree and its branch, and never use
them again:

```bash
git worktree remove .worktrees/<id>-<topic>
git branch -D groom/<id>-<topic>
```

A worktree that will not remove cleanly is a stop and report.
Never use `--force`.

Leave the worktree and its branches in place when the groom ends on a gate, a
handoff or blocked.
Name the worktree in the report, so the resumed session reuses it.

## 5. Close the loop

Before moving the story to Ready, record the story-level blockers found below
as `blockedBy` links.
Both scans run before the plan is written (§3): each link is a
`**Builds on:**` line of the plan (`plan.md`).
This step only adds the links they found.

1. **Prerequisites.** Link every open story whose merged work the plan builds
   on:
   `gh issue edit <id> --add-blocked-by <blocker>`. An open blocker does not
   keep the story out of Ready.
2. **Hard overlaps.** Link, the same way, a groomed story that is not yet
   merged when either holds:
   - its plan adds, changes or removes a type, a signature, an endpoint or a
     file this plan needs;
   - both plans rewrite the same lines, screen or rule.
   A story whose plan only touches a separate part of a shared file does not
   wait: record it as `**Overlaps:**` in the plan (`plan.md`).
   - The candidates are the stories in `tracker.statuses.ready`,
     `tracker.statuses.in_progress` or `tracker.statuses.review` on the board
     snapshot.
   - Read each candidate's plan where its `**Plan:**` line points (*Where a plan
     lives*).
   - Compare the *Change* column of its *File Structure* with yours.
   - Ignore a path under `docs/`, a `README.md` and a prototype file.
   - The story groomed first is the blocker.
   - Never link a story that this story already blocks, directly or
     transitively: that is a cycle.

A blocker found only now, after the publish, is a stop and report.
The plan must be revised against it (`revise <id>`) before the story is Ready.

Never link:

- a parent (`Part of #X`);
- a module prerequisite;
- a closed story;
- a story the plan only mentions ("blocks nothing").

On a revised plan, the plan is authoritative:

- Remove a link it no longer requires (`--remove-blocked-by`).
- Report every link added or removed.
- But never remove a link to an open bug (`tracker.issue_labels.bug`). The user
  added it when a QA check failed, and it holds the story until the fix ships.

Link the plan from the story's description, where every agent after you looks
for it.
Add, or on a revised plan replace, the `## QA` checklist that
`~/.bir/kit/skills/bir-groom/qa.md` describes: one `- [ ] AC<n> — <title>` item
per `## QA` entry, with ` (covered by tests)` or ` (manual)`.
Add one `Decided — …` item per decision after them (`decision.md`, *Recording a
decision*).
Then add the `**Plan:**` and `**QA:**` lines.
For `UI: yes`, keep the `**Prototype:**` line just above them
(`~/.bir/kit/skills/bir-prototype/story.md`, *After approval*):

```text
**Prototype:** <prototype-paths>; delta: <what the delta adds, or none>
**Plan:** https://github.com/<owner>/<repo>/blob/bir/.bir/stories/<id>/plan.md
**QA:** https://github.com/<owner>/<repo>/blob/bir/.bir/stories/<id>/plan.md#qa
```

Then comment the plan's URL on the story, so its history shows when the plan was
published.
For `UI: yes`, add the prototype paths to the comment.
Set the story's Status to the profile's `tracker.statuses.ready`:

```bash
gh api repos/<owner>/<repo>/issues/<id> --jq .body > /tmp/analyst-<owner>-<repo>-<id>.md   # then add or replace the checklist and the link lines
gh issue edit <id> --body-file /tmp/analyst-<owner>-<repo>-<id>.md
gh issue comment <id> --body "Plan: https://github.com/<owner>/<repo>/blob/bir/.bir/stories/<id>/plan.md
Prototype: <prototype-paths>"
bash ~/.bir/kit/scripts/gh-board.sh set-status <id> "<tracker.statuses.ready>"
```

`set-status` exits 4 when the board has no `tracker.statuses.ready` option.
Then ask which status follows the backlog and triaged states.

## Revise

`revise <story-id>` changes the plan of a groomed story where it stands, without
moving the story.
Follow `~/.bir/kit/skills/bir-groom/revise.md`.

## Done when

A groom is done when:

- every open question is answered by the user, or decided and recorded;
- for `UI: yes`, the approved prototype is published on the `bir` branch and
  linked from the story (the story's `.bir/stories/<id>/prototype/`, or the
  PRD's `prototype/` it reuses);
- the plan has a `## QA` section with one entry per `AC<n>` of the story, each
  `manual` or `covered`;
- the plan is on the `bir` branch at `.bir/stories/<id>/plan.md`; verify it
  with
  `git fetch origin bir && git cat-file -e origin/bir:.bir/stories/<id>/plan.md`;
- every open story-level prerequisite and hard overlap the plan names has a
  `blockedBy` link;
- every soft overlap the plan names has an `**Overlaps:**` line;
- no parent or closed story is linked;
- the grooming worktree and its branch `groom/<id>-<topic>` are removed (a gate
  or a handoff keeps them for the resume);
- the story is in `tracker.statuses.ready`;
- its description ends with the `## QA` checklist, one item per entry of the
  plan's `## QA`, then the `**Plan:**` and `**QA:**` lines, after the
  `**Prototype:**` line when `UI: yes`;
- a comment links the plan, and the prototype when `UI: yes`;
- no production code was implemented.

A `revise` is done when the user refused its criteria change
(`NEXT: plan unchanged`), with the worktree removed.
Otherwise it is done when:

- the revised plan is on the `bir` branch at its path (the same
  `git cat-file -e` check);
- the `## QA` checklist matches it;
- the story's status is unchanged;
- a comment links the revised plan;
- the worktree and its branches are removed.
