# The lifecycle, step by step

This page walks through a feature from idea to done. At each step it says what you do, what the agent does for you,
what it leaves behind and where, and the decision that stays yours. The reference for the same flow (statuses,
permissions, the review rules) is [`WORKFLOW.md`](WORKFLOW.md).

```mermaid
flowchart LR
    idea([Your idea])
    product[/"PRODUCT.md"/]
    design[/"DESIGN.md"/]

    s1["1 · Define<br/><small>product-manager<br/>designer</small>"]
    prd[/"PRD + HTML prototype"/]
    s2["2 · Slice<br/><small>you</small>"]
    stories[/"Epic + stories"/]
    s3["3 · Triage<br/><small>you</small>"]
    s4["4 · Groom<br/><small>analyst<br/>designer</small>"]
    plan[/"Acceptance criteria <br/> plan <br/> prototype"/]
    subgraph s5["5 · Ship: ship &lt;id&gt; · ship sprint"]
        direction LR
        impl["Implement<br/><small>developer</small>"]
        pr[/"Code + tests + pull request"/]
        rev["Review<br/><small>reviewer</small>"]
        approved[/"Approved pull request"/]
        dep["Deploy<br/><small>deployer</small>"]
        qa["QA<br/><small>tester</small>"]
        impl --> pr --> rev --> approved --> dep --> qa
        rev -- substantive findings --> impl
        dep -- conflict it cannot resolve --> impl
    end
    report[/"Merged + deployed + QA report<br/>the story in Testing"/]
    bug[/"Bug, in Triaged"/]
    s6["6 · QA<br/>you"]
    done([Done])

    idea --> s1
    product --> s1
    design --> s1
    s1 --> prd --> s2 --> stories --> s3 --> s4
    design -.-> s4
    s4 --> plan --> impl
    qa --> report --> s6 --> done
    dep -. no QA scripts .-> s6
    qa -- fails --> bug --> s4

    classDef you fill:#fde68a,stroke:#b45309,color:#111;
    classDef artifact fill:#e0f2fe,stroke:#0369a1,color:#111;
    class s3,s6 you;
    class idea,product,design,prd,stories,plan,pr,approved,report,bug artifact;
```

## Your checkpoints

The agents stop and wait for you at these points only. Everything in between runs without you.

| When       | What the agent shows you                                    | What you answer                            |
|------------|-------------------------------------------------------------|--------------------------------------------|
| Any step   | `GATE: question`: a product or plan decision it cannot make | the decision, one question at a time       |
| 1 · Define | the PRD's path and a five-line summary                      | approve it, or say what to change          |
| 1 or 4     | `GATE: prototype`: the paths of the changed prototype files | open them; approve, or give feedback       |
| 2 · Slice  | the epic and a table of the proposed stories                | approve the split, or reshape it           |
| 3 · Triage | (nothing: this step is yours)                               | which stories are worth building           |
| 5 · Ship   | (nothing: you choose the moment)                            | when to `ship <story-id>` or `ship sprint` |
| 6 · QA     | the QA report on the story: verdict, screenshots, prototype vs live | `PASS`: move it to done; `FAIL`: `groom` the bug it filed |
| 6 · QA     | an `INCONCLUSIVE` report: rows marked `?`                   | fix those scripts in the plan, then `qa <story-id>`; or check the `?` rows yourself |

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
5. It ends the plan with its QA scripts, one per acceptance criterion (`AC1`, `AC2`, …): where to start, what to do,
what to see. The `tester` runs exactly these after the deployment, so what "passing" means is agreed now. Grooming a
QA bug reuses the scripts that caught it.

**You get:**

| Artifact                                                    | Where                                                                      |
|-------------------------------------------------------------|----------------------------------------------------------------------------|
| The enriched story: acceptance criteria, `UI:` flag         | the issue body                                                             |
| The implementation plan, `<id>-<title>.md`                  | the `design` branch, under the PRD's `plans/` or `docs/superpowers/plans/` |
| The QA scripts, one per acceptance criterion                | the plan's `## QA` section                                                 |
| The approved prototype (UI stories without a PRD prototype) | `docs/prototype/<component>/`, default branch                              |
| A lesson, when grooming taught one                          | `MEMORY.md`, default branch                                                |
| The card moved to **ready**                                 | the board                                                                  |

> **Your call:** answer its questions; approve the prototype when it asks. Read the plan if you want to steer the
> implementation. This is the cheapest moment to change course.

## 5 · Ship

**You say:** 
- `ship <story-id>` for one groomed story, it takes the story from **ready** to deployed in three phases 
(implement, review, deploy), each in a fresh agent session, and stops only when it needs you. A `UI: yes` story whose
plan has QA scripts gets a fourth phase, QA, when the profile's `qa.ui.base_url` is set.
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

> **Your call:** none, unless it raises a `GATE: question`, for example when the plan turns out to be wrong.

### 5.2 · Review

**The agent does:**
1. The `reviewer` checks the pull request against the story, the plan and the rule sets the project registered.
2. When a pass has only trivial findings, it fixes them itself.
3. When any finding is substantive (behavior, contracts, security, a deviation from the plan), it hands the whole
pass back to the developer.
4. It allows at most three rounds and one final review, and approves only a head with every check green. It never
merges.

**You get:**

| Artifact                                                                                                        | Where            |
|-----------------------------------------------------------------------------------------------------------------|------------------|
| A review per round: `Round n — Approved` or `Round n — Changes requested`, with inline findings citing rule IDs | the pull request |
| The fix commits from whoever owned the pass                                                                     | the branch       |
| A lesson, when the review taught one                                                                            | `MEMORY.md`      |

> **Your call:** none, unless the final review is blocked. Then fix the findings yourself, or with `Run the story
> skill for implement <story-id>`, and rerun the review: `Run the story skill for review <pr-number>`. That review starts a new count of rounds.

### 5.3 · Deploy

**The agent does:**
1. The `deployer` merges the approved pull request. It never merges a head that no review approved.
2. If the merge conflicts, it resolves a mechanical conflict and sends the pull request back to review; it leaves a
real conflict to the developer.
3. It waits for the deployment workflows, restarting a failed run up to twice.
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

For a `UI: yes` story whose plan has QA scripts, when the profile's `qa.ui.base_url` names the TEST environment.

**The agent does:**
1. The `tester` waits until TEST serves the merged change (the profile's `qa.version_url`, when set).
2. It runs each QA script in a browser (Playwright) and takes a screenshot at every check. A screen the approved
prototype shows is screenshotted next to the prototype.
3. It gives every script a verdict: ✓ passed, ✗ failed, ? could not check (a script problem, not a bug), ○ manual
(no agent can check it).
4. It pushes the screenshots to the `qa` branch and posts one report on the story, failures first.
5. On a failure, it files one bug: labelled with the profile's `tracker.issue_labels.bug`, a sub-issue of the story's epic (or of the story, with no epic),
carrying the failing scripts, and placed in **triaged**. The story is marked *blocked by* the bug.

**You get:**

| Artifact                                                                 | Where                                     |
|--------------------------------------------------------------------------|-------------------------------------------|
| The QA report: verdict, one row per criterion, screenshots, prototype vs live | a comment on the story                |
| The screenshots and console errors                                       | the `qa` branch, `<id>/<run>/`            |
| On a failure: the bug, blocking the story                                | the board, in **triaged**                 |

The story stays in **in testing**: moving it to done is still yours.

> **Your call:** none. The report waits for you.

## 6 · QA

**You do:** open the QA report on the story. It is built to take two minutes: the verdict on the first line, failures
first, a screenshot per check.

- **`PASS`:** skim the screenshots and the prototype-vs-live pairs, then move the card to **done**.
- **`FAIL`:** the bug is already filed in **triaged**, with the failing scripts. `groom` it: it goes through steps 4
  and 5 like any other story, and its own QA reruns the scripts that caught it. When it ships and passes, the original
  is no longer blocked: move it to done.
- **`INCONCLUSIVE`:** some checks could not be run as written: a script problem, not a bug. Fix those scripts in the
  plan's `## QA` section on the `design` branch, then run `qa <story-id>` again; or check the `?` rows yourself.
  (`groom` refuses a story already in testing.)

A story without QA scripts (`UI: no`, groomed before QA scripts existed, or QA off in the profile) gets no report:
test it where it was deployed, as before. If it fails, file the failure as a new story citing the original.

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
| Plan                                     | 4             | analyst                      | the `design` branch                                      | developer, reviewer, deployer  |
| Code, tests, pull request                | 5 · implement | developer                    | the story branch, GitHub                                 | reviewer                       |
| Reviews                                  | 5 · review    | reviewer                     | the pull request                                         | developer                      |
| QA report and evidence                   | 5 · QA        | tester                       | a comment on the story, the `qa` branch                  | you                            |
| Bug                                      | 5 · QA        | tester                       | the board, in triaged                                    | analyst                        |
| Lessons                                  | 4–5           | analyst, developer, reviewer | `MEMORY.md`                                              | every agent, on every story    |
| Agent report (`OUTCOME`, `NEXT`, `GATE`) | every step    | every agent                  | the session                                              | you, the orchestrating skill   |

Every commit, pull request and comment an agent writes carries its agent, model and harness. A comment without them
was written by a person.
