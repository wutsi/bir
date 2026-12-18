# Demo recording: screenshots of the manual QA scripts

**Status:** approved 2026-12-18 · **Builds on:** [`2026-12-18-manual-qa-design.md`](2026-12-18-manual-qa-design.md)

## Intent

A `presenter` agent replays a story's `manual` UI scripts in a browser and posts them as captioned screenshots: a
walkthrough that shows a person how to run each script and what the result looks like, before they run it themselves on
TEST. It is a **demo, not evidence**. The person still runs every manual check and ticks the checklist; QA stays manual,
as the manual-QA design decided.

## Goals

- `demo <story-id>` replays every `manual` entry of the plan's `## QA` whose `start` names a component of `kind: web`,
  in one or more viewports, and posts one comment with a screenshot per step, the entry's `expect` lines next to the last one and
  the approved `prototype` page beside it.
- Generic: nothing in the agent names a repository, a URL, an account or an identity provider. Targets, personas,
  authentication, viewports and storage come from the profile.
- Mobile first: the first viewport of `default_viewports` is the primary one (WEB-3), `[mobile, desktop]` by default.
- A run can be checked locally (`--dry-run`) before it is posted (`--publish`).
- Works with no storage configuration: images go to an orphan `demo` branch of the repository by default, small
  (WebP) and pruned; a separate demo repository is the option for a repository that outgrows it.

## Non-goals and anti-goals

- **Never evidence.** The presenter never ticks a checklist item, never edits the issue body, never moves the card,
  never files a bug, never says "passed". Its comment says it is not a verification.
- **Never decides what a script means.** It may change *how* it reaches an element (open a menu on mobile, wait); it
  never changes a step or an `expect`. A step it cannot follow as written is reported as *couldn't replay at step n*,
  with the last screenshot, never improvised.
- **Never blocks.** A failed demo never stops a merge, a deployment or a sprint.
- **Never runs a command the profile does not name**, and never fixes a failed setup.
- No `api:` entries (v1), no video, no regression suite.

## Differences with the removed tester

The [`tester`](2026-12-11-qa-tester-design.md) verified and reported verdicts; the presenter only shows. No verdicts,
no bug filing, no `qa` profile block, no QA phase in `ship`; the `demo` branch holds walkthroughs, not evidence. The
manual-QA design rejected a `qa` block because no agent read it; the `demo` block is read by the presenter.

## The design

### 1. Profile: the `demo` block

```yaml
components:
  - name: web
    kind: web
    test_url: ${WEB_TEST_URL}              # the component's TEST deployment
    version_url: /version                  # optional: returns the deployed commit

demo:
  targets:
    test: {}                               # url: each component's test_url
    local:                                 # v2: the story's branch, run on this machine
      url: http://localhost:5173
      before:
        - run: "make mock-backend"
          background: true
          ready: http://localhost:4000/health   # or tcp:4000; polled until 2xx
          timeout: 60
        - run: "make web-dev"
          background: true
          ready: http://localhost:5173
        - run: "make seed-demo RUN={run}"   # one-shot: must exit 0
      after:
        - run: "make mock-backend-reset"
  default_target: test
  origins: [https://api.example.com]       # other origins the app loads from: the browser reaches no others
  personas:
    guest:
      description: a visitor who is not signed in
      auth: { type: none }
    admin:
      description: an admin of tenant 1
      auth:
        type: form
        component: web
        login: /login
        username: ${DEMO_ADMIN_USER}
        password: ${DEMO_ADMIN_PASSWORD}
      targets:                             # optional: a per-target auth override
        local: { type: none }
    employee:
      description: an employee signed in through SSO
      auth:
        type: command
        run: "make demo-login PERSONA=employee OUT={state}"
      fresh: "make demo-signup OUT={state}"   # optional: a new user per entry and viewport
  viewports:
    mobile:  { device: "iPhone 13", scale: 2 }
    desktop: { width: 1440, height: 900 }
    tablet:  { device: "iPad (gen 7)", scale: 2 }
  default_viewports: [mobile, desktop]     # the first one is the primary
  mask: ["[data-sensitive]"]
  image: { format: webp, quality: 75, max_per_run: 40 }   # format: webp | jpeg
  storage:                                 # optional; the default is { type: branch, branch: demo }
    type: branch                           # branch | repo
    branch: demo                           # an orphan branch of this repository, never merged
    # type: repo
    # repo: <owner>/<repo>-demos           # a separate repository, same access as this one
  retention:
    after_done_days: 30                    # one run per story and target is kept, always
```

- Placeholders, as in `verify`: `{story}`, `{branch}`, `{run}`, `{viewport}`, `{state}` (the browser session file a
  `command` writes and the script loads).
- Credentials only ever come from `${NAME}` variables. They are never printed, commented or committed; a session file
  stays in the scratch run folder and is never published.
- `bir doctor` reports an unset `demo.*` variable, and run folders not ignored or a clone still fetching the `demo`
  branch (`bir init` fixes both). The presenter stops and asks on a persona without `auth` or a missing `test_url`.

### 2. Authentication

| `type` | How | For |
|---|---|---|
| `none` | nothing | public pages, mocked auth |
| `form` | the agent fills the login page from the variables | a plain login page (not MFA or captcha) |
| `token` | a cookie or header from a variable | apps with a test-token endpoint |
| `command` | a repository script writes a Playwright `storageState` to `{state}` | SSO, OAuth, MFA, anything else |

Each entry, in each viewport, is its own browser session: a fresh login, and a new user when the persona has `fresh`.

### 3. Analyst

- When the profile has `demo.personas`, a `manual` entry's `as` is a persona key; the analyst picks from the list.
  Older plans keep free text: the presenter matches it against each persona's `description`, and asks on no match.
- A persona is a **role**, not an account. Its credentials in the profile are the presenter's own demo accounts; the
  person runs the script with their own account of that role, from the story or `AGENTS.md` as today. The two never
  share an account, so a demo never uses up a script's precondition; a role whose precondition is a new user needs
  `fresh`.
- A `manual` entry may carry `viewports:` when the criterion is about one device ("on mobile the filters collapse").

Nothing else in grooming changes.

### 4. The `presenter` agent (`kit/agents/presenter.md`)

The house shape (permissions, *Attribution*, numbered sections, *Report*, *Stop and ask*, *Done when*).

**May:** read the story, plan and profile; run the profile's `before`/`after` and persona commands; drive the browser
through `playwright-cli` and `demo.py`; push to the demo storage; post one comment. **Never:** edit the issue body, move the card, file
an issue, edit code, push anywhere but the demo storage. On OpenCode the frontmatter enforces the edit paths and
commands; on Claude Code they hold as instructions (`harnesses.md`, *What holds where*).

1. **Gate.** Resolve the story, its plan (`origin/<design.branch>`), the target and the viewports. `test`: TEST holds
   the change only once it is deployed, so the story must be in `in_testing` (a dry run on an earlier status warns that
   TEST runs the code without the change, and points to `--target local`); a story in `done` is refused. The deployed
   commit comes from the component's `version_url`, else the comment says *commit not verified*. `local`: the story has
   an open PR; check out its head in a worktree, but read the profile (and so every command it runs) from the default
   branch, never from the PR: a PR cannot change what the presenter runs. Prototype pages are read at the same ref as the code (the merge commit,
   or the PR head). No `manual` entry starting on a component of kind `web` → *nothing to demo*, stop.
2. **Set up.** Run `before` in order; one-shot steps must exit 0, background steps must answer `ready` within
   `timeout`. A failure stops the run with the step's last log lines.
3. **Replay.** For each entry, for each viewport, primary first: a new browser session, logged in as the persona (a
   `fresh` persona makes a new user for each entry and viewport), open `start`, follow `steps`, screenshot when the
   screen changes and at the end. A step it cannot follow is *couldn't replay at step n*; the rest continue. The browser
   stays on the target's origins (each component's URL, and the login origins the persona's `auth` names): a step that
   leads elsewhere is *couldn't replay*, and a credential is typed only on its persona's login page.
4. **Tear down.** `after` and stop every background process — always, also on failure or interruption.
5. **Write the run** to `.bir/demos/<story>/<run>/`: the images, `comment.md`, `index.html` (the contact sheet), `logs/`.
6. **Publish** (not with `--dry-run`): push the images to the demo storage under `<story>/<run>/` (creating the
   orphan `demo` branch on first use), replacing the story's older run (one run per story and target), and post `comment.md` — on the story for `test`, on the PR for `local`. The presenter's earlier demo
   comment on the same issue or PR, whose images the new run replaced, is edited to one line linking the new one.

**Report:** `OUTCOME: done | partial | blocked`, the comment URL or the `index.html` path, replay failures in `NOTES`,
`NEXT: none`.

### 5. The comment

```markdown
## Demo — #123 Saved searches
test · https://test.example.com @ `abc1234` · mobile, desktop
> A walkthrough, not a verification: run each script yourself and tick the checklist.
> Images are kept 30 days after the story is done.

### AC2 — Save button appears on results · as admin
| Step | mobile | desktop |
|---|---|---|
| 1. Click "Save search" | <img src="…/AC2-1-mobile.webp" width="220"> | <img src="…/AC2-1-desktop.webp" width="360"> |
| **Expect:** toast "Search saved" | … | … |
| Prototype | <img src="…/AC2-prototype-mobile.webp" width="220"> | |

### AC4 — Couldn't replay on mobile at step 2 ("hover the card"): see the last screenshot
```

The primary viewport is the first column, is compared with the prototype, and leads any replay failure. The target, the
deployed commit (TEST) or branch and head (local), and whether the backend is mocked are always in the header.

### 6. The browser and `kit/scripts/demo.py`

The browser is [`playwright-cli`](https://github.com/microsoft/playwright-cli), which `bir skills` already installs
for the designer: harness-neutral, one named session per entry and viewport. The presenter drives it (snapshot, click,
fill); `demo.py` does the mechanical rest:

- `open`: the session's config — isolated, a device preset or a size, **an allowlist of origins** (the components'
  URLs, `demo.origins`, the login origin: the browser reaches no other, which also blocks a step sending it elsewhere),
  a `storageState`, cookies or headers read from the environment — and a secrets file: a field filled with a
  variable's *name* gets its value, hidden in every output, so the agent never sees a credential.
- `shot`: a Playwright screenshot with the masks, re-encoded to WebP or JPEG and resized to the viewport's `scale` by
  the browser's own canvas: no image library.
- `prototype`: the approved prototype page at the story's commit, served on localhost for the same viewport
  (Playwright refuses `file:` URLs).
- `close` (sessions closed, secrets and session files deleted), `render` (`comment.md`, `index.html`), `publish`,
  `list` and `prune` (the storage, built in a scratch repository: never a checkout, never the user's clone).
- v2's `before`/`after` lifecycle and readiness polling land here too.

### 7. Storage and retention

- **Default, no configuration: an orphan `demo` branch** of the repository, never merged, created on first publish.
  Images render inline for anyone with access to the repository (`blob/demo/<path>?raw=true`).
- **The cost of the default:** a plain `git clone` fetches every branch, so the `demo` branch's history reaches every
  clone. Kept small by the limits below and by pruning, which rewrites the branch: `demo prune` replaces it with one
  commit holding what is kept and force-pushes **the `demo` branch only** (a ruleset must allow it; GitHub frees the
  dropped objects at its own pace). `bir init` adds a negative fetch refspec, `^refs/heads/demo`, so this clone's
  agent worktrees never fetch it (#8).
- **Option: a separate repository** (`type: repo`), created by the user with the same access as the code repository,
  for a repository whose demos outgrow a branch: their growth never reaches the code repository at all.
- Images: WebP, quality 75, mobile at scale 2, a screenshot only when the screen changes, at most `max_per_run`: about
  2 MB a run.
- `demo prune`: keeps the latest run per story and target, removes the runs (`test` and `local`) of stories done more
  than `after_done_days` ago. A
  broken image on an old demo is expected; the checklist and the bugs are the record.
- Later, not v1: `type: command` (a script uploads a file and prints its URL: an object store) and release assets once
  their inline rendering in a private repository is checked. A URL behind a login renders as a link.

### 8. The `story` skill

Two new modes, both dispatching the `presenter` like the other modes:

- `demo <story-id> [--target test|local] [--viewport <name>…] [--dry-run | --publish]`. `--publish` posts the last dry
  run as it is, without replaying, and refuses (asking for a new run) when what it ran against has moved: the deployed
  commit for `test`, the PR head for `local`.
- `demo prune`: the retention of §7, for the whole repository. The only mode that force-pushes, and only the `demo`
  branch.

### 9. Install, docs, checks

- No new install: `playwright-cli` and its Chromium come with `bir skills`, for the designer.
- `bir init` adds `.bir/demos/` to the repository's `.gitignore` and the negative fetch refspec.
- `WORKFLOW.md`: a `presenter` row in the agents table, with its limits. `LIFECYCLE.md` step 6: ask for a demo first if
  you want a walkthrough. `harnesses.md`: the browser dependency. Profile schema and template.
- `check_kit.py`: the presenter never edits an issue body or the board, its `NEXT` is `none`, it pushes only to the
  demo storage, and force-pushes only the `demo` branch.
- Changelog: a minor, non-breaking entry.

## Rollout

- **v1 — on demand, TEST (built).** `--target local` reports *not built yet*. `demo <id>` with `--dry-run`/`--publish`, personas and auth, viewports, the `demo` branch and
  the demo repository option, `demo prune`. `ship` and `ship-sprint` unchanged.
- **v2 — the `local` target.** `before`/`after`, the mocked backend, the comment on the PR.
- **v3 — opt-in automatic runs**, `demo.auto: [after_review, after_deploy]`. After deploy in a sprint, the next merge
  redeploys TEST: the comment states the commit it ran against rather than holding the merge queue. After review, local
  demos share ports: `ship-sprint` holds a `demo.local` lock (`locks`). A failed demo goes in `NOTES`, never in a gate.

## Decisions (2026-12-18)

- A demo, not evidence; QA stays manual and the checklist is the person's.
- Screenshots per step, not video.
- Mobile is the primary viewport by default; a repository reorders `default_viewports`.
- Credentials from environment variables only; `command` is the generic authentication.
- Images on an orphan `demo` branch by default, so demos work with no storage configuration; a separate repository
  is the option. WebP, latest run per story, pruned after done.
- *My call, to confirm:* a `local` demo is posted on the PR, a `test` demo on the story.

## Process review with the demo integrated (2026-12-18)

Gaps and contradictions found by walking groom → ship → QA → done with the presenter in it, and how each is closed.
The fixes to the presenter's own steps (§4) are already above.

| # | Gap or contradiction | Resolution |
|---|---|---|
| 1 | A `test` demo before deployment shows TEST without the change, and still looks like a demo of it. | `test` needs `in_testing`; a dry run earlier warns and points to `local` (§4.1). |
| 2 | The comment states the deployed commit, but nothing gives it since `qa.version_url` went with the tester. | Optional `components[].version_url`; without it the header says *commit not verified*. |
| 3 | The demo and the person share TEST data and accounts: a demo run can use up a precondition ("a first-time user") before the person's check. | A persona is a role: its profile credentials are demo-only accounts, and the person uses their own account of that role (§3); a new-user precondition needs `fresh`. `bir doctor` cannot check this, so `LIFECYCLE` step 6 and the profile template say it. |
| 4 | A `local` demo comment on the PR is read by the developer (it reads PR comments when it fixes a review) and the reviewer, and *couldn't replay* reads like a finding. | The developer and the reviewer ignore a comment whose footer names the `presenter`: it is not a review finding, never costs a round, never gates. |
| 5 | Republishing replaces a story's run (one per story and target), which breaks the images of the earlier comment. | The earlier comment is edited to a link to the new one (§4.6). |
| 6 | *Couldn't replay* has no route: a script defect or a product bug. | The person decides, on LIFECYCLE step 6's existing routes: a script that cannot be followed → `revise <id>`; a product that does not do it → file the bug. The presenter never decides which. |
| 7 | `demo prune` keys on "done", but the deployer closes the issue at `in_testing`. | "Done" is the board's `tracker.statuses.done`, read through `gh-board.sh` within the GitHub API budget, never the issue state. |
| 8 | Skipping `demo` in fetches: a plain `fetch` refspec list would also stop new story branches, and `bir init` only configures the clone it runs in. | A negative refspec, `^refs/heads/demo` (git 2.29+), added by `bir init` (run it again on an existing clone; `bir doctor` reports a clone without it); teammates' and CI clones are theirs to configure. `demo.py` fetches the branch into a scratch repository when it publishes. |
| 9 | A ruleset that blocks force-pushes on every branch makes `demo prune` fail. | Prune stops on the refused push and reports the rule to change, never pushes elsewhere (`bir doctor` does not read rulesets: it works offline). An existing `demo` branch whose tip lacks the presenter's `AI-Agent: presenter` trailer is someone else's: `demo.py` refuses to publish to or prune it. |
| 10 | Plan text is untrusted: a step could send the browser elsewhere and type a credential there. | The browser's origin allowlist (§6) holds it to the target's origins, enforced by Playwright; the agent types a credential only as a variable name, which `playwright-cli` fills, so it never sees one to leak; the *Untrusted content* paragraph applies. |
| 11 | `start` names a component (`web: /orders/new`), not a kind: a web component may be named `app` or `site`. | The presenter replays an entry whose `start` names a component of `kind: web`, whatever its name. |
| 12 | The profile schema and template have no `demo` block, no `components[].test_url`/`version_url`, and `agent_models` has no `presenter`; OpenCode's `opencode.jsonc` neither. | Added to the schema, the template (`demo` commented out), `agent_models.claude.presenter` (`sonnet`) and the OpenCode agent config `bir install` writes. |
| 13 | `WORKFLOW.md`'s agents table, *How the limits hold*, `kit/agents/README.md`, `kit/skills/README.md` and `LIFECYCLE`'s *Every artifact* table do not know the presenter or the `demo` branch. | Each gets its row: the presenter's limits (§4), and a *Demo* artifact made at step 6 (or 5.2 for `local`), on the `demo` branch, read by you. |
| 14 | `story`'s `qa <id>` is retired and reports the QA left to the user; `demo <id>` could be read as its comeback. | `qa <id>` stays retired and also names `demo <id>` as the walkthrough; the story skill's description adds `demo <story-id>`, "demo story", "record demo". |
| 15 | v3 `after_deploy` in a sprint: the next merge may redeploy TEST while a demo runs. | The comment states the commit it ran against (#2); a commit that changes during the run is reported in the header. The merge queue is never held. |
| 16 | `check_kit.py` holds the agent lists (`RETIRED_AGENTS`, the checklist writers): the presenter must not become a checklist writer by accident. | A check that the presenter's source never writes the issue body (`gh issue edit`), never moves the card, and pushes only to the demo storage. |
| 17 | `local` runs the PR head's code, and the profile on that head could change the `before` commands. | The profile is read from the default branch (§4.1). |
| 18 | `--publish` of an old dry run would post screenshots of a commit that is no longer deployed or reviewed. | It refuses when the commit or head moved (§8). |
| 19 | Nothing ran `demo prune`, and it is the only force-push. | A `demo prune` mode of `story`; v3 may schedule it. |

## Left to the builder

The agent's wording, the contact sheet's layout,
the image-per-comment split when a run exceeds what one comment can hold.
