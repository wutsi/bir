# The repository skills

Seven skills ship with this repository. These are the words a user types (`revise` and `demo` are modes of `story`, and `ship sprint` runs `ship-sprint`):

| Say | Skill | Runs |
| --- | --- | --- |
| `prd <feature>` | [`prd`](prd/SKILL.md) | its *Entry* dispatches the `product` |
| `slice PRD-NNN` | [`slice`](slice/SKILL.md) | its own procedure |
| `groom <story-id>` | [`groom`](groom/SKILL.md) | `story`'s `groom` mode |
| `revise <story-id>` | [`story`](story/SKILL.md#revise-story-id-defect) | its `revise` mode: the analyst changes a groomed story's plan |
| `ship <story-id>` · `ship sprint` | [`ship`](ship/SKILL.md) | `story`'s `ship` mode · `ship-sprint` |
| `demo <story-id>` | [`story`](story/SKILL.md#demo-story-id) | its `demo` mode: the presenter replays the manual QA scripts on this machine, from the PR head, as screenshots |
| `retro-sprint [<sprint-id>]` | [`retro-sprint`](retro-sprint/SKILL.md) | its own procedure: the retro of a finished sprint |

`groom` and `ship` own no procedure: each reads the skill it names and follows it. The rest of this page is
about the skills that do the work. `story` and `ship-sprint` are the entry points that drive the
[story agents](../agents/README.md); `prd` is the procedure the `product` agent runs to write the product
requirements document a feature is designed and planned from, and `slice` cuts that document into an epic
and its vertical-slice stories; `retro-sprint` reads a finished sprint's events log and writes its retro. Unlike the agents they dispatch, they need no rendering: `tools/bir.py install` links each one
into the harness's user skills directory, so an edit here is live at once.

| Skill | When to invoke it | What it does | Dispatches |
| --- | --- | --- | --- |
| [`story`](story/SKILL.md) | grooming, implementing, reviewing, merging or shipping **one** story | validates the argument, dispatches one agent per mode, relays its gates, follows its `NEXT` | `analyst`, `developer`, `reviewer`, `deployer`, `presenter` (`demo`) — and the analyst's `designer` |
| [`ship-sprint`](ship-sprint/SKILL.md) | shipping **every** story in Ready (or an explicit list), several at a time | computes the queue, fills the lanes under the resource locks, runs each lane's developer and reviewer itself on the `story` skill's routing, merges the approved PRs one at a time through the deployer, leaves each deployed story's QA to the user, records progress — background subagents run its lanes in parallel; without them it runs one lane | `developer`, `reviewer`, `deployer`, `analyst` (`revise`, on a plan gate), `presenter` (with `demo.auto`, before each merge) |
| [`prd`](prd/SKILL.md) | writing a **feature's** product requirements document before design and planning | reads the profile, the product document and the glossary, interviews with `brainstorming` then `grilling`, creates the `PRD-NNN` folder (README, prototype, images) and its index row, stops at the user's approval | the `product` runs it; the `designer` builds the prototype |
| [`retro-sprint`](retro-sprint/SKILL.md) | after a sprint `ship-sprint` ran, to learn from it | counts where the time went from the events log (`sprint-retro.py`), follows the outliers and the agents' reported friction into the PRs, plans and gates, writes `retro.md` with proposals for the process, the work and the kit, publishes it beside the sprint; changes nothing else | no agent |
| [`slice`](slice/SKILL.md) | turning **one PRD** into an epic and its stories, all in Backlog | reads the PRD as a slicing brief, cuts it into vertical slices (each sized for one `writing-plans` session; it loads no skill), files the epic and its sub-issues, links the PRD, stops at the user's approval | no agent |

The two story skills are orchestrators: the main thread never writes code, commits, pushes, reviews, merges or edits
the board. The agents own the work, and each ends with a report in the shape of
[`../agent-report.md`](../agent-report.md) — that file is a template and is never edited. `prd` is the
`product` agent's procedure: the agent asks the user its questions, runs the skill, writes the document, and has
the designer build the prototype for a UI feature. `slice` is not an orchestrator either: it runs where it is
invoked, asks for the split's approval, and dispatches no agent. Nor is `retro-sprint`: it reads and proposes, and
writes only the retro.

## Running them

The literal prompt is enough; the skill's `description` is what the harness matches:

```text
prd reschedule a visit
slice PRD-001
groom 123
ship 123
ship sprint
retro-sprint
```

The longer prompts still work:

```text
Run the story skill for ship 123
Run the ship-sprint skill for 123 127
Run the product agent for reschedule a visit
Run the prd-to-story skill for PRD-001   (slice's old name)
```

`story`'s modes (`groom`, `revise`, `implement` (alias `push`), `review`, `merge`, `ship` (and `ship --to-review`),
and `demo`) and the status each one ends on are in its *Agents* table ([`story/SKILL.md`](story/SKILL.md#agents)).

## Required skills

`story` and `ship-sprint` load no skill themselves: what they dispatch does. The list is the agents' —
[`../agents/README.md#required-skills`](../agents/README.md#required-skills). A run needs the four phase agents (`analyst`, `developer`, `reviewer`, `deployer`) registered — and the `presenter` for `demo`
and `demo.auto`, and, for a `UI: yes` story, the three design skills; a missing agent, skill or profile value is a stop, never a
fallback.

`prd` is the exception: the `product` runs it directly, so it can ask the user, and it loads `brainstorming`
and `grilling`. It reads the profile's `references.product_doc` and `references.glossary`, and writes neither;
a missing skill is a stop, not a fallback; a reference document the profile omits, or that does not exist yet, is skipped. `slice` loads no skill: it reads the
profile's board values, the glossary and the plans on the `bir` branch, and needs a user to approve the split.

## Harness requirements

These apply to the two story skills; `prd` needs the skills above, a user to answer its rounds, and the `designer`
for a UI feature; `slice` a `gh` login with board write access and a user to approve the split.

- **The agents must be registered** under the IDs above; a missing agent is reported as a block, never replaced by a
  generic one.
- **A nesting depth of 2** — the skill → the phase agents → the developer's implementation agents and the analyst's
  designer, for `story` and `ship-sprint` alike. OpenCode sets it in the project's `opencode.jsonc`
  (`experimental.subagent_depth`); see [`../references/harnesses.md`](../references/harnesses.md#nesting).
- **Background subagents at the root** for `ship-sprint`: up to the profile's `sprint.lanes` phase agents (four when
  absent), one deployer (or, with `demo.auto`, the presenter before it) and an `analyst revise`; each phase agent dispatches its helpers in the foreground, so it cannot park with one
  still running. Without background, `ship-sprint` runs one lane and says so.
- **A `gh` login with board access and a `platform: github` profile** — the board read, the PR search and every status
  move go through `gh`, and the profile supplies the labels; see
  [`../agents/README.md#what-a-run-also-needs`](../agents/README.md#what-a-run-also-needs).

`ship-sprint` keeps each sprint in one folder, `.bir/sprints/YYYY-MM-DD-<slug>/` (ignored on the code's branches):
`run.md`, its queue and progress, which a re-run reads first so an interrupted sprint resumes instead of restarting,
and `events.log`, one line per event (a phase's start and end, the friction and plan departures its agent reported, a
gate opened and answered, a lock wait, a merge, a ship or a drop) written by `kit/scripts/sprint-log.sh` for a retro to read. `kit/scripts/record.py` publishes the folder to
the same path on the repository's `bir` branch at each checkpoint, and fetches it back on a machine that lacks it.

## When editing a skill

- **The directory name and the frontmatter `name` are the invocation id.** A skill is `skills/<id>/SKILL.md`; renaming
  one without the other makes it unreachable.
- **The `description` is the trigger,** not documentation: it says when the skill fires and, as `ship-sprint` does,
  which neighbouring skill to prefer instead. Keep it specific enough to route.
- **Keep the skill project-agnostic.** Repository values belong in [`templates/project-profile.yaml`](../../templates/project-profile.yaml);
  the skill names the profile key, never the value.
- **The repository wins.** `AGENTS.md`, the touched module's `AGENTS.md` and the approved prototype outrank a skill.