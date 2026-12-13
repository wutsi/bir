# The lifecycle, step by step

This page walks through a feature from idea to done. At each step it says what you do, what the agent does for you,
what it leaves behind and where, and the decision that stays yours. The reference for the same flow (statuses,
permissions, the review rules) is [`WORKFLOW.md`](WORKFLOW.md).

---

## 1 · Define the feature

**You say:** `prd <feature>`

**The agent does:** 
1. The `product-manager` reads [PRODUCT.md](https://github.com/dot-org-ai/product.md) first: the product as it stands, 
its users and the problems it solves. It never asks what that file already answers. 
2. Then it interviews you, first to explore the idea and then to pressure-test it against `PRODUCT.md`, and writes the PRD. 
3. For a feature with UI, it has the `designer` build a clickable prototype from [DESIGN.md](https://stitch.google.com/docs/design-md/specification), 
your design system: its components, colours, type and display rules, so the prototype looks like your product, 
not a generic one. The prototype goes through a user journey, a visual language and a critique before you see it.

> NOTE: You write both `PRODUCT.md` and `DESIGN.md`; `bir init` does not create them.
> 
> The `product-manager` never edits`PRODUCT.md`: a feature that contradicts it is put to you as a question.

**You get:**

| Artifact                                                                 | Where                              |
|--------------------------------------------------------------------------|------------------------------------|
| The PRD                                                                  | `docs/prd/<NNN>-<slug>/README.md`  |
| The prototype (UI features)                                              | `docs/prd/<NNN>-<slug>/prototype/` |
| Screenshots and diagrams                                                 | `docs/prd/<NNN>-<slug>/images/`    |
| A row in the PRD index: number, status `draft` → `ready`, prototype path | `docs/prd/README.md`               |

> **Your call:** answer the interview, approve the PRD, and approve the prototype.

## 2 · Slice it into stories

**You say:** `slice PRD-<NNN>`

**The agent does:** Reads the PRD as a slicing brief and cuts it into vertical slices. Each slice delivers something a
user can see and is small enough for one plan. It files an epic and its sub-issues in dependency order.

**You get:**

| Artifact                                                      | Where                     |
|---------------------------------------------------------------|---------------------------|
| An epic issue citing the PRD                                  | the board, in the backlog |
| One sub-issue per slice, with its dependencies (`blocked by`) | the board, in the backlog |
| The epic linked back from the PRD and its index row           | `docs/prd/`               |

> **Your call:** approve the split before anything is filed.

## 3 · Triage

**You do:** decide which backlog stories are worth building and move them to triaged, or groom one straight from the
backlog. No agent runs here. Keep the board honest: every later step reads the board.

## 4 · Groom the story

**You say:** `groom <story-id>`

**The agent does:** 
1. The `analyst` reads the story, the code it touches, the PRD it cites and the repository's lessons
(`MEMORY.md`). 
2. It asks the questions a developer would otherwise get stuck on. 
3. It rewrites the story with acceptance criteria and a `UI: yes|no` flag, reuses the PRD's approved prototype 
(or has the designer build or extend one)
4. it writes an implementation plan: small steps, each with its tests, the rules the change commits to, and where a
reviewer should look hardest.
5. It ends the plan with its QA entries, one per acceptance criterion (`AC1`, `AC2`, …): a script — where to start,
what to do, what to see — for what the deployed environment could change, or `covered` for logic the code's tests
prove. Either way, the developer automates each criterion in the unit or integration tests, named after it (`AC2 - …`),
an API criterion through its endpoint: the script on TEST is a second check. The `tester` runs exactly these scripts after the deployment, so what
"passing" means is agreed now. Grooming a QA bug reuses the scripts that caught it.

**You get:**

| Artifact                                                    | Where                                                                      |
|-------------------------------------------------------------|----------------------------------------------------------------------------|
| The enriched story: acceptance criteria, `UI:` flag         | the issue body                                                             |
| The implementation plan, `<id>-<title>.md`                  | the `design` branch, under the PRD's `plans/` or `docs/superpowers/plans/` |
| The QA entries, one per acceptance criterion                | the plan's `## QA` section                                                 |
| The approved prototype (UI stories without a PRD prototype) | `docs/prototype/<component>/`, default branch                              |
| A lesson, when grooming taught one                          | `MEMORY.md`, default branch                                                |
| The card moved to **ready**                                 | the board                                                                  |

> **Your call:** answer its questions; approve the prototype when it asks. Read the plan if you want to steer the
> implementation. This is the cheapest moment to change course.

### 4.1 · Revise the plan

**When:** an agent finds the plan itself wrong after grooming. The reviewer or the developer stops with a
`GATE: plan` naming the plan line, or the tester's `INCONCLUSIVE` report points at a script that cannot run as written.
No agent but the analyst edits a plan.

**You say:** `revise <story-id>`, or just answer yes when `ship` asks whether to revise it. Without a gate, add the
defect in your words.

**The agent does:**
1. The `analyst` changes only what the defect needs, on the `design` branch, at the same path, and rebuilds the
   story's `## QA` checklist, keeping the ticks of the items that did not change.
2. A change to an acceptance criterion (`AC<n>`) or to the `UI:` flag comes to you first, as
   `AC<n>: <was> → <becomes>`, and nothing is edited until you approve.
3. It comments the revised plan on the story. The story keeps its status; a revision is not a review round.
4. The agent that gated re-reads the plan and carries on.

A story in **in testing** has merged code: only its `## QA` section can be revised. A story in **deploying** or
**done** cannot; file a new story.

> **Your call:** whether to revise, and any acceptance-criteria change.

## 5 · Ship

**You say:** 
- `ship <story-id>` for one groomed story, it takes the story from **ready** to deployed in three phases 
(implement, review, deploy), each in a fresh agent session, and stops only when it needs you. A story whose plan has
a `## QA` section gets a fourth phase, QA, once a QA runner is on (*Turn on QA*, in 5.4).
- or `ship sprint`, it does the same for every story in **ready**. A QA failure never stops the sprint.
- `qa <story-id>` runs the QA phase alone, for example again after a fix to the TEST environment.

### 5.1 · Implement

**The agent does:**
1. The `developer` creates the story branch.
2. It follows the plan step by step, tests first. For a UI story, its first step ports the approved prototype into
the production code.
3. It runs the components' `verify` commands.
4. It opens the pull request.

**You get:**

| Artifact                                                                      | Where          |
|-------------------------------------------------------------------------------|----------------|
| The story branch, with attributable commits (`AI-Agent`, `AI-Model` trailers) | the repository |
| The code and its tests                                                        | the branch     |
| The pull request, referencing the story                                       | GitHub         |
| The card moved to **in progress**, then **review**                            | the board      |

> **Your call:** none, unless it raises a `GATE: question`, or a `GATE: plan` when the plan turns out to be wrong (4.1).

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
| A review per round: `Round n — Approved` or `Round n — Changes requested`, with inline findings citing rule IDs | the pull request |
| The fix commits from the developer, after each pass                                                             | the branch       |
| A lesson, when the review taught one: a `Lesson:` line in the review, committed by the developer with its fixes | the pull request, then `MEMORY.md` |

> **Your call:** add the review's lesson to `MEMORY.md` when the review that taught it approved or ended the run — no
> developer pass follows to commit it, and the report names it. Otherwise none, unless the final review is blocked.
> Then fix the findings yourself, or with `Run the story
> skill for implement <story-id>`, and rerun the review: `Run the story skill for review <pr-number>`. That review starts a new count of rounds.

### 5.3 · Deploy

**The agent does:**
1. The `deployer` merges the approved pull request. It never merges a head that no review approved.
2. If the merge conflicts, it resolves a mechanical conflict and sends the pull request back to review; it leaves a
real conflict to the developer.
3. It waits for the deployment workflows, restarting a failed run up to `deployment.restarts` times (2 by default).
4. It closes the story and moves it to testing.

**You get:**

| Artifact                                                                | Where              |
|-------------------------------------------------------------------------|--------------------|
| The merge commit                                                        | the default branch |
| The deployment run                                                      | your CI            |
| The story closed, the card moved to **deploying**, then **in testing**  | the board          |

> **Your call:** none.

To rerun a single phase, for example after fixing something by hand, say `Run the story skill for implement
<story-id>`, `review <pr-number>`, `merge <pr-number>` or `qa <story-id>`.

### 5.4 · QA

For a story whose plan has a `## QA` section, once a QA runner is on: `ui` when the profile's `qa.ui.base_url` names
the TEST web app, `api` when `qa.api.base_url` names the TEST API.

**The agent does:**
1. The `tester` waits until TEST serves the merged change (the profile's `qa.version_url`, when set).
2. It runs each QA script through its runner. A `ui` script runs in a browser (Playwright), with a screenshot at every
check, and a screen the approved prototype shows is screenshotted next to the prototype. An `api` script runs with
[Hurl](https://hurl.dev), keeping its transcript.
3. It gives every script a verdict: ✓ passed, ✗ failed, ? could not check (a script problem, not a bug), ○ manual
(no agent can check it), ◇ covered (the code's tests check it).
4. It pushes the evidence (screenshots, API transcripts) to the `qa` branch and posts one report on the story,
failures first.
5. On a failure, it files one bug: labelled with the profile's `tracker.issue_labels.bug`, a sub-issue of the story's epic (or of the story, with no epic),
carrying the failing scripts, and placed in **triaged**. The story is marked *blocked by* the bug.

**You get:**

| Artifact                                                                 | Where                                     |
|--------------------------------------------------------------------------|-------------------------------------------|
| The QA report: verdict, one row per criterion, screenshots, prototype vs live | a comment on the story                |
| The screenshots, console errors and API transcripts                      | the `qa` branch, `<id>/<run>/`            |
| On a failure: the bug, blocking the story                                | the board, in **triaged**                 |
| The `## QA` checklist ticked: covered and passed items, a failure's bug  | the story's description                   |

The story stays in **in testing**: moving it to done is still yours.

> **Your call:** none. The report waits for you.

#### Turn on QA

QA is off until a runner is: with no `qa` block in `.agents/project-profile.yaml`, or every `base_url` empty, every
script is left to you and `ship` stops at the deployment. To turn it on:

1. **Fill in the `qa` block.** `qa.branch` is required, plus one block per runner you want. Each key is described in
   the runner's *Profile block* ([`ui.md`](references/qa/ui.md), [`api.md`](references/qa/api.md)) and commented in
   `templates/project-profile.yaml`. The smallest API setup, for scripts on public endpoints only:

   ```yaml
   qa:
     branch: qa                      # the evidence branch, never merged
     version_url: /version           # optional: a path on TEST returning the deployed commit SHA
     api:
       base_url: https://api.test.example.com
       accounts: {}                  # no script signs in
       variables:
         tenant_id: "1"              # values every script gets as {{tenant_id}}, never a secret
   ```

   A value that differs per machine, or that you would rather not commit, can name an environment variable instead:
   `base_url: ${QA_API_URL}`, `tenant_id: ${QA_TENANT_ID}` (upper case; *The profile* in
   [`README.md`](README.md)). The agents read it when they run, and `bir doctor <project>` reports one that is not set.

   A signed-in script needs a test account: `{ user_env, password_env }` with a `login`, or `{ token_env }` for a token
   issued ahead (an API key). The profile names environment variables, never the values. Sign-in the tester cannot
   complete on its own — a code sent by email or SMS — needs a TEST account that skips it, or a `token_env`.
2. **Install the runners' tools.** `bir skills` installs Hurl (`api`); the `ui` runner prints its Playwright install
   command the first time it is missing.
3. **Set the variables** in the shell the agents run in: every account's a script names, and every `${NAME}` the
   profile uses.
4. **Make sure the tester tests the new version.** The deployer waits for the workflow runs the merge starts (only
   `deployment.workflows` when it lists some); the tester starts once they are green. When TEST is deployed some other
   way, or later than those runs, set `qa.version_url`: the tester waits until TEST serves the merged commit. Without
   it, the report says *SHA not verified*.

Then `qa <story-id>` on a story in testing whose plan has a `## QA` section runs it once. A missing tool, variable or
unreachable `base_url` ends the run `blocked`, naming what to fix, with no report and no bug.

## 6 · QA

**You do:** open the QA report on the story. It is built to take two minutes: the verdict on the first line, failures
first, a screenshot per check. The story's `## QA` checklist shows the same at a glance: the tester ticks the items the
code's tests cover and the ones its scripts pass, and links a failure's bug (`- [ ] AC3 — Sign in — #6555`). The
`(manual)` items are yours: check each one on TEST and tick it.

**Done when every box is ticked.** Move a story to done only once its checklist is complete: a convention you keep, not
one the agents enforce (moving to done stays yours).

- **`PASS`:** skim the screenshots and the prototype-vs-live pairs, tick the manual items once checked, then move the
  card to **done**.
- **`FAIL`:** the bug is already filed in **triaged**, with the failing scripts. `groom` it: it goes through steps 4
  and 5 like any other story, and its own QA reruns the scripts that caught it. When it ships and passes, run
  `qa <story-id>` on the original: its items are ticked, the bug link kept as ` — #<bug> (fixed)`. Then move it to done.
- **`INCONCLUSIVE`:** some checks could not be run as written: a script problem, not a bug. Run
  `revise <story-id>` to fix those scripts in the plan's `## QA` section, then run `qa <story-id>` again; or check the `?` rows yourself.
  (`groom` refuses a story already in testing.)

A story with no QA script a runner can check (groomed before QA scripts existed, every criterion `covered` or
`manual`, or QA off in the profile) gets no report: test it where it was deployed, as before. `UI: yes` or `no` makes
no difference; what decides is the plan's `## QA`. If it fails, file the failure as a new story citing the original.

Either way, once a story is done, prune `MEMORY.md`: promote a lesson that generalizes and delete one that went stale.

---

## Every artifact, at a glance

| Artifact                                 | Made at       | By                           | Lives in                                                 | Read later by                  |
|------------------------------------------|---------------|------------------------------|----------------------------------------------------------|--------------------------------|
| PRD                                      | 1             | product-manager              | `docs/prd/<NNN>-<slug>/README.md`                        | slice, analyst                 |
| Prototype                                | 1 or 4        | designer                     | the PRD's `prototype/`, or `docs/prototype/<component>/` | analyst, developer             |
| Epic and stories                         | 2 (or you)    | slice                        | the board                                                | every agent                    |
| Acceptance criteria                      | 4             | analyst                      | the story's issue body                                   | developer, reviewer, tester    |
| QA scripts                               | 4             | analyst                      | the plan's `## QA` section, on the `design` branch       | tester                         |
| Plan (and its revisions)                 | 4, 4.1        | analyst                      | the `design` branch                                      | developer, reviewer, deployer  |
| Code, tests, pull request                | 5 · implement | developer                    | the story branch, GitHub                                 | reviewer                       |
| Reviews                                  | 5 · review    | reviewer                     | the pull request                                         | developer                      |
| QA report and evidence                   | 5 · QA        | tester                       | a comment on the story, the `qa` branch                  | you                            |
| Bug                                      | 5 · QA        | tester                       | the board, in triaged                                    | analyst                        |
| Lessons                                  | 4–5           | analyst, developer (the reviewer's via the review body) | `MEMORY.md`                       | every agent, on every story    |
| Agent report (`OUTCOME`, `NEXT`, `GATE`) | every step    | every agent                  | the session                                              | you, the orchestrating skill   |

Every commit, pull request and comment an agent writes carries its agent, model and harness. A comment without them
was written by a person.
