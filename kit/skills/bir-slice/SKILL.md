---
name: bir-slice
description: Use when the user says `bir-slice <PRD-NNN>`, or a PRD must become board work — the user asks to break a PRD into stories (`prd-to-story`, the old name), file an epic with its sub-issues, or slice a feature vertically for the tracker. Not for grooming, planning or implementing the stories it files.
---

# Slice

Step 2 of the workflow: `bir-prd` → **`bir-slice`** → `bir-groom` → `bir-ship`.

One PRD becomes one epic and its sub-issues.

- Each sub-issue is a vertical slice.
- All are filed in `tracker.statuses.backlog`.

You file.
You never groom, plan or implement.
Enriching a story is the `analyst`'s job at grooming: the acceptance criteria,
the `UI:` flag, the blockers, the plan.

You dispatch no agent.

**Who runs it.** The session where the user types it, or the `product` agent the
`bir` agent dispatches.
The `product` cannot ask the user: its questions and its approval are gates, as
its own file says.

## Inputs

**The rules.**
Read the repository's agent instructions (`AGENTS.md`) and the project profile.
Their rules win.
The profile supplies every board value.
Read the agent principles too (`~/.bir/kit/references/principles/README.md`).
Your mode is Ask.

**The PRD.**
The argument is `PRD-NNN` or a path.
Resolve it as `~/.bir/kit/references/records.md` says:

- the folder `.bir/prd/<NNN>-<slug>/` on the `bir` branch;
- or a PRD written before the move, under `docs/prd/` on the default branch.

If the PRD is missing or ambiguous, ask.
Read the PRD on its branch (`git show origin/bir:<path>`), never from a local
copy.

**What to read.**

- the PRD's `README.md`, in full;
- the PRD index;
- the glossary (`GLOSSARY.md`, when the file exists);
- `PRODUCT.md` and `DESIGN.md`, when a slice touches a screen.

Do not re-ask what these files answer.
The user owns the glossary.
Read it, and never write it (`~/.bir/kit/references/README.md`, *The glossary*).

**What already cites it.**

1. The issues:
   `gh api -X GET search/issues -f q='repo:<owner>/<repo> is:issue "PRD-NNN" in:body'`.
2. The plans, after `git fetch origin bir`:
   `git grep -l "PRD-NNN" origin/bir -- ':(glob).bir/stories/*/plan.md' .bir/plans .bir/prd/<NNN>-<slug>/plans`.
   The last two folders hold the older plans.
3. The same on the retired design branch, when the repository still has one, for
   the plans groomed before.
4. Then the plans and open stories on the same domain, by the PRD's feature word
   and glossary terms.

When a story or a plan contradicts the PRD, stop and ask the user before you
file anything.
Never follow it, and never fork it.

**Preconditions.** Stop, and say which one fails:

- the profile's `platform` is `github`;
- the PRD folder is committed on the `bir` branch
  (`git cat-file -e origin/bir:.bir/prd/<NNN>-<slug>/README.md`), or, written
  before the move, committed on the default branch;
- the PRD has its index row, and the row's Status reads `ready`;
- §9 has no blocking open question.

Why the commit matters: a story that cites an unpublished PRD sends the analyst
to a file nobody can read.

For a PRD that reads `draft`, suggest finishing it with `bir-prd <feature>`.
Why: the owner has not approved what its stories would build.
Its header's `**Status:**` carries the same value.

## Worktree

Work in a temporary worktree cut from GitHub's default branch, like the
`product` agent.
Why: the primary checkout keeps its branch and its uncommitted changes, even
when it is behind.

- Run every command inside it.
- Remove it and its branch after the publish in *File*.
- Its `.bir/` starts empty. *File* fetches the two records it changes.

```bash
git fetch origin
git worktree add .worktrees/prd-<NNN>-stories -b stories/<NNN> origin/<repository.default_branch>
```

**An existing worktree.**
Reuse it only when `git -C <worktree> status --porcelain` prints nothing.

- When the default branch moved, bring it forward with
  `git -C <worktree> merge --ff-only origin/<repository.default_branch>`.
- If the worktree is dirty, or the fast-forward is refused, stop and report.
- If the worktree does not remove cleanly, stop. Never use `--force`.

## 1. Cut the slices

**Seeds are the PRD §6 flows.**
A flow already ends in something a persona does or sees, so it is vertical.
Fold supporting work (a migration, a contract, a job) into the first slice that
makes it visible.

**One exception:** a migration that several slices need before any of them can
show anything is the first slice.
It is schema/domain only.

Every other slice carries:

- its own schema/domain change;
- its backend/API;
- the UI (or delivery) that shows it;
- its verification.

A slice that ships only one of those is horizontal. Fold it into another slice.

**Check the slices against the other PRD sections:**

| Section | Role |
|---|---|
| §5's numbered capabilities | the completeness list: every one is delivered, and each slice that completes it or a part of it cites it |
| §6's screens and states | the surface each slice must reach |
| §2's "must be able to" | the outcome test: name the persona, and what they can now do |
| §3's non-goals and anti-goals | bind every slice |
| §5's *Out of scope* | appears in none |
| §7's roles and tenancy | constrain each slice; they are constraints, not story content |

A capability whose surface genuinely spans two slices is cited by each slice
that completes a part.
The epic names the split.

**Size: one slice = one `writing-plans` session.**
Split when the slice needs any of these:

- more than one capability a persona can name in a sentence;
- a set of screens;
- a request paragraph that needs a third "and".

The number of modules is a hint, not a rule.

- A component of `kind: library` in the profile does not make a slice too big.
- One persona outcome that spans four apps is still one slice.
- A slice that would need two plans is two slices, with no exception.

**Fold a serial follow-up.**
If a slice only continues the flow of the slice it waits for, make one slice.
Do this when the two fit one plan.
Why: a serial edge leaves a lane waiting for work one plan can hold.

**Vertical test:** at the end of the slice, a persona from §2 can see or do
something they could not before.
The product is coherent without the next slice.

- Reject "the server side of X", "the screen for X" and "support for Y". Fold
  them into another slice.
- A slice with no screen is allowed when the outcome is not a screen (an
  e-mailed document, a PDF, a public page). The outcome is still the persona's.
- A slice may reach its persona only through another slice's outcome, such as
  the public page after an acceptance.
  It is vertical when it carries the read or the delivery that feeds its own
  surface.
- The migration slice of *One exception* is exempt from this test.

**Order:** only a dependency on merged work orders the slices.
A slice comes after another when its work needs the other's merged work.
Why: the later slice cannot build or verify without the earlier one.

A slice that only changes the same flow as another does not wait for it.
At grooming, the analyst links a hard overlap between their plans
(`~/.bir/kit/skills/bir-groom/SKILL.md`, *5. Close the loop*).

Nothing else orders them.

**Before writing, prove:**

- every §5 capability is delivered, and cited by each slice that completes it or
  a part of it;
- every §6 screen is in at least one slice;
- the dependency graph is acyclic;
- no slice fails the size or vertical test, the migration slice's exemption
  aside;
- nothing out of scope appears.

## 2. Write

**Epic title:** `<feature>: <what the customer gets>`.
It names the domain, not a module.

**Words.**
Use the glossary's canonical terms in titles and bodies.
Never use a word from a term's `_Avoid_` list.

When the PRD's §10 proposes a term the glossary still lacks, spell it as §10
does.
In the approval in *Gate*, name the term as not yet in the glossary.

**Epic body.**
Link the PRD and its prototype at the top, with absolute URLs.
Why: an issue body renders outside the repo tree.

Build both URLs from `gh repo view --json nameWithOwner,defaultBranchRef` and
the resolved paths:

```markdown
**PRD:** [PRD-NNN — <name>](https://github.com/<owner>/<repo>/blob/bir/.bir/prd/<NNN>-<slug>/README.md)
**Prototype:** [.bir/prd/<NNN>-<slug>/prototype/](https://github.com/<owner>/<repo>/tree/bir/.bir/prd/<NNN>-<slug>/prototype)   ← only for a `UI: yes` PRD

## Problem

<the gap, from §1, in the PRD's terms>

## Decision

<one paragraph: the shape chosen and why; the §9 decisions it settles>

## Stories

- [ ] #<n> **<title>**      <!-- filled once the issues exist -->

## Order

<#a> → <#b>; <#c> and <#d> after <#a>

## Out of scope

<§5 Out of scope, and anything this split deferred>
```

**Story title:** `<scope>: <capability>`.

- The scope is the profile's `components[].title_prefix` for the components the
  slice touches, joined with `tracker.story_title.separator`.
- **Derive the prefix after** you settle the slice, from its `Components:` line.
  Never start a slice from a prefix.
- The capability never names a layer.
- A user-facing slice whose only prefix is `server` is a fragment. Fold it into
  another slice.

**Story body:**

```markdown
## Original request

<one paragraph: who, what they can now do, end to end, in product words — no implementation>

## Slice

- **Covers:** PRD-NNN §n, §n
- **Not in this slice:** <capabilities this slice leaves out, by name>
- **Depends on:** <the slices it waits for, by name, or none>
- **Components:** <components[].name, …>
- **Order:** n of N

Part of #<epic>
```

**Never in a story body:**

- acceptance criteria, or Given/When/Then;
- a data model, endpoints, file paths or status enums;
- estimates;
- a test plan;
- the `UI:` flag;
- a question to the user.

The analyst writes those at grooming.
Why: a body that already has them is groomed twice, by two authors.

**No forward issue numbers.**
Name a sibling by its capability ("the buyer's signature"), never by number.
The epic's checklist carries the numbers.

Write in English. Write the UI copy examples in `product.ui_language`.

## 3. Gate

1. Show the epic title, and one table: *Story | Modules | Ends when | Depends
   on*.
2. Show how many issues will be created.
3. Say that the PRD index and §11 will be updated and published.
4. Name how many slices can start at once: those with no slice to wait for.
   Compare that count with the profile's `sprint.lanes`.
   When the count is 1 and the profile has more lanes, say the sprint will use
   one lane.
5. Ask for approval. The `product` ends with `GATE: approval`.

Create nothing before the approval. When the split changes, update the table.

## 4. File

Read the board once, through the shared snapshot (GHB-1), and the repository
over REST.
Never carry an id from an earlier run or a document:

```bash
bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project>   # writes the cache, prints its path
bash ~/.bir/kit/scripts/gh-board.sh ids                          # project id, Status field id, option ids
gh repo view --json nameWithOwner,defaultBranchRef            # for the PRD links
```

1. **The epic.** Create it with
   `gh issue create --title … --body-file … --label <tracker.issue_labels.epic>`.
   Add it to the board (`gh-board.sh add <epic>`), and set Status to
   `tracker.statuses.backlog` (`gh-board.sh set-status`).
2. **The slices.** Create them in dependency order.
   - Create each with `gh issue create --parent <epic>`, and `--blocked-by` its
     existing blockers.
   - Label each `<tracker.issue_labels.story>`.
   - Add each to the board (`gh-board.sh add`), in Backlog.
3. **The epic body.** Edit it once, with the numbers.
4. **The records.**
   1. If the PRD is still under `docs/prd/`, move it first, as `records.md`
      says.
   2. Fetch the index into the worktree:
      `python3 ~/.bir/kit/scripts/record.py fetch --root <worktree> --path .bir/prd/README.md --repo <owner>/<repo>`.
      Fetch `.bir/prd/<NNN>-<slug>/README.md` the same way.
   3. Update the index's *Story* column, and the PRD's §11 *Story* line, with
      the epic.
   4. Publish those two files alone, in one call. After a move, add the moved
      PRD's `prototype/` and `images/` (`--path` each, when it has them):
      `record.py publish --root <worktree> --path .bir/prd/README.md --path .bir/prd/<NNN>-<slug>/README.md --repo <owner>/<repo> --message "docs(prd): PRD-NNN epic #<epic>" --trailer <trailers>`.
   5. Use the attribution trailers of `~/.bir/kit/references/harnesses.md`. They
      name the session's agent (never the skill's name), harness and model.
   6. If `record.py` refuses the publish, stop.
   7. Remove the worktree and its branch afterwards, as *Worktree* says.
5. **Verify** over REST (GHB-2):
   - `gh api repos/<owner>/<repo>/issues/<epic>/sub_issues --jq 'length'` counts
     the slices;
   - `gh api repos/<owner>/<repo>/issues/<slice>/dependencies/blocked_by --jq '[.[].number]'`
     matches the plan;
   - every item reads Backlog in a refreshed snapshot
     (`bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project> --refresh`).
6. **Report** the table with the numbers, then the next command:

   ```text
   Next: bir-groom <story-id>   (one story at a time, in the table's order)
   ```

## Re-run

**The epic** is the open issue with no parent whose body starts with a
`**PRD:**` line citing `PRD-NNN`.

- A story cites the PRD in its `**Covers:**` line.
- A QA bug has a parent.
- The labels may be the same.

**A slice** is matched by its **Slice** block.

1. Update the title, the brief and the blockers that changed.
2. Create the slices that are missing.
3. Report.

Never close, delete or renumber an issue.
When a filed slice is no longer in the split, report it to the user, who
decides.

## Stop and ask

- the argument resolves to no PRD, or several;
- the PRD is not published, or §9 has a blocking open question;
- a §5 capability has no slice, a §6 screen has no slice, or the graph cycles;
- a slice fails the size or vertical test, and cannot be split;
- an existing story or plan contradicts the PRD;
- the board, the project or a status option cannot be resolved;
- the user has not approved the table.

## Red flags

| Thought | Reality |
|---|---|
| "The stories must be ready for the developer" | The analyst makes a story ready, at grooming. You file a brief. |
| "Acceptance criteria keep the split honest" | The §5 completeness list does. Two authors of the criteria write two stories. |
| "The PDF is server-only, so it is its own story" | No screen is fine; no persona outcome is not. |
| "The prefix is `server`, so this is a server story" | Derive the prefix from the slice's modules. Shape the slice by its persona outcome. |
| "I'll number the siblings now" | Forward numbers make you rewrite every body. Name the capabilities. |
| "These board ids worked last run" | Ids change. Read them. |
| "The PRD is only local but I'll file anyway" | The story cites a PRD the `bir` branch does not have. Nobody else can open it. |
| "The old plans say otherwise" | Do not follow them. Stop, and ask the user about the contradiction. |
| "One more story won't hurt" | Every slice fits one plan. Keep each slice small. |

## Done when

All of these hold:

- one epic and its slices are filed;
- every §5 capability is covered, and the epic names each split;
- every slice is vertical (the migration slice aside), and sized for one plan;
- each is in Backlog, parented and blocked in order;
- the epic's checklist names them;
- the epic links the PRD and its prototype;
- the PRD index and §11 name the epic;
- the user holds the table.
