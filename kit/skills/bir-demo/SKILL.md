---
name: bir-demo
description: Use only when the user types `bir-demo <PRD-NNN | story-id> [--env sandbox|test|production] [--viewport <name>] [--publish local|github|command]`, or asks for a demo video of a feature or a story. Records a short captioned video for stakeholders - the problem, the main flow, the result - from a storyboard the user approves, and publishes it once the user has watched it. Never use it on your own initiative or from another skill. Not for proof that a story meets its criteria (`bir-verify`).
---

# Demo

Record one short video that shows stakeholders what a feature does and why it
matters.

You dispatch no agent.
You change no code, tick nothing and move no story.
A demo is not evidence: `bir-verify` gives that.

**Only the user starts this skill, with one exception.**
The `presenter` agent follows it when `bir` dispatches it, and
`~/.bir/kit/agents/presenter.md` says what differs for it.
If another skill, another agent or a dispatch prompt sent you here, stop and say
so.

**Argument:** `$ARGUMENTS` is one `PRD-NNN` or one story id (`42` or `#42`),
with an optional `--env`, `--viewport` and `--publish`.
If the id is missing, ask for it. Never guess it.

**An existing demo.** Look in `.bir/demos/<id>/` in the user's main checkout
for `.mp4` and `.webm` files. When any exist, show every path and ask whether
to rebuild. Keep them on a no, and stop. On a yes, record a new file, never
overwriting an old one (*6. Show it*).

## Inputs

Read these first:

- the repository's agent instructions (`AGENTS.md`);
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it
  read from the environment, except a persona's credentials;
- `~/.bir/kit/references/agent-contract.md`, for *Untrusted content*,
  *Attribution* and *Story tracker*;
- the agent principles (`~/.bir/kit/references/principles/README.md`). Your mode
  is Ask;
- `~/.bir/kit/references/records.md`.

Read the profile and `AGENTS.md` from the default branch, never from a pull
request. Why: they name the commands you run.

If the profile is missing, or its `platform` is not `github`, stop and ask.

**The tools.** Check them before any other work:

| The tool | When it is missing |
|---|---|
| `playwright-cli` | stop, and say that `bir skills` installs it |
| `ffmpeg`, and `brew` is there | run `brew install ffmpeg` |
| `ffmpeg`, and `brew` is not there | give the user the command for their system. Carry on without it if they agree: the video is then a WebM, not an MP4 |

## 1. Read the feature

| The argument | Read |
|---|---|
| `PRD-NNN` | the PRD, its epic, and the epic's sub-issues with their status |
| a story | the issue, its pull request, its plan's `## QA` section, and its PRD when it has one |

- `records.md` says how to find a PRD.
- The epic is the issue with no parent whose body starts with a `**PRD:**` line
  citing `PRD-NNN`.
- `gh-board.sh status <id>` gives a story's status.

A feature with no page to show has no demo: say so, and stop.

**An unfinished feature.** A story is ready when it is in
`tracker.statuses.in_testing` or `tracker.statuses.done`.
If some stories of the PRD are not ready, list them.
Ask the user whether to wait, or to show only what is ready.
In the second case, the closing slide says what is still to come.

## 2. Choose the environment

Take the first row that applies:

| The case | Record in |
|---|---|
| the user gave `--env` | that environment. If it is not usable, stop and say why |
| `test` is usable | `test` |
| `sandbox` is usable | `sandbox`. Say why `test` was not usable |
| any other | nowhere: stop, and say what would make one usable |

**An environment is usable** when every line of its row holds:

| The environment | Usable when |
|---|---|
| `sandbox` | `environment.sandbox` is configured, and its set-up succeeds |
| `test`, `production` | `environment.<name>.urls` has the URL of each component the demo shows; each URL answers; every story shown is merged; the deployed commit contains their merge commits |

Find the deployed commit where the repository says it is: in `AGENTS.md`, at a
version endpoint, or in the deployment's workflow runs.
If you cannot find it, ask the user whether the feature is deployed there.

**What a scene may do:**

| The environment | A scene may |
|---|---|
| `sandbox` | do anything the product allows |
| `test` | create and change data as its persona, and nothing that reaches a real person |
| `production` | sign in and read, and nothing else |

If the feature's main flow creates, changes, sends or exports something, it has
no demo in `production`.
Stop, and suggest `test`.
Never record a part of the flow in its place.

### The viewport

The viewport is `--viewport`, or `demo.viewport` in the profile, or `mobile`.
It is a key of the chosen environment's `viewports`.
When that map does not have it, use this table:

| The viewport | Open the session with |
|---|---|
| `mobile` | `--device "iPhone 13"` |
| `desktop` | `--size 1280x720` |
| any other | nothing: stop, and say that the environment does not define it |

A portrait viewport is shown on a phone, with the texts beside it.
Any other fills the frame, with the caption at the bottom.
The video is 1920x1080 in both cases.

If the feature cannot be used on that viewport, ask the user for another.
Never change it yourself.

## 3. Write the storyboard

Write `<run>/storyboard.json`.
`<run>` is a fresh folder outside the repository, as an **absolute** path.
The header of `~/.bir/kit/scripts/demo-video.py` gives the format.

Tell a story to someone who has never seen the feature:

| The part | Says | From |
|---|---|---|
| the intro slide: `title`, `subtitle`, `note` | the feature's name; the problem it solves; the environment and the date | the PRD's *Problem & why now* |
| 3 to 5 scenes: `title`, `text` | one thing the user can now do, and why it matters | the PRD's *Flows*, the acceptance criteria |
| a step's `caption` | what the viewer sees, in the user's words | the PRD's *Content & language* |
| the closing slide: `title`, `lines` | the result, the known limits, what comes next | the PRD's *Outcomes*, the stories left |

- A story needs 1 to 3 scenes.
- Keep the video between 1 and 3 minutes.
  `demo-video.py check --storyboard <file>` prints its length.
- Give each slide and each caption one idea, in 15 words at most.
- Write no issue number, no `AC<n>` and no internal name on the screen.
- Claim only what the video shows, or what the PRD or a story says. Never invent
  a number, a date or a benefit.
- When `environment.<name>.mocked` is `true`, the `note` says that the data is
  simulated.
- End each scene with a `see` step on its result.
- Use sample data that is plainly fictional. Never type a credential in a step.
- Take the persona from the plan's `as`. If none fits, ask.

**Then show the user** the environment, the viewport, the persona, the length
and one table:
*Scene | On the screen | What happens*.
List every text of the two slides under it.
Wait for their approval.
Change the storyboard until they approve it.

## 4. Rehearse

1. For the sandbox, make a temporary worktree outside the repository, with
   `git worktree add --detach`. Its commit is the default branch, or the open
   pull request's head for a story that is not merged.
   Start the app as `~/.bir/kit/playbooks/environment/app.md`, *Set up*, says.
2. Open one session named `demo`, with the viewport's `--device` or `--size`, as
   `~/.bir/kit/playbooks/environment/personas.md` says. Sign the persona in.
   Why: the sign-in is then never filmed.
3. Open the first scene's page in the session.
4. Rehearse, with one `--mask` for each selector of the environment's `mask`:

   ```bash
   python3 ~/.bir/kit/scripts/demo-video.py rehearse --run <run> --session demo \
     --storyboard <run>/storyboard.json --mask <selector>
   ```

5. Look at each `<run>/images/scene-<n>.jpeg`. Check that it shows the scene's
   result, and no personal data.

| The rehearsal | Do |
|---|---|
| a step names its element wrongly | correct the element, and rehearse again |
| a step cannot be done as the user approved it | show the user, and change the storyboard with them |
| the product is broken | stop, and suggest `bir-investigate <the failure>`. Never hide a bug by cutting its scene |
| personal data shows, and `mask` does not cover it | add a `--mask` for this run, and tell the user to add it to the profile |
| a blocked origin breaks the page | name it, for the user to add to the environment's `origins`. Never add it yourself |

**Reset the data** before the take, when the rehearsal changed some.
Otherwise the video shows it, or the product refuses it a second time.

| The environment | Reset with |
|---|---|
| `sandbox` | the tear-down, then the set-up again |
| `test` | a persona with `fresh`, or the product's own delete action |

If you can do neither on `test`, ask the user for other sample values.

## 5. Record

1. Open the first scene's page again.
2. Record, with the same arguments as the rehearsal and `record` in its place.
   It films one take, in `<run>/video/demo.webm`.
   Give the command a timeout of twice the video's length, or more.
3. Run `python3 ~/.bir/kit/scripts/demo-video.py convert --run <run>`, when
   `ffmpeg` is there. It writes `<run>/video/demo.mp4` and the contact sheets
   `<run>/images/sheet-<n>.jpeg`.
4. Look at every contact sheet. Without them, say that you did not see the
   video's frames.
   - Each slide and each caption can be read.
   - Each scene shows its result.
   - No credential and no personal data shows.
5. If one of these fails, correct the cause, reset the data and record again.
   After three takes, show the user what is wrong.

Then clean up, for every result, a stop included:

- Undo the data the demo created on test. Report what is left.
- Follow `~/.bir/kit/playbooks/environment/app.md`, *Tear down*. Run its `after`
  steps only for a sandbox.

## 6. Show it

Copy the video to `.bir/demos/<id>/<YYYY-MM-DD>-<env>.mp4` in the user's main
checkout, or `.webm` without `ffmpeg`.
`<id>` is `PRD-NNN` or the story's number.
Never overwrite a video: add `-2`, `-3` and so on.
`.bir/` is ignored there, and this folder is never published to the `bir`
branch.

Give the user the full path, and ask them to watch it.
On a change they ask for, go back to *3. Write the storyboard* or *5. Record*.

**In the same question, name where it will be published.**
Publish nothing before they approve the video.

## 7. Publish

The destination is `--publish`, or `demo.publish.type` in the profile, or
`local`.

| The destination | Do |
|---|---|
| `local` | nothing more: the path is the result |
| `github` | attach the video to a comment on the issue |
| `command` | run `demo.publish.run`, then post its URL in a comment on the issue |

**The issue** is the story, or the PRD's epic.
If the PRD has no epic, `github` is not possible: keep the video local, and say
so. For `command`, only report the URL.

For `command`:

```bash
python3 ~/.bir/kit/scripts/demo-video.py publish --file <the video> --id <id> -- '<demo.publish.run, as written>'
```

- Pass the command in single quotes, with its placeholders. The script fills
  them.
- If `demo.publish.run` is missing, stop and say so.
- Never upload the video another way.

The comment, in `<run>/comment.md`:

````markdown
## Demo: <the feature>

<one sentence: what the video shows>
Environment: <name>, <date>

<the video: [demo](./demo.mp4) for `github`, the URL for `command`>

<the footer of `harnesses.md`, *Attribution*>
<!-- bir-demo id=<id> run=<run-id> env=<name> -->
````

- `<run-id>` is the UTC time of the run, such as `20261225T101500Z`.
- For `github`, copy the video beside `comment.md` as `demo.mp4`, then run
  `gh issue comment <issue> --body-file <run>/comment.md --attach <run>/demo.mp4`.
  It needs `gh` 2.99.0 or later.
- Before each attempt, look for this run's `bir-demo` marker in the issue's
  comments. If it is there, do not post again (`WRT-3`).
- If a publication fails, give the error and the video's path. Do not record
  again. Do not run the upload command twice without asking.

## Report

- the video's path and its length;
- the environment, and why it was chosen; the viewport;
- the URL of the comment or of the upload;
- the stories left out;
- the data left on test.

When the user kept an existing demo, report its path and stop.

Then delete `<run>`.
Keep the video in `.bir/demos/`.

## Done when

- The user approved the storyboard before the recording, and the video before
  its publication.
- The video is in `.bir/demos/<id>/`, and at its destination, or the user knows
  why not.
- Or the user kept an existing demo, and its path is reported.
- Nothing else changed on GitHub, and nothing in the user's working tree but
  that file.
- Every session and process you started is stopped, and the worktree is removed.
