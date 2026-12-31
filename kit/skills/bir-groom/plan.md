# Analyst: writing the plan

The analyst follows this playbook in *3. Plan* of `SKILL.md`, and in *Revise*
for every step it rewrites.
The plan's `## QA` section follows `qa.md`, beside this file.

## The plan's shape

**The approved prototype is the baseline.**
The plan never designs it again.
For `UI: yes`, its first implementation step does two things in the story's pull
request:

- it ports the approved prototype into the production templates or components;
- it updates the component's standing prototype (`docs/prototype/<component>/`)
  from the story's prototype: its `.bir/stories/<id>/prototype/`, or the PRD's
  `prototype/` it reuses.

Either folder can show screens of the PRD's other stories, merged or not.
So that step names this story's delta: its pages and its states.
It brings only that delta into the standing prototype.
A whole-file copy would ship a sibling's unmerged design with this story.

**Links.**

| A link to | Is |
|---|---|
| a repository file | an absolute `blob/<repository.default_branch>/...` URL |
| a record on the `bir` branch (another plan) | relative |

Never link a repository file relatively: the `bir` branch holds no code.

**Steps.** Each step:

- is small enough for one coding agent;
- names the package or module it touches;
- carries its tests, including each acceptance criterion's `AC<n>` test at its
  level: a unit test, or an integration test through the endpoint for what an
  API answers (`TDD-8`).

**A new code path.**
A step that adds an action, an outcome or a refusal names a test for each one.

- That test fails when its code path is removed. Why: an `AC<n>` test can pass
  while a path behind it has no test.
- For a refusal a user can meet, the step says what the user sees. No refused
  action is silent.

**Global Constraints** cite the rule IDs this change commits to, never the rule
text.
Choose them from the reference rule sets the change touches.
They are the subset a plan can decide: SOC-1, SOC-4, DRY-1, DRY-4, KISS-1,
DEEP-1, DEEP-5, TDD-2, TDD-8, YAGNI-1, DOC-3, BIND-1, TEN-2, API-3, DATA-3,
WEB-1, A11Y-4, OPS-1, PRIV-2 …

**Review Focus** names where a violation would hide in this change.

**An interface.** A step that adds or reshapes a module's interface states:

- what callers must know;
- the kind of each dependency behind it, and how its tests cross the seam
  (`DEEP-5`);
- the design it was weighed against (`DEEP-7`).

A plan that would require breaking a MUST is a plan defect.
Change the plan, never the rule.

**The glossary.**
Name the new types, tables, endpoints, events and fields after the glossary's
terms, and those of the story's `## Glossary` section.
Where the code the plan touches already uses an avoided word, say so in the
**Review Focus**.
Never plan a rename the story does not ask for.

**The architecture**, when `ARCHITECTURE.md` exists
(`~/.bir/kit/references/README.md`, *The architecture*).

- Plan each step within the boundaries it describes.
- Where the merged code disagrees with it, plan on the code, and log it
  (*The contradictions log*, same file).
- For a structural change, name in its step the change and the statement of the
  file it makes wrong. Name both in the **Review Focus** too.

**The project documents.**
No step edits `PRODUCT.md`, `DESIGN.md`, `GLOSSARY.md` or `ARCHITECTURE.md`.
Only an alignment does.

## Check what the plan prescribes before it is Ready

A developer runs the plan's snippets, test names and commands as written.
So check each one before publishing, against the code it lands on:

| A step lands on | Check it against |
|---|---|
| the base | the code in the grooming worktree |
| a `**Builds on:**` blocker's code, which does not exist yet | that blocker's plan |

The checks:

- **A snippet compiles there.** Apply the plan's snippets together in the
  grooming worktree, and run the compile mode for their components.
  Use `verify.compile`, or `~/.bir/kit/scripts/verify.py compile <component>`
  when `verify.tool` is set.
  Then restore every file this changed, and delete every file it created.
  The tree is clean again before *4. Publish*. Read a snippet that lands only on
  a blocker's code against that plan's signatures instead.
- **A test name is valid** in the module's language and test framework. A Kotlin
  backtick name takes no `:`.
- **A test calls a helper** the way the helper's own code allows.
- **A command gives the result the plan expects** (a `grep`, a verify command,
  any other), on the code as the plan leaves it. The plan's own new lines count.
- **A test names its intent and its `AC<n>` label**
  (`AC2 - the callback appends the chosen answer`). Spell an exact test name,
  fixture or literal only where the criterion, the approved copy or a repository
  convention pins it.
- **A mention of another story** (its blocker, an overlap) says what this plan
  needs from it. It then stays true once that story merges.

## What the plan stands on

**`**PRD:** PRD-NNN`** is the header's first line, when the story has a PRD.
Why: `bir-slice` finds a PRD's plans by it.

The lines below are read by the developer, or a sprint, before the story is
implemented.

**`**Base:** <sha>`** is `git rev-parse origin/<repository.default_branch>` in
the grooming worktree: the code the plan was written against.
The reader compares the paths the plan names against the default branch since
that commit (`~/.bir/kit/skills/bir-implement/plan-drift.md`).
It asks for a revision when they moved.

**`**Builds on:** #<blocker> (<its plan, relative link>)`** comes once per open
blocker, or reads `none`.

- Find the blockers before writing the plan, with the two scans of *5. Close the
  loop* (`SKILL.md`): the open prerequisites, and the hard overlaps.
- A blocker with no published plan yet is a `GATE: question`. Recommend grooming
  #<blocker> first.
- Read each blocker's plan before writing yours.
- Plan against the code as that plan leaves it. Its new steps, types, signatures
  and copy are your starting point.
- Plan none of its steps again.
- Where your step depends on a detail of its plan, say so in that step. A
  blocker that merges off its plan then shows up as drift.

**`**Overlaps:** #<story> (<its plan, relative link>; <the shared path and what each plan changes>)`**
names a soft overlap with a groomed story that is not yet merged.
It is not a blocker: the two stories may run at once.
The developer rebases on the other story when it merges first.
Write one line per overlapping story, or omit the line when there is none.

**An ordered identifier** the default branch may take first is never fixed in
the plan: a migration version, a sequence or an enum number.
Name it "the next free one when implemented", with the naming rule it follows.
The developer and the deployer check the ones the profile's `conflicts.ordered`
names.

Stop once the plan is written. Do not offer to execute it.
