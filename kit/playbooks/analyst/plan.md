# Analyst: writing the plan

The analyst follows this playbook in *3. Plan* of `analyst.md`, and in *Revise* for every step it rewrites. The plan's
`## QA` section follows `qa.md`, beside this file.

## The plan's shape

The plan treats the approved prototype as the baseline: for `UI: yes`, its first implementation step ports the approved
prototype into the production templates/components and updates the component's standing prototype
(`docs/prototype/<component>/`) from the story's prototype — the PRD's `prototype/`, or the story's
`.bir/stories/<id>/prototype/` — in the story's pull request; it does not design it again. A PRD's `prototype/` is
shared by its stories, and carries the delta of every story groomed from it, merged or not: the step names this
story's delta — its pages, its states, the PRD's §9 delta row — and brings only that into the standing prototype,
never a whole-file copy of the PRD's, which would ship a sibling's unmerged design with this story. Links in the
plan are absolute `blob/<repository.default_branch>/...` URLs for repository files; linked records on the `bir` branch (another
plan) are relative. Never a relative link to a repository file: the `bir` branch holds no code. Every step is
small enough for one coding agent, names the package/module it touches, and carries its tests: each acceptance
criterion's `AC<n>` test, at its level — unit, or integration through the endpoint for what an API answers (`TDD-8`). Its **Global
Constraints** cite the rule IDs this change commits to, chosen from whichever reference rule sets it touches — the
subset a plan can decide (SOC-1, SOC-4, DRY-1, DRY-4, KISS-1, DEEP-1, DEEP-5, TDD-2, TDD-8, YAGNI-1, DOC-3, BIND-1, TEN-2, API-3, DATA-3,
WEB-1, A11Y-4, OPS-1, PRIV-2 …), never the rule text — and its **Review Focus** names where a violation would hide in
this change. A step that adds or reshapes a module's interface states it — what callers must know, the kind of each
dependency behind it and how its tests cross the seam (`DEEP-5`) — and the design it was weighed against (`DEEP-7`).
A plan that would require breaking a MUST is a plan defect: change the plan, never the rule.

**Check what the plan prescribes before it is Ready.** A developer runs the plan's snippets, test names and commands as
written, so each one is checked before publishing, against the code it lands on — the base, or for a step that
builds on a `**Builds on:**` blocker's code, which does not exist yet, that blocker's plan:

- A snippet compiles there: apply the plan's snippets together in the grooming worktree, run `verify.compile` for
  their components, then restore every file it changed and delete every file it created, so the tree is clean again
  before *4. Publish*. A snippet that lands only on a blocker's code is read against that plan's signatures instead.
- A test name is a valid name in the module's language and test framework (a Kotlin backtick name takes no `:`), and
  a test that calls a helper calls it the way the helper's own code allows.
- A `grep`, verify or other command the plan expects a result of gives that result on the code as the plan leaves
  it — the plan's own new lines included.
- A test names its intent and its `AC<n>` label (`AC2 - the callback appends the chosen answer`): spell an exact test
  name, fixture or literal only where the criterion, the approved copy or a repository convention pins it.
- A mention of another story (its blocker, an overlap) says what this plan needs from it, so it stays true once that
  story merges.
The plan names the new types, tables, endpoints, events and fields after the glossary's terms, and where the code it
touches already uses an avoided word, says so in its **Review Focus** rather than planning a rename the story does not
ask for. No plan step edits the glossary.

## What the plan stands on

The plan's header carries two lines the orchestrator reads before the story is
implemented:

- `**Base:** <sha>` — `git rev-parse origin/<repository.default_branch>` in the grooming worktree: the code the plan
  was written against. The orchestrator compares the paths the plan names against the default branch since that
  commit (the `story` skill's *Plan drift*), and asks for a revision when they moved.
- `**Builds on:** #<blocker> (<its plan, relative link>)`, one per open blocker, or `none`. Find them before writing
  the plan, with the two scans of *5. Close the loop* (`analyst.md`): the open prerequisites, and the groomed stories
  whose plans change what yours changes. A blocker with no published plan yet is a `GATE: question` (recommended:
  groom #<blocker> first). Read each blocker's
  plan before writing yours and plan against the code as that plan leaves it: its new steps, types, signatures and
  copy are the starting point, and none of its steps is planned again. Where yours depends on a detail of its plan,
  say so in that step, so a blocker that merges off its plan shows up as drift.

An ordered identifier the default branch may take first — a migration version, a sequence or enum number — is never
fixed in the plan: name it "the next free one when implemented", with the naming rule it follows.

Stop once the plan is written: do not offer to execute it.
