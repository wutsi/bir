# The repository skills

Fourteen skills ship with this repository. These are the words a user types:

| Say | Skill | Runs |
| --- | --- | --- |
| `bir-prd <feature>` | [`bir-prd`](bir-prd/SKILL.md) | the steps of the [`bir`](../agents/bir.md) agent: the `product`, then the `designer` for a UI feature |
| `bir-slice PRD-NNN` | [`bir-slice`](bir-slice/SKILL.md) | its own procedure |
| `bir-investigate <symptom or issue-id> [--dry-run]` | [`bir-investigate`](bir-investigate/SKILL.md) | the steps of the [`bir`](../agents/bir.md) agent: the `investigator` finds a bug's root cause and files it as a story |
| `bir-prototype <PRD-NNN or story-id>` | [`bir-prototype`](bir-prototype/SKILL.md) | its own procedure: a static prototype, approved and published |
| `bir-groom <story-id>` | [`bir-groom`](bir-groom/SKILL.md) | the steps of the [`bir`](../agents/bir.md) agent: the `analyst`, and the `designer` when the story needs a prototype |
| `revise <story-id>` | [`bir-story`](bir-story/SKILL.md#revise-story-id-defect) | its `revise` mode: the analyst changes a groomed story's plan |
| `bir-implement <story-id>` | [`bir-implement`](bir-implement/SKILL.md) | `bir-story`'s `implement` mode: the `developer` builds a story, or fixes its review |
| `bir-review <pr-number>` | [`bir-review`](bir-review/SKILL.md) | `bir-story`'s `review` mode: the `reviewer` |
| `bir-deploy <pr-number>` | [`bir-deploy`](bir-deploy/SKILL.md) | `bir-story`'s `merge` mode: the `deployer` |
| `bir-ship <story-id>` | [`bir-ship`](bir-ship/SKILL.md) | the steps of the [`bir`](../agents/bir.md) agent: the `developer`, the `reviewer`, the `deployer` and the `tester` |
| `bir-verify <story-id> [--env <name>] [--dry-run]` | [`bir-verify`](bir-verify/SKILL.md) | its own procedure: a verdict and its evidence for each acceptance criterion, as a comment on the story |
| `bir-demo <PRD-NNN or story-id> [--env <name>] [--viewport <name>] [--publish <where>]` | [`bir-demo`](bir-demo/SKILL.md) | `bir` dispatches `presenter`; its own procedure: a short captioned video for stakeholders, published once you approved it |
| `bir-retro [<sprint-id>]` | [`bir-retro`](bir-retro/SKILL.md) | its own procedure: the retro of a finished sprint |
| `bir-align [<file>…]` | [`bir-align`](bir-align/SKILL.md) | the steps of the [`bir`](../agents/bir.md) agent: the `product`, the `designer` and the `developer` align their documents with the code |

`revise` is a mode of `bir-story`.

No skill ships a sprint: ask the [`bir`](../agents/bir.md) agent, on OpenCode.
Its steps are in [`ship-sprint/steps.md`](../playbooks/ship-sprint/steps.md).

`bir-ship` owns no procedure.
It reads the file it names and follows it.

The agents need rendering, and the skills do not.
`tools/bir.py install` links each skill into the harness's user skills
directory, so an edit here is live at once.

| Skill | When to invoke it | Dispatches |
| --- | --- | --- |
| [`bir-story`](bir-story/SKILL.md) | grooming, implementing, reviewing, merging or shipping **one** story | `analyst`, `developer`, `reviewer`, `deployer`, `tester`, and `designer` when the analyst hands off |
| [`bir-prd`](bir-prd/SKILL.md) | writing a **feature's** product requirements document before design and planning | `product`, then `designer` for a UI feature |
| [`bir-groom`](bir-groom/SKILL.md) | getting **one story** ready to build | `analyst`, and `designer` when it hands off |
| [`bir-implement`](bir-implement/SKILL.md) | building **one groomed story**, or fixing the review of its pull request | `developer` |
| [`bir-review`](bir-review/SKILL.md) | reviewing **one story's pull request** | `reviewer` |
| [`bir-deploy`](bir-deploy/SKILL.md) | merging and deploying **one approved pull request** | `deployer` |
| [`bir-retro`](bir-retro/SKILL.md) | after a sprint the `bir` agent ran, to learn from it | no agent |
| [`bir-slice`](bir-slice/SKILL.md) | turning **one PRD** into an epic and its stories, all in Backlog | no agent |
| [`bir-investigate`](bir-investigate/SKILL.md) | understanding **one bug** before anyone fixes it | `investigator` |
| [`bir-prototype`](bir-prototype/SKILL.md) | seeing and approving the UI of **one PRD or story** before its plan | no agent |
| [`bir-verify`](bir-verify/SKILL.md) | proving that **one** story or bug fix meets its acceptance criteria | no agent |
| [`bir-demo`](bir-demo/SKILL.md) | showing stakeholders **one feature or story** that works | `presenter`, when `bir` dispatches it |
| [`bir-align`](bir-align/SKILL.md) | the **project documents** may no longer match the code | `product`, `designer` and `developer`, each for its own files |

What each one does:

- **`bir-story`**
  - It validates the argument, and dispatches one agent per mode.
  - It relays the agent's gates, and follows its `NEXT`.
- **A sprint**, which the `bir` agent ships with no skill
  - `sprint.py` computes the queue, fills the lanes under the resource locks,
    and says which agent to dispatch next. `bir` does what it prints.
  - Each story starts where `ship-state.py` says it stands.
  - It merges the approved PRs one at a time, through the deployer.
  - It has each deployed story verified, one at a time, through the tester.
  - It leaves the rest of the QA to the user, and records progress.
  - Once `run.end` is logged, the `investigator` writes the sprint's
    retro with `bir-retro`.
  - Background subagents run its lanes in parallel. Without them it runs one
    lane.
- **`bir-prd`**
  - The `product` agent reads the profile, `PRODUCT.md`, `DESIGN.md` and
    `GLOSSARY.md`.
  - It interviews with `brainstorming`, then `grilling`.
  - It creates the `PRD-NNN` folder (README, prototype, images) and its index
    row.
  - It stops at the user's approval.
  - For a UI feature, the session then has the `designer` build the prototype.
  - The `product` publishes both once the user approved them.
- **`bir-groom`**
  - The `analyst` enriches the story and writes its acceptance criteria.
  - It hands off when the story needs a prototype. The session has the
    `designer` build it, and gets the user's approval.
  - The `analyst` then writes the plan, publishes it and moves the story to
    Ready.
  - It asks the user about each term the glossary lacks, and logs it for the
    next alignment.
- **`bir-implement`**
  - The `developer` codes the plan with tests, on the story's branch, and opens
    the pull request.
  - On a pull request with findings, it fixes or answers each one instead.
- **`bir-review`**
  - The `reviewer` approves the head, or posts every blocking finding.
  - It changes no file.
- **`bir-deploy`**
  - The `deployer` merges an approved head and waits for its deployment.
  - On a red deployment it rolls back, reverts the merge and asks for an
    investigation.
  - It closes the story and moves it to testing.
- **`bir-retro`**
  - It counts where the time went from the events log (`sprint-retro.py`).
  - It says what the sprint cost, per story and per agent.
  - It compares the sprint with the past 7 finished sprints and gives 1 to 3
    trend findings.
  - It follows the outliers and the agents' reported friction into the PRs,
    plans and gates.
  - It writes `retro.md`, with proposals and 3 to 5 recommendations.
  - It publishes `retro.md` beside the sprint, and changes nothing else.
- **`bir-slice`**
  - It reads the PRD as a slicing brief. It loads no skill.
  - It cuts the PRD into vertical slices, each sized for one `writing-plans`
    session.
  - It stops at the user's approval.
  - It files the epic and its sub-issues, and links the PRD.
- **`bir-investigate`**
  - It reproduces the bug and proves its root cause with
    `systematic-debugging`, and stops before the fix.
  - It starts in the environment where the bug was reported, and falls back to
    the sandbox.
  - It files the bug in Triaged, or updates the existing issue.
  - It publishes the findings to `.bir/stories/<id>/investigation.md` and the
    evidence to `.bir/stories/<id>/evidences/`, on the `bir` branch.
  - It files nothing without a root cause.
  - With `--dry-run`, it prints the bug and writes nothing to GitHub.
- **`bir-prototype`**
  - It builds static pages from the design system and today's screens, and
    critiques real renders at three widths.
  - It stops at the user's approval.
  - It publishes the prototype on the `bir` branch, and links it from the story
    or the PRD index. `bir-groom` then reuses it.
  - It writes no plan, criteria or production code, and moves no story.
- **`bir-verify`**
  - It gives each criterion `PASS`, `FAIL` or `NOT VERIFIED`, with evidence from
    its own run.
  - It checks a bug where the bug was found, when the fix is deployed there.
    Otherwise it uses the sandbox, then a local worktree.
    A story whose `## QA` names the sandbox is checked there.
  - On test, it runs the profile's set-up and clean-up steps once per story.
  - It stops when the environment given with `--env` is not usable.
  - It posts one comment on the story for each run, with the evidence.
  - With `--dry-run`, it prints the result and writes nothing to GitHub.
  - It ticks, moves and files nothing. The `tester` agent follows it in
    `bir-ship`, then ticks and moves the story itself.
- **`bir-demo`**
  - It checks `.bir/demos/<id>/` first and asks whether to rebuild an existing
    video.
  - It writes a storyboard: the problem, a few scenes, the result. It stops at
    the user's approval.
  - It records on test, or in the sandbox when test is not usable. `--env`
    chooses. In production it only reads.
  - It shows the app on a phone. `demo.viewport` or `--viewport` changes that.
  - It rehearses, then films one take with slides and captions.
  - It stops again for the user to watch the video.
  - It keeps the video local, attaches it on GitHub or runs the profile's upload
    command (`demo.publish`).
- **`bir-align`**
  - It compares `PRODUCT.md`, `GLOSSARY.md`, `DESIGN.md` and `ARCHITECTURE.md`
    with the merged code.
  - It lists each line the code contradicts, with the new text and the code that
    shows it.
  - It starts from what the agents logged while they worked.
  - It stops at the user's approval of each line.
  - Each file's owner opens a pull request with the approved lines.
  - It changes no code, files no story and creates no missing file.

`bir-story` and a sprint only orchestrate.
The main thread never writes code, commits, pushes, reviews, merges or edits the
board.
The agents own the work.
Each agent ends with a report in the shape of
[`../agent-report.md`](../agent-report.md).
That file is a template, and is never edited.

## Running them

The literal prompt is enough.
The harness matches it against the skill's `description`:

```text
bir-prd reschedule a visit
bir-slice PRD-001
bir-prototype 123
bir-investigate the invoice total is wrong after a refund
bir-groom 123
bir-ship 123
bir-verify 123
bir-demo PRD-001
bir-retro
bir-align
bir-align DESIGN.md
```

The longer prompts still work:

```text
Run the bir-story skill for ship 123
Run the prd-to-story skill for PRD-001   (bir-slice's old name)
```

`bir-story`'s modes are `groom`, `revise`, `implement` (alias `push`), `review`,
`merge` and `ship` (and `ship --to-review`).
Its *Agents* table gives the status each one ends on
([`bir-story/SKILL.md`](bir-story/SKILL.md#agents)).

## Required skills

`bir-story` loads no skill itself.
The agents it dispatches do, and
[`../agents/README.md#required-skills`](../agents/README.md#required-skills)
lists those skills.
A run needs:

- the five phase agents registered (`analyst`, `developer`, `reviewer`,
  `deployer`, `tester`);
- the three design skills, for a `UI: yes` story.

A missing agent, skill or profile value is a stop, never a fallback.
The `designer` is the exception: the general-purpose helper replaces it.

`bir-prd` is the procedure of the `product`.
The `product` returns its questions as gates, and its dispatcher relays them.

- It loads `brainstorming` and `grilling`. A missing skill is a stop, not a
  fallback.
- The `product` agent reads `PRODUCT.md`, `DESIGN.md` and `GLOSSARY.md` before
  it runs the skill. It writes none of them.
- It skips a project document that does not exist yet.

`bir-investigate` loads `superpowers:systematic-debugging`.
A missing skill is a stop, not a fallback.

`bir-prototype` loads the three design skills.
A missing skill is a stop, not a fallback.

`bir-verify`, `bir-demo` and `bir-align` load no skill.

`bir-slice` loads no skill.
It reads the profile's board values, `GLOSSARY.md` and the plans on the `bir`
branch.
It needs a user to approve the split.

## Harness requirements

`bir-story` and a sprint need the last list of this section. The others need
less:

- `bir-prd` needs the skills above, a user to answer its rounds, and the
  `designer` for a UI feature.
- `bir-slice` needs a `gh` login with board write access, and a user to approve
  the split.
- `bir-investigate` needs the skill above, and a `gh` login with board write
  access that can push the `bir` branch.
- `bir-prototype` needs the design skills above, a browser for its renders, and
  a `gh` login that can edit an issue and push the `bir` branch.
- `bir-verify` needs a `gh` login that can comment, and `playwright-cli` to
  check a page. It needs `gh` 2.99.0 or later to attach screenshots.
- `bir-demo` needs `playwright-cli`, `ffmpeg` for an MP4, a usable environment
  in the profile, and a user to approve the storyboard and the video.
- `bir-align` needs a `gh` login that can push a branch and open a pull request,
  and a user to approve the lines.

`bir-story` and a sprint need:

- **The agents registered** under the IDs above. A missing agent is reported as
  a block, never replaced by a generic one.
- **A nesting depth of 2**, for `bir-story` and a sprint alike.
  - The session dispatches the phase agents. The developer dispatches its
    implementation agents.
  - OpenCode sets the depth in the project's `opencode.jsonc`
    (`experimental.subagent_depth`). See
    [`../references/harnesses.md`](../references/harnesses.md#nesting).
- **Background subagents at the root**, for a sprint. Without
  background, it runs one lane and says so. It runs:
  - up to the profile's `sprint.lanes` phase agents (four when absent);
  - one deployer;
  - one tester;
  - an `analyst revise`, or its designer.

  Each phase agent dispatches its helpers in the foreground, so it cannot end
  its turn with one still running.
- **A `gh` login with board access and a `platform: github` profile.** The board
  read, the PR search and every status move go through `gh`. The profile
  supplies the labels. See
  [`../agents/README.md#what-a-run-also-needs`](../agents/README.md#what-a-run-also-needs).

`sprint.py` keeps each sprint in one folder,
`.bir/sprints/YYYY-MM-DD-<slug>/`, ignored on the code's branches:

- `state.json` holds its queue and progress. A re-run reads it first, so an
  interrupted sprint resumes instead of restarting.
- `run.md` shows the same to people.
- `events.log` holds one line per event, for a retro to read.
  `kit/scripts/sprint.py` writes it. The events are:
  - a phase's start and end;
  - the friction and plan departures its agent reported;
  - the tokens and the cost of its agent's session;
  - a gate opened and answered;
  - a lock wait, a merge, a ship, a verification or a drop.

`kit/scripts/sprint-record.py` publishes the folder to the same path on the
repository's `bir` branch at each checkpoint.
It fetches the folder back on a machine that lacks it.

## When editing a skill

- **The directory name and the frontmatter `name` are the invocation id.** A
  skill is `skills/<id>/SKILL.md`. Rename both together. Why: renaming only one
  makes the skill unreachable.
- **The `description` is the trigger,** not documentation. It says when the
  skill fires. As `bir-ship` does, it also says what to use instead for a
  neighbouring request. Keep it specific enough to route.
- **Keep the skill project-agnostic.** Repository values belong in
  [`templates/project-profile.yaml`](../../templates/project-profile.yaml). The
  skill names the profile key, never the value.
- **The repository wins.** `AGENTS.md`, the touched module's `AGENTS.md` and the
  approved prototype outrank a skill.
