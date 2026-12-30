# The agent kit

The agents, skills, rule sets and scripts that take a story from a PRD to a shipped change — how to use them is
[`LIFECYCLE.md`](LIFECYCLE.md), how they work together is [`WORKFLOW.md`](WORKFLOW.md). Everything here is harness-neutral: no file names a harness's directory or format,
and each harness reads it through what `tools/bir.py install` puts in its user directories.

**One install per machine, shared by every repository.** The kit lives at `~/.bir/kit`; an improvement made here
reaches every repository on the machine at the next `bir update` (or the install line again), which moves to the
newest release tag. A repository holds only what is its own: `AGENTS.md` (with its one-line `CLAUDE.md` stub),
`.agents/project-profile.yaml` and the fixed project documents (`PRODUCT.md`,
`DESIGN.md`, `GLOSSARY.md`, `ARCHITECTURE.md`), which you write.
It never keeps a copy of a kit
agent or skill — a harness prefers a project's copy over the shared one, so a
copy would silently win; `check_kit.py` flags it.

## Layout

| Path | What | Read by |
| --- | --- | --- |
| [`LIFECYCLE.md`](LIFECYCLE.md) | the lifecycle step by step: what you do, what each agent does, the artifacts | you |
| [`WORKFLOW.md`](WORKFLOW.md) | the reference: the board, the agents' permissions, the review loop, attribution, which rules win | you |
| [`agents/`](agents/README.md) | the agent sources: one prompt each, with a harness-neutral frontmatter | no harness directly: rendered at install |
| [`skills/`](skills/README.md) | the skills (`SKILL.md` folders, the Agent Skills format) | each harness, through a link in its user skills directory |
| [`references/`](references/README.md) | [`agent-contract.md`](references/agent-contract.md) (what every agent shares), the agent principles ([`principles/`](references/principles/README.md)), the rule sets (`engineering/`), the GitHub API budget, [`harnesses.md`](references/harnesses.md), [`records.md`](references/records.md), and the rule sets and project documents, the glossary's rule included | the agents |
| `playbooks/` | the steps `bir-verify`, `bir-investigate` and `bir-demo` share: [`app`](playbooks/environment/app.md) and [`personas`](playbooks/environment/personas.md). Also the steps of a sprint, which `bir` follows: [`ship-sprint`](playbooks/ship-sprint/steps.md). The steps an agent needs only sometimes are beside the `SKILL.md` of its skill | the agents and skills |
| `scripts/` | `gh-board.sh` (the board snapshot and its one write), `deploy-runs.py` (a merge's deployment runs and their restarts), `ordered-files.py` (a file version two branches both took), `ship-state.py` (the phase a story needs next), `qa-checklist.py` (a story's covered QA items, and the tester's verdicts), `story-cleanup.sh` (a shipped story's worktree and branch), `sprint.py` (a sprint's queue, lanes, gates and run file: it says what to dispatch next), `sprint-watchdog.py` (a sprint's phase deadlines and their progress), `sprint-log.sh` (the sprint events log), `usage.py` (the tokens and the cost of an agent's session, on each harness), `sprint-retro.py` (a sprint's facts for its retro), `record.py` (bir's records on the `bir` branch), `sprint-record.py` (a sprint's records, without a path to give), `contradictions.py` (where a project document and the code disagree, until an alignment), `app-run.py` (the app's set-up and the browser sessions of `bir-verify`, `bir-investigate` and `bir-demo`), `demo-video.py` (the video of `bir-demo`), `preflight.py` (the environment check before a ship) and `check_kit.py` | the agents and skills; CI |
| `agent-report.md` | the report every agent ends with | the agents and the orchestrator skills |
| `project-profile.schema.json` | the profile's JSON Schema | your editor, `check_kit.py` |
| [`PROFILE.md`](PROFILE.md) | every setting of the profile: its type, its default and what it does | you, when you fill in the profile |
| `VERSION` | the kit version a profile's `kit.min_version` is compared with | the agents, `check_kit.py` |

## What the install puts where

| Harness | Agents | Skills |
| --- | --- | --- |
| Claude Code | `~/.claude/agents/<agent>.md` | `~/.claude/skills/<skill>` → `~/.agents/skills/<skill>`: Claude Code does not read the shared folder, so it gets a link to each skill there |
| OpenCode | `~/.config/opencode/agents/<agent>.md` | `~/.agents/skills/<skill>` → `~/.bir/kit/skills/<skill>`, the folder OpenCode, Codex and other harnesses share |

A skill change is live as soon as the checkout moves; an agent change needs the re-render that `install` and `update`
both run. The renderer writes one file per harness, with only the keys that harness knows.
OpenCode gets `mode` and `permissions`.
Claude Code gets `name`, and `disallowedTools` for an action denied outright or a shell limited to a list.
Why: OpenCode before 2.2 ignores the `permissions` of a file that has a key it does not know. What
holds on which harness is in [`references/harnesses.md`](references/harnesses.md#what-holds-where).

```bash
python3 ~/.bir/tools/bir.py doctor [project]          # what is installed and current, missing skills and tools (gh, its login, git), the project's fit
python3 ~/.bir/kit/scripts/check_kit.py [project]     # the kit's invariants, and the project's when given — run it in CI
```

## The profile

`.agents/project-profile.yaml`, in each repository, holds that repository's values; the agent instructions are
project-agnostic, and a project value never goes in them. Its first line names
[`project-profile.schema.json`](project-profile.schema.json), so an editor with a YAML language server validates it.

- **Precedence:** the repository's `AGENTS.md` and the touched module's win over the profile. The profile wins over the
  agents' generic defaults. An agent stops and asks when a value it needs is missing. Only `platform: github` (with
  `tracker.provider: github-projects`) is supported.
- **References:** the kit's rule sets and project documents are fixed, not
  profile settings. Each agent reads its own rule sets
  ([`references/README.md`](references/README.md), with [*The glossary*](references/README.md#the-glossary)).
- **Models:** the agent sources never name a model. OpenCode reads them from the project's `opencode.jsonc`
  (`agents.<id>.model`); Claude Code from `agent_models.claude`, which the story skills pass at dispatch.
- **Environment variables:** a value may name one as `${NAME}`, in upper case
  (`full: make -C ${SERVICE_DIR} verify`): an agent reads the profile with each
  `${NAME}` replaced by that variable's value, so a machine value stays out of
  the repository. A variable that is not set, or is empty, is a missing value:
  the agent stops and asks, naming it, never guessing or using the text as
  written. Lower case (`${user}`) is not a variable. Never put a credential in
  the profile; a resolved `${NAME}` may be shown wherever the profile's value
  would be.
- **Required variables:** `environment.<name>.requires.env` names the variables
  an environment's own scripts read, in upper case and never a value.
  `bir doctor <project>` combines them with that environment's `${NAME}`
  variables. It reports each missing or empty one once, and what the gap
  blocks, never a value. A profile without `requires` keeps its `${NAME}`
  findings as before. Before `bir-ship`, `bir-story ship` or `bir` starts the
  `developer`, they check the story's environment. When it is not ready, they
  name the missing variables and ask whether to stop or continue. A story
  whose every criterion is covered by tests, and that is not a bug, needs no
  environment and skips the check. Grooming, planning and prototyping are not
  blocked.
- **Version:** `kit.min_version` is the oldest kit the project's agents may run on; on an older one they stop.
- **Static permissions:** the layout is fixed, not a profile setting — PRDs in `.bir/prd/<NNN>-<slug>/` (records on the
  `bir` branch, [`references/records.md`](references/records.md)), a story's plan and prototype, and a bug's
  investigation, in `.bir/stories/<id>/` (records too), standing prototypes in `docs/prototype/<component>/` on the default branch, which only a story's
  pull request changes — so the agents' permission globs are constants: the `product` agent's `edit`
  permission is bound to `.bir/prd/`, `GLOSSARY.md` and `PRODUCT.md`, the designer's to every PRD's and every story's `prototype/` folder and `DESIGN.md` (enforced on
  OpenCode; an instruction on Claude Code, see [`WORKFLOW.md`](WORKFLOW.md#how-the-limits-hold)). The
  analyst's `edit` is not path-bound.
