> **Superseded** by [`2026-12-18-manual-qa-design.md`](2026-12-18-manual-qa-design.md): the tester was removed and QA is manual.

# QA tester agent — design

Date: 2026-12-11 · Status: draft, awaiting approval

## Intent

Today step 6 (QA) is entirely manual: after the `deployer` moves a story to **in testing**, the user clicks through the
TEST environment to check the change. The goal is to turn that into **a two-minute look at screenshots**: a new
`tester` agent runs agreed checks against the deployed change and posts a report with evidence. The user still decides,
and still moves the card to done.

Only web UI is tested in this version, but the agent is built so other kinds of test (API first) plug in later without
changes to its core.

## Goals

- For every `UI: yes` story that ships, a QA report appears on the story, organised by acceptance criterion. Each row
  has a verdict and a screenshot, and every screen the story changed is shown next to its approved prototype.
- The checks are agreed at grooming, before any code exists: the analyst writes them, the tester runs them.
- A failure becomes a **bug** linked to the story (and to its epic), placed in triaged so it is next in line for
  grooming. It skips the user's triage.
- A QA failure never stops a sprint.
- Adding a new kind of test means adding one runner file, one profile block, and teaching the analyst its script
  shape. Nothing else changes.

## Non-goals

- API testing (designed for, not built).
- Moving a story to done. That stays the user's.
- Building a regression suite. The tester's scripts are throwaway; committing real Playwright tests to the repo is a
  separate, later idea.
- Production testing. The deployer only deploys to TEST.
- Grading visual fidelity. The prototype-vs-live pair is evidence for the user, not a pass/fail check.

## Anti-goals (a failure even if it works)

- **The tester decides what passing means.** It may change *how* it finds an element (a selector, a wait). It never
  changes *what* is expected. If an expectation can't be checked as written, the row is reported as such, never
  quietly passed.
- **A report that takes longer than two minutes to read.** No logs inline, no prose walls. The verdict goes on the
  first line and failures come first.
- **The tester fixes code, reopens the PR, or loops the developer in by itself.** A failure becomes a bug that still
  goes through grooming, never straight to an automatic fix or to ready.

## Constraints

- The deploy target is TEST. Side effects (form submits, created data) are acceptable. A dedicated test account is
  used so its data is recognisable.
- GitHub has no API for uploading images to a comment. Screenshots are committed to a dedicated `qa` branch and
  linked from the comment (`https://github.com/<owner>/<repo>/blob/<qa-branch>/<path>?raw=true`). They render for
  anyone with repo access.
- The kit runs on several harnesses (`references/harnesses.md`), so the browser tool can't depend on one harness's
  MCP.
- Agents never hardcode board labels or ids; everything comes from `.agents/project-profile.yaml` (`WORKFLOW.md`).
- Credentials never appear in a plan, an issue, a comment or a commit. They come from environment variables named in
  the profile.

## Approaches considered

1. **One `tester` agent, plus one runner file per kind of test.** *(Chosen.)* The core is type-neutral (gate, live
   check, scripts, evidence, report, failure filing). Each script carries a `type`, and the core loads
   `kit/references/qa/<type>.md` to learn how to run it. Adding API testing later means adding `api.md`. A story
   touching UI and API still gets one report.
2. **One agent per kind (`ui-tester`, `api-tester`), with `ship` choosing between them.** Each agent would be smaller,
   but the gate, the report and the failure filing would be duplicated, and a mixed story would get two reports, which
   breaks the two-minute goal.
3. **The tester writes real Playwright tests into the repo.** This builds a lasting regression suite, but it writes
   code that then needs review, and that's a different goal from QA.

Also decided: **the analyst writes the QA scripts at grooming** (rather than the tester deriving them from the
acceptance criteria). The checks are agreed before implementation, the tester doesn't mark its own homework, and the
criteria get sharper for the developer too.

## The design

### 1. QA scripts in the plan (analyst)

The analyst adds a `## QA` section to every plan, with one entry per acceptance criterion in a fenced `yaml` block
(so it can be parsed reliably):

```yaml
- ac: AC1                       # matches the criterion's label in the story body
  type: ui                      # a runner in kit/references/qa/, or "manual"
  title: Save button appears on results
  start: /search?q=paris        # relative to qa.ui.base_url
  as: default                   # an account key from qa.ui.accounts
  steps:
    - Click "Save search"
    - Type "Paris weekend" in the name field and press Enter
  expect:
    - The sidebar lists "Paris weekend" under "Saved searches"
    - A toast reads "Search saved"
  prototype: docs/prd/007-saved-searches/prototype/sidebar.html   # optional: repo-root path, read at the merge commit
```

- `steps` and `expect` are plain language. Each `expect` must be observable: text visible, an element present or
  absent, a URL, a count. The analyst's existing rule (no implementation detail) applies.
- **Every script is order-independent and re-runnable** *(my call)*: it must not rely on the data another script
  leaves behind, or on the previous run's data. Where a precondition needs a clean state (an empty list, a first-time
  user), the script uses its own account (`as:`, a separate entry in `qa.ui.accounts`), or uses unique names, or sets
  up and tears down its own data in its steps. The analyst owns this rule. The tester reports a script that breaks it
  as *could not check*, never as a product failure.
- `prototype` is a repo-root path *(my call)*. The tester reads it at the merge commit, so the user sees the design as
  it was when the story shipped, whether it lives in a PRD's `prototype/` or in a component's standing prototype.
- A criterion that no runner can check (backend-only, timing, email) gets `type: manual` with a one-line `note`. The
  report lists it as *not checked by the agent*, so the user knows to look. This is also how an unsupported future
  type degrades: a script whose runner doesn't exist is treated as `manual`.
- Only `ui` exists as a runner for now. The analyst picks the type from the runner files present in
  `kit/references/qa/`.
- A `UI: yes` story whose plan has no `## QA` section (groomed before this change) skips the QA phase, and `ship`
  says so.

### 2. Profile keys (`qa` block)

```yaml
qa:
  branch: qa                         # evidence branch, never merged (like design.branch)
  version_url: /version              # optional: returns the deployed SHA; absent → report says "SHA not verified"
  bug_type: Bug                      # optional: GitHub issue type for a QA bug, when the org has issue types
  ui:
    base_url: https://test.example.com
    viewports: [{ name: desktop, width: 1280, height: 800 }]
    accounts:
      default: { user_env: QA_USER, password_env: QA_PASSWORD }
    login:                           # optional: run once per account, session reused across scripts
      start: /login
      steps:
        - Type ${user} in "Email"
        - Type ${password} in "Password"
        - Click "Sign in"
      expect:
        - The header shows the account menu
```

Add it to `templates/project-profile.yaml` and `kit/project-profile.schema.json`. Each runner owns its `qa.<type>`
block. A future `qa.api` block sits next to `qa.ui` and touches nothing else.

### 3. The runner contract (`kit/references/qa/<type>.md`)

Each runner file states, in the same sections:

- **Script fields**: the type-specific fields beyond `ac/type/title/expect` (for `ui`: `start`, `as`, `steps`,
  `prototype`).
- **Profile block**: the `qa.<type>` keys it reads.
- **Prerequisites**: what to check before running, and the exact install command to report when it's missing.
- **How to run**: how one script becomes an execution, and what may be adapted (locating) versus what may not
  (expectations).
- **Evidence**: the files it produces per script, and the caption shape for the report row.

`ui.md` specifics:
- **Prerequisite:** `npx playwright --version`, and a Chromium install (`npx playwright install chromium`).
- **How to run:** for each script, the tester writes a Playwright script in a scratch folder (never in the repo), logs
  in once per account with `storageState`, follows the steps, and asserts each `expect`. If a locator fails, it may
  inspect the page and retry with another locator, up to 3 times. A failed assertion is retried once to rule out
  flakiness. The retry re-runs the whole script from `start`, which is safe because scripts are re-runnable. A script
  that passes on retry is marked *flaky* in the report.
- **Evidence:** a full-page screenshot at the moment of each `expect`, per viewport. On failure it also keeps the
  Playwright trace and any console errors. For a script with `prototype`, it also renders the prototype page
  (`file://`, same viewport), so the report can show them side by side.

### 4. The `tester` agent (`kit/agents/tester.md`)

Follows the house shape of the other agents (frontmatter permissions, *Attribution*, *Story tracker*, numbered
sections, *Report*, *Stop and ask*, *Done when*).

**Argument:** `<story-id>`. **Precondition:** the story is in `tracker.statuses.in_testing`, its PR is merged, and its
plan on `design.branch` has a `## QA` section. A missing profile `qa` block is a stop-and-ask.

1. **Gate.** Resolve the story, its merged PR, its merge commit and its plan (`git show
   origin/<design.branch>:<path>`). Parse the `## QA` scripts.
2. **Live check.** If `qa.version_url` is set, poll it (about 10 tries, 30 s apart) until it returns the merge commit
   SHA, or a later commit that contains it (`git merge-base --is-ancestor`). A SHA that never arrives is
   `OUTCOME: blocked`. Without `version_url`, carry on and mark the report *SHA not verified*.
3. **Prerequisites.** For each type present, check the runner's prerequisites. If any are missing, the run is
   `blocked`, with the install command in `NOTES`.
4. **Run.** Run the scripts in plan order, grouped by type, each through its runner. A script whose type has no runner
   counts as `manual`. One script's failure doesn't stop the rest.
5. **Publish evidence.** Commit the evidence to `qa.branch` under `<story-id>/<UTC timestamp>/` (create the branch as
   an orphan the first time) and push. Each run gets a new folder, so re-runs never overwrite older evidence.
6. **Report.** Post one comment on the story (with the attribution footer):

   ```
   QA — #42 Add saved searches        FAIL · 5/6 passed · 1 manual
   Tested a1b2c3d on https://test.example.com · desktop 1280×800
   ─────────────────────────────────────────────
   ✗ AC3  Empty state shows "No saved searches"   [screenshot] [trace]
          expected: text "No saved searches" visible · got: blank list
   ✓ AC1  Save button appears on results           [screenshot]
   ✓ AC2  Saved search listed in sidebar (flaky)   [screenshot]
   …
   ○ AC6  Confirmation email sent — manual: not checked by the agent
   Prototype vs live: sidebar  [prototype] [live]
   ```

   Each row has one of four states *(my call)*: ✓ passed, ✗ failed (the product doesn't do what `expect` says),
   ? could not check (a step couldn't be performed after the locator retries, an expectation isn't observable as
   written, or the script broke the re-runnable rule), and ○ manual. Rows are ordered ✗, ?, ✓, ○, then the prototype
   pairs. The verdict is `FAIL` if any row is ✗; otherwise `INCONCLUSIVE` if any row is ?; otherwise `PASS`. A ? row is
   a script problem, not a product bug: it never files a follow-up story.
7. **On failure, file a bug.** Create **one bug per failed run** (not one per ✗ row), labelled `tracker.issue_labels.bug` (next to
   `epic` and `story`, the labels `slice` files with) and, when set, typed `qa.bug_type`. Its body:
   - links the original story and, when there is one, its epic;
   - lists each ✗ criterion with its expected and actual results and its screenshot and trace links, plus the QA
     report comment and the SHA tested;
   - copies the failing scripts' `yaml` verbatim, so grooming reuses them as the bug's QA check and the fix is
     verified by the same scenario that caught it;
   - carries the original's `UI:` flag and, when it has one, its `**PRD:**` link.

   Links:
   - **Parent:** the original's epic when it has one (so the bug counts in the epic's progress, and the analyst finds
     the PRD, the plan directory and the prototype through it). Otherwise the original story is the parent. GitHub
     allows only one parent.
   - **Dependency:** the original story is marked *blocked by* the bug (`dependencies/blocked_by`), since it can't
     move to done until the bug is fixed. `ship-sprint` checks the blockers of ready stories only, so this never stalls
     a sprint.

   Add the bug to the board in **`tracker.statuses.triaged`**: it skips the user's triage and is next in line for
   `groom`. The original stays in testing, untouched. Re-running QA on a story with an open QA bug files no second
   bug: it comments the new run on the existing one *(my call)*.

**Permissions (frontmatter):** edit only under the scratch folder and the `qa` branch worktree. `git push` only to
`qa.branch`, never forced. `gh issue comment` and `gh issue create` are allowed, plus, for the new bug only: adding it to the board and setting
its status to triaged, attaching it as a sub-issue (`issues/<parent>/sub_issues`), and adding the original's
`blocked_by` link to it. Every `gh pr *`, every board status change on the original story, and subagents are denied.

**Report** (`agent-report.md` shape, no new keys):
- Pass: `OUTCOME: done`, `STATUS: <in_testing>`, `NEXT: your QA: review the report on #<id> and move it to done`,
  `NOTES: PASS 6/6 · <comment URL>`.
- Fail: `OUTCOME: done` (the QA ran; the verdict is the finding), `NEXT: groom #<bug-id>`,
  `NOTES: FAIL 5/6 · <comment URL>`.
- Inconclusive: `OUTCOME: done`, `NEXT: fix the QA scripts of #<id> (re-groom) or check the ? rows yourself`,
  `NOTES: INCONCLUSIVE · <comment URL>`.
- Not live, prerequisites missing, or the evidence push refused: `OUTCOME: blocked`.

### 5. Orchestration

- **`story` skill:** a new mode, `qa <story-id>`, that dispatches `tester`. In `ship <story-id>`, after a deployer
  report with `STATUS: <in_testing>`, dispatch `tester` when the story is `UI: yes` and its plan has a `## QA` section.
  Otherwise end as today, naming the reason QA was skipped. `--to-review` is unchanged (it never reaches the deployer).
- **`ship-sprint`:** it dispatches the tester after each deployer finishes. A tester doesn't take a lane *(my call)*: it
  runs in the background next to the lanes. A later deploy landing on TEST mid-run is accepted: the live check accepts
  a SHA that contains the story's merge commit, and the report names the SHA actually tested. A QA failure never stops or holds the sprint: dependents of the failed story keep shipping. The sprint summary lists
  each story's QA verdict, its comment link, and any bug filed.
- **No new board status.** In testing keeps its meaning: waiting for the user's QA, which now starts from the report.

### 6. Docs and checks to update


**`kit/LIFECYCLE.md`** (what the user types and gets):
- **Diagram:** add a `QA · tester` node inside the *5 · Ship* subgraph after *Deploy* (for `UI: yes` stories), with a
  *QA report* artifact. Step 6 now reads the report. The `fails` edge goes from the tester to a *Bug (triaged)* artifact
  and into *4 · Groom*, not back to *3 · Triage*.
- **Your checkpoints:** the 6 · QA row becomes "the QA report on the story: verdict, screenshots, prototype vs live",
  answered by "move it to done; or, on FAIL, groom the bug". Add a row for `INCONCLUSIVE`: "fix the scripts (re-groom)
  or check the ? rows yourself".
- **§4 Groom:** the analyst now also writes the plan's `## QA` scripts, one per acceptance criterion (`AC1…`). Add them
  to the *You get* table, and note that a bug's grooming reuses the scripts it carries.
- **§5 Ship intro:** `ship` runs four phases for a `UI: yes` story with QA scripts, three otherwise.
- **New §5.4 QA:** *The agent does* (live check, run the scripts, push the evidence, post the report, file a bug on a
  fail) and *You get* (the QA comment on the story; the screenshots on the `qa` branch; on a fail, the bug: its type
  or label, its parent epic or story, the story blocked by it, in triaged). *Your call:* none.
- **§6 QA:** rewritten around the report. On PASS, skim it and move the card to done. On FAIL, the bug is already
  filed in triaged: `groom` it. When it ships and passes its own QA, the original is unblocked; move it to done. On
  INCONCLUSIVE, as in the checkpoints. Stories without QA scripts (`UI: no`, or groomed before this change) keep
  today's manual QA. The `MEMORY.md` pruning paragraph stays.
- **Every artifact, at a glance:** add rows for *QA scripts* (made at 4 by the analyst, in the plan on `design.branch`,
  read by the tester), *QA report and evidence* (5 · QA, tester, the story comment and the `qa` branch, read by you),
  and *Bug* (5 · QA, tester, the board in triaged, read by the analyst).
- The `ship-sprint` mention: a QA failure never stops the sprint.

**`kit/WORKFLOW.md`** (how the kit works underneath):
- **The board:** in testing becomes "merged, deployed, issue closed: waiting for your QA (with the tester's report when
  the story has QA scripts)". `triaged`'s *Who moves it* becomes "you, or `tester` (a QA bug)". `done` stays "you". Add
  a short paragraph on QA bugs: their type or label, their parent, the blocked-by link, and that they skip triage.
- **The agents:** add a `tester` row. *Role:* runs the plan's QA scripts against TEST, posts the report, files a bug on
  a fail. *May / may not:* pushes only to `qa.branch`, never forced; comments on the story; creates and links only its
  own bug; never edits the repository, never touches a PR, never moves the original story's status, never moves
  anything to done.
- **The "never dispatch yourself" sentence:** add `tester` (dispatched by the `story` skill's `qa` and `ship` modes and
  by `ship-sprint`).
- **Requirements:** Node with `npx`, Playwright and Chromium (`npx playwright install chromium`) for projects that
  enable `qa.ui`. Also the test-account environment variables named in `qa.ui.accounts`.
- Wherever `design.branch` is described as a long-lived, never-merged branch, add `qa.branch` next to it.

**Elsewhere:**
- `kit/agents/README.md`: required skills for the tester (none from superpowers). Add Playwright under requirements
  in `WORKFLOW.md#requirements`.
- `kit/agents/analyst.md`: the `## QA` section rule in §3 (Plan), and acceptance criteria labelled `AC1…` in §1 so
  scripts can reference them. When grooming a QA bug, reuse the failing scripts it carries as its `## QA` section.
  Its parent may be a story rather than an epic (only when the story has no epic), in which case the plan goes to
  `plans.dir` and the prototype comes from the bug's `**PRD:**` link or the component's standing prototype.
- `kit/scripts/check_kit.py` and `tests/`: whatever the kit's existing checks enforce for an agent file (frontmatter,
  report shape, attribution) now covers `tester.md` too. Add a check that every `kit/references/qa/*.md` has the five
  runner-contract sections.
- `CHANGELOG.md`.

## Changes after the final review

The whole-branch review changed these points. The kit's files follow them; the sections above keep the original
reasoning.

- **Playwright home:** a persistent `~/.cache/bir/qa`. The check is `npx --no-install --prefix ~/.cache/bir/qa
  playwright --version`, and the install command is `npm install --prefix ~/.cache/bir/qa @playwright/test && npx
  --prefix ~/.cache/bir/qa playwright install chromium`. A per-run scratch install wouldn't survive the run.
- **No traces on `qa.branch`:** a Playwright trace records request headers, so the test session's cookie. Only the
  files the runner's *Evidence* table names are pushed, by name: screenshots and console errors.
- **Prototype render:** the prototype's whole folder is extracted at the merge commit (`git archive`), so its shared
  styles come with it.
- **INCONCLUSIVE next step:** fix the `?` scripts in the plan's `## QA` on `design.branch`, then `qa <id>`. `groom`
  refuses a story already in testing.
- **All-manual plans:** with no script a runner can check, the run is `blocked` ("nothing to check"), with no report and
  no bug.
- **Sprint:** one tester at a time, in a QA queue next to the lanes, because testers push to `qa.branch` and write the
  board (GHB-6). The evidence push retries up to 5 times.
- **Clean-up:** the scratch folder (session cookies, scripts) and the evidence worktree are removed on every exit.
- **Optional keys:** `check_kit.py` treats `qa.*` as optional when a project's profile has no `qa` block, and
  `tracker.issue_labels.bug` as optional (default `bug`), so existing projects don't fail `bir doctor` on update.

## Left to the builder

- The exact wording and section layout of `tester.md` and `ui.md`, following the existing agents' style.
- How the tester parses the plan's `yaml` block (any tool already used by the kit).
- The scratch-folder location and the Playwright script template.
- Screenshot naming inside a run folder.
- Whether `check_kit.py` validates the `## QA` block shape in plans (nice to have).
