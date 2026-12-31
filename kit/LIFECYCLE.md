# The lifecycle, step by step

This page walks through a feature from idea to done. At each step it says what you do, what the agent does for you,
what it leaves behind and where, and the decision that stays yours. The reference for the same flow (statuses,
permissions, the review rules) is [`WORKFLOW.md`](WORKFLOW.md).

---

## 1 · Define the feature

**You say:** what the feature is, to the `bir` agent (`claude --agent bir`).
In a plain session, `bir-prd <feature>` does the same.

`bir` dispatches the `product`, then the `designer`, and brings you their questions.
It also slices the PRD, grooms and ships one story at a time, and has a bug investigated.
On OpenCode 2, it ships a whole sprint too. It has a sprint's retro written on
either harness.
A plan revision runs in a plain session.

**The agent does:** 
1. The `product` reads [PRODUCT.md](https://github.com/dot-org-ai/product.md) first: the product as it stands, 
its users and the problems it solves. It never asks what that file already answers. 
2. Then it interviews you, first to explore the idea and then to pressure-test it against `PRODUCT.md` and your
`GLOSSARY.md`, and writes the PRD, with the domain terms it proposes to add.
3. For a feature with UI, the `designer` then builds a clickable prototype from [DESIGN.md](https://stitch.google.com/docs/design-md/specification), 
your design system: its components, colours, type and display rules, so the prototype looks like your product, 
not a generic one. The prototype goes through a user journey, a visual language and a critique before you see it.
4. Once you approve it, the `product` publishes the PRD and the prototype together.

> NOTE: You write `PRODUCT.md`, `DESIGN.md` and `GLOSSARY.md` (your domain language: one term per entry, with the
> words to avoid); `bir init` does not create them.
>
> A feature that contradicts one of them is put to you as a question. A new domain term is a proposal in the PRD's §10.
> You review the words of each term when you approve the PRD.
>
> You can also write `ARCHITECTURE.md`: the components, their boundaries and
> what depends on what.
>
> No agent edits these four files while it works.
> When the code and a file disagree, the agent logs it. You then align the files
> (step 7).

**You get:**

All four live on the `bir` branch, at these paths ([`references/records.md`](references/records.md)):

| Artifact                                                                 | Where                              |
|--------------------------------------------------------------------------|------------------------------------|
| The PRD                                                                  | `.bir/prd/<NNN>-<slug>/README.md`  |
| The prototype (UI features)                                              | `.bir/prd/<NNN>-<slug>/prototype/` |
| Screenshots and diagrams                                                 | `.bir/prd/<NNN>-<slug>/images/`    |
| A row in the PRD index: number, status `draft` → `ready`, prototype path | `.bir/prd/README.md`               |

> **Your call:** answer the interview, approve the PRD, and approve the prototype.

## 2 · Slice it into stories

**You say:** yes, when `bir` offers to slice the PRD, or "slice PRD-<NNN>".
`bir` dispatches the `product` for it, in a new session.
In a plain session, `bir-slice PRD-<NNN>` does the same in that session.

**The agent does:** Reads the PRD as a slicing brief and cuts it into vertical slices. Each slice delivers something a
user can see and is small enough for one plan. It files an epic and its sub-issues in dependency order. Only a slice that
needs another's merged work waits for it; plans record other shared files as soft overlaps.

**You get:**

| Artifact                                                      | Where                     |
|---------------------------------------------------------------|---------------------------|
| An epic issue citing the PRD                                  | the board, in the backlog |
| One sub-issue per slice, with its dependencies (`blocked by`) | the board, in the backlog |
| The epic linked back from the PRD and its index row           | `.bir/prd/`, `bir` branch |

> **Your call:** approve the split before anything is filed.

## 3 · Triage

**You do:** decide which backlog stories are worth building and move them to triaged, or groom one straight from the
backlog. No agent runs here. Keep the board honest: every later step reads the board.

## 4 · Groom the story

**You say:** "groom <story-id>" to the `bir` agent, or yes when it offers to groom a story it just sliced.
In a plain session, `bir-groom <story-id>` does the same.

Either way, the session dispatches the `analyst`, and the `designer` when the story needs a prototype. It brings you
their questions.

When the story needs a term your glossary lacks, the `analyst` asks you for it.
The term stays in the story until you align your documents (step 7).

**The agent does:** 
1. The `analyst` reads the story, the code it touches and the PRD it cites. 
2. It settles the questions a developer would otherwise get stuck on.
   With a ready PRD, it decides them, and lists each as a `Decided — …` item in the
   story's `## QA` checklist. Without one, it asks you.
3. It rewrites the story with acceptance criteria and a `UI: yes|no` flag, reuses the PRD's approved prototype 
(or hands off, and the `designer` builds or extends one for you to approve). To see the design before you groom, run `bir-prototype <story-id>`: `bir-groom`
reuses the prototype you approved.
4. It writes an implementation plan: small steps, each with its tests, the rules the change commits to, and where a
reviewer should look hardest.
5. It ends the plan with its QA entries, one per acceptance criterion (`AC1`, `AC2`, …): a `manual` script — where to
start, what to do, what to see — for what the deployed environment could change, or `covered` for logic the code's
tests prove. Either way, the developer automates each criterion in the unit or integration tests, named after it
(`AC2 - …`), an API criterion through its endpoint — all but one the plan's note says nothing in the repository can
reach (a real email, the deployed logs): your manual check on TEST is a second check. You run exactly these
scripts after the deployment (step 6), so what "passing" means is agreed now. Grooming a bug reuses the script that
caught it.

**A bug starts with `bir-investigate`, not with a PRD.**
Say `bir-investigate <symptom>`, or `bir-investigate <issue-id>` for a bug already
filed.
The `investigator` reproduces the bug, proves the root cause and files the
bug.
Its findings are in `.bir/stories/<id>/investigation.md` on the `bir` branch, with
the evidence in `evidences/` beside it. The bug links them.
It starts in the environment where the bug was reported, when the profile
configures it, and falls back to the sandbox.
It files nothing when it finds no root cause.
Add `--dry-run` to print the bug without filing it.

> **Your call:** read the root cause, then `bir-groom` the bug. The analyst plans
> the fix from that root cause, without a feature interview.

**You get:**

| Artifact                                                    | Where                                                                      |
|-------------------------------------------------------------|----------------------------------------------------------------------------|
| The enriched story: acceptance criteria, `UI:` flag         | the issue body                                                             |
| The implementation plan                                     | the `bir` branch: `.bir/stories/<id>/plan.md`                              |
| The QA entries, one per acceptance criterion                | the plan's `## QA` section                                                 |
| The approved prototype (UI stories)                         | the `bir` branch: `.bir/stories/<id>/prototype/`, or the PRD's `prototype/` when the story reuses it unchanged |
| The card moved to **ready**                                 | the board                                                                  |

> **Your call:** answer any question it asks; approve the prototype.
> No timer ever approves a prototype for you. Read the plan if you want to steer the
> implementation. This is the cheapest moment to change course.

### 4.1 · Revise the plan

**When:** an agent finds the plan itself wrong after grooming. The reviewer or the developer stops with a
`GATE: plan` naming the plan line, or you find a `manual` script that cannot be followed as written.
No agent but the analyst edits a plan.

**You say:** `revise <story-id>`, with the defect in your words.
`bir-ship` and a sprint revise a plan on their own when an agent gates on it.

**The agent does:**
1. The `analyst` changes only what the defect needs, on the `bir` branch, at the plan's path, and rebuilds the
   story's `## QA` checklist, keeping the ticks of the items that did not change.
2. A change to an acceptance criterion (`AC<n>`) or to the `UI:` flag comes to you first, as
   `AC<n>: <was> → <becomes>`, and nothing is edited until you approve.
   In a sprint, an unanswered change takes the agent's recommendation after `sprint.gate_timeout` minutes.
   A `gate_timeout` of 0 disables this.
   It lands in the story's `## QA` checklist as an `Assumed — …` item for you to confirm.
3. It comments the revised plan on the story. The story keeps its status; a revision is not a review round.
4. The agent that gated re-reads the plan and carries on.

A story in **in testing** has merged code: only its `## QA` section can be revised. A story in **deploying** or
**done** cannot; file a new story.

> **Your call:** any acceptance-criteria change.

## 5 · Ship

**You say:** 
- to the `bir` agent, `ship 42`, or yes when it offers to ship the story it just groomed. It runs the same phases as
`bir-ship <story-id>`, and brings you their questions;
- `bir-ship <story-id>` for one groomed story, it takes the story from **ready** to deployed and verified in four phases
(implement, review, deploy, verify), each in a fresh agent session, and stops only when
it needs you. What the tester leaves is yours (step 6).
- or, to the `bir` agent on OpenCode 2, `ship the sprint`: it does the same for every story in **ready**. One blocked story never stops the sprint: it is set
aside with the stories that depend on it, and the rest carry on. A blocked merge or deployment is the exception: it
stops the run, since every later merge would land on the same default branch.

When the sprint logs `run.end`, `bir` has the `investigator` write its retro.
The `investigator` reads the events log and writes `.bir/sprints/<id>/retro.md`.
The file says where the time went: the agents, your gates, waits for a lane,
the merge queue.
It also says what the sprint cost, per story and per agent.
It compares the sprint with the past 7 finished sprints.
It also says why, and gives 3 to 5 recommendations for the process, the work
or the kit.
It only proposes: the changes are yours to make.
You can also ask `bir` for the retro of a sprint.
In a plain session, `bir-retro` does the same.

### 5.1 · Implement

**The agent does:**
1. The `developer` creates the story branch.
2. It follows the plan step by step, tests first. For a UI story, its first step ports the approved prototype into
the production code.
3. It runs the tests the change touches.
4. It opens the pull request, and CI runs the full verify.
5. It runs the full verify locally, in the background, only for a component no
   check covers.
6. It moves the story to **review** once everything is green.

**You get:**

| Artifact                                                                      | Where          |
|-------------------------------------------------------------------------------|----------------|
| The story branch, with attributable commits (`AI-Agent`, `AI-Model` trailers) | the repository |
| The code and its tests                                                        | the branch     |
| The pull request, referencing the story                                       | GitHub         |
| The card moved to **in progress**, then **review**                            | the board      |

> **Your call:** none, unless it raises a `GATE: question`. It decides what the plan leaves open, and lists each
> decision in the pull request and in the `## QA` checklist.

### 5.2 · Review

**The agent does:**
1. The `reviewer` checks the pull request against the story, the plan and the rule sets the project registered.
2. It never changes the code: every blocking finding goes back to the developer in one review; a non-blocking note (a CONSIDER, a nit) rides along
   with the approval or that review and never costs a round.
3. It allows at most `review.rounds` rounds (3 by default) and one final review, and approves only a head with every check green. It never
merges.

**You get:**

| Artifact                                                                                                        | Where            |
|-----------------------------------------------------------------------------------------------------------------|------------------|
| A review per round: `Round n — Approved`, `Round n — Changes requested (author)`, `Final — Approved` or `Final — Changes requested`, with inline findings citing rule IDs | the pull request |
| The fix commits from the developer, after each pass                                                             | the branch       |

> **Your call:** none, unless the final review is blocked. Then fix the findings yourself, or with
> `bir-implement <story-id>`, and rerun the review: `bir-review <pr-number>`. That review starts a new count of rounds.

### 5.3 · Deploy

**The agent does:**
1. The `deployer` merges the approved pull request. It never merges a head that no review approved: it sends that one
back to review.
2. If the merge conflicts, it resolves a mechanical conflict and sends the pull request back to review; it leaves a
real conflict to the developer. A file whose version another story took (`conflicts.ordered`) goes to the developer too.
3. It waits for the deployment workflows, restarting a failed run up to `deployment.restarts` times (2 by default).
4. When a run stays red after its restarts, it runs the `components[].rollback` command of each touched component that
sets one, reverts the merged pull request with `gh pr revert`, merges that revert, waits for its deployment, and stops
for `bir-investigate` to file the bug.
5. Otherwise it closes the story, ticks its `(covered by tests)` QA items (their tests passed before the merge) and
moves it to testing.

**You get:**

| Artifact                                                                | Where              |
|-------------------------------------------------------------------------|--------------------|
| The merge commit                                                        | the default branch |
| The deployment run                                                      | your CI            |
| The story closed, the card moved to **deploying**, then **in testing**  | the board          |
| The `## QA` checklist's covered items ticked                            | the story's description |

> **Your call:** none.

### 5.4 · Verify

**The agent does:**
1. The `tester` checks each criterion the tests do not cover on TEST. When TEST is not usable, it uses the sandbox.
   When the plan's `## QA` names the sandbox, it checks the whole story there.
   On TEST, it runs the profile's set-up steps before the checks and its clean-up steps after them, once per story.
   After a failed set-up, the criteria it would check are `NOT VERIFIED`, never `FAIL`.
   It also replays a bug's reproduction. It never runs the tests of a covered criterion again.
2. It posts one comment on the story: `PASS`, `FAIL` or `NOT VERIFIED` for each one, with the evidence.
   A covered criterion is listed as `covered by tests, not rerun`.
3. It ticks each criterion that passed, and writes where on the item.
4. It moves the story to done when every criterion it checked passed and no QA item is unticked.

It never fixes code and never files a bug.

A story whose every criterion is covered by tests needs no environment, unless it is a bug. Any other story needs
`environment.test.urls` or `environment.sandbox` in the profile. With neither, it is not verified and its QA is yours.

In a sprint, stories are verified one at a time. After a failure, the waiting stories that depend on the failed
one are held back for that sprint, and the report names them.

**You get:**

| Artifact                                              | Where                   |
|-------------------------------------------------------|-------------------------|
| The verdicts and their evidence                       | a comment on the story  |
| The criteria that passed, ticked, with where          | the story's description |
| The story in **done**, or in **in testing** with what is left | the board       |

> **Your call:** none, unless something is left (step 6). If only `Decided — …` or `Assumed — …` items are left, tick
> the ones you agree with. `bir-ship <story-id>` then moves the story to done.

To rerun a single phase, for example after fixing something by hand, say `bir-implement <story-id>`,
`bir-review <pr-number>` or `bir-deploy <pr-number>`, in a session without `bir`.

## 6 · QA

QA starts from what the `tester` left: the criteria that failed, and the ones it could not verify.
A story it moved to **done** needs nothing from you.

**Evidence on request, with `bir-verify`:** `bir-verify <story-id>` checks each
acceptance criterion and gives it `PASS`, `FAIL` or `NOT VERIFIED`, with the
evidence.
It checks a bug where the bug was found, when the fix is deployed there.
Otherwise it uses the sandbox, then a local worktree.
Choose the place yourself with `--env local|sandbox|test|production`.
It posts one comment on the story for each run, with the screenshots and logs.
Add `--dry-run` to print the result instead.
It only reports, and ticks nothing.

**You do:** open the story, and read the tester's comment. Its `## QA` checklist shows where QA stands:

- A ticked `(covered by tests)` item is proven by the code's tests.
- `verified on test` means that the tester saw it pass on TEST.
- `verified on sandbox` means that it passed on a sandbox copy. Check it on TEST if the deployed version matters,
  unless the plan's `## QA` names the sandbox.
- Every unticked item is yours. Follow its script from the plan's `## QA` section (the story's **QA:** link) on TEST,
  and tick it when every `expect` holds.

**Done when every box is ticked.** The tester moves a story to done only when every criterion it checked passed and
no box is unticked. In any other case the move is yours.

- **A check you ran passes:** tick it. When all are ticked, move the card to **done**.
- **A `Decided — …` or `Assumed — …` item:** an answer an agent gave for you.
  It has no script. Tick it when you agree, or file a bug when you do not.
- **A check fails:** file a bug: labelled with the profile's `tracker.issue_labels.bug`, a sub-issue of the story's
  epic (or of the story, with no epic), added to the board in **triaged**, and mark the story *blocked by* it. Its
  body says what failed, so grooming can reuse the script:

  ```markdown
  ## Failing QA
  
  Story: #<story> · AC<n> — <title> · checked on TEST at <date>
  
  <the failing entry, copied from the story's plan: start, steps, expect>
  
  Observed: <what you saw instead, for each expect that failed; a screenshot if it helps>
  ```

  Link it on the item, after its suffix (`- [ ] AC3 — Sign in (manual) — #6555`).
  When you do not know why it fails, `bir-investigate` the bug first.
  Then `bir-groom` the bug: it goes through
  steps 4 and 5 like any other story, and its own QA reuses the script that failed, under the bug's own label. When it ships and passes, check the original again, tick it,
  and move it to done.
- **A script cannot be followed as written:** a script problem, not a bug. Run `revise <story-id>` to fix it in the
  plan's `## QA` section (`bir-groom` refuses a story already in testing), then check it.

`UI: yes` or `no` makes no difference; what decides is the plan's `## QA`. A story groomed before QA scripts existed
has no checklist: test it where it was deployed, and file a failure as a new story citing the original.

### Show it to stakeholders

Ask the `bir` agent to record a demo, or run `bir-demo PRD-NNN` in a session
without `bir`. It records a short video of the feature: the problem, the main
flow and the result, with slides and captions. `bir-demo <story-id>` does it for
one story. An existing demo is kept unless you confirm a rebuild.
The best time is once every story of the feature is done.
It records on test, or in the sandbox when test is not usable.
Choose with `--env sandbox|test|production`. In production it only reads.
The video shows the app on a phone. Change that with `demo.viewport` in the
profile, or `--viewport desktop` for one video.

**You do:** approve the storyboard, then watch the video. Nothing is published
before you approve it.
The video stays in `.bir/demos/`, unless the profile's `demo.publish` sends it to
GitHub or through your own upload command.

---

## 7 · Align your documents

Your documents drift as the code changes.
While the agents work, they log each contradiction they come across in
`.bir/contradictions.jsonl`, in your main checkout.
Once a story or a sprint shipped, you see that list, and the files to align.

Align after each feature. Why: a new term reaches the glossary only then, and
the stories of another PRD could pick another word for it.

**You say:** "align the documents with the code" to the `bir` agent.
In a plain session, `bir-align` does the same. `bir-align DESIGN.md` takes one
file.

**The agent does:**
1. Each file's owner starts from the log, then compares the whole file with the
   merged code: the `product` for
   `PRODUCT.md` and `GLOSSARY.md`, the `designer` for `DESIGN.md`, and the
   `developer` for `ARCHITECTURE.md`.
2. You get one list. Each row has the current text, the new text and the code
   that shows it.
3. Each owner applies the rows you approved, in a pull request you merge.

It never changes the code, and never creates a missing file.
What the code cannot prove, such as your users' needs, stays as you wrote it.

> **Your call:** refuse a row when the code is what is wrong. Then
> `bir-investigate` the bug. A row you refused is not suggested again.

---

## Every artifact, at a glance

| Artifact                                 | Made at       | By                           | Lives in                                                 | Read later by                  |
|------------------------------------------|---------------|------------------------------|----------------------------------------------------------|--------------------------------|
| PRD                                      | 1             | `product` agent              | `.bir/prd/<NNN>-<slug>/README.md`, `bir` branch          | slice, analyst                 |
| Prototype                                | 1 or 4        | designer                     | the PRD's `prototype/`, or `.bir/stories/<id>/prototype/`; the approved one is published on the `bir` branch; the developer folds it into `docs/prototype/<component>/` | analyst, developer             |
| Epic and stories                         | 2 (or you)    | slice                        | the board                                                | every agent                    |
| Acceptance criteria                      | 4             | analyst                      | the story's issue body                                   | developer, reviewer, you       |
| QA scripts                               | 4             | analyst                      | the plan's `## QA` section, on the `bir` branch          | tester, you                    |
| Plan (and its revisions)                 | 4, 4.1        | analyst                      | the `bir` branch                                         | developer, reviewer, deployer  |
| Code, tests, pull request                | 5 · implement | developer                    | the story branch, GitHub                                 | reviewer                       |
| Reviews                                  | 5 · review    | reviewer                     | the pull request                                         | developer                      |
| Verification comment and ticks           | 5 · verify    | tester                       | the story                                                | you                            |
| A bug's root cause and evidence          | before 4      | investigator                 | the bug's issue body; `.bir/stories/<id>/investigation.md` and `evidences/` | you, analyst          |
| Demo video                               | after 6       | `presenter`, or `bir-demo`   | `.bir/demos/<id>/` on your machine, and where `demo.publish` says | you, your stakeholders |
| Bug                                      | 6 · QA        | you, or the investigator     | the board                                                | analyst                        |
| Sprint record (run file, events log)     | 5 · sprint    | the `bir` agent                  | `.bir/sprints/<id>/`, on the `bir` branch too            | you, `bir-retro`                   |
| Sprint retro (`retro.md`, metrics)       | after 5       | the `investigator`, or `bir-retro` | `.bir/sprints/<id>/`, on the `bir` branch too            | you                            |
| Agent report (`OUTCOME`, `NEXT`, `GATE`) | every step    | every agent                  | the session                                              | you, the orchestrating skill   |

Every commit, pull request and comment an agent writes carries its agent, model and harness. A comment without them
was written by a person.
