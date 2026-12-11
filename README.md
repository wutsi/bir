<p align="center"><img src="assets/banner.jpeg" alt="bir" width="100%"></p>

# bir

A fleet of AI coding agents for the whole software lifecycle, driven from a GitHub Projects board:

**PRD → stories → grooming → implementation → review → deployment → QA**

Six agents — `product-manager`, `analyst`, `designer`, `developer`, `reviewer`, `deployer` — and the skills that
orchestrate them (`story` for one story, `ship-sprint` for a whole sprint in parallel lanes) take a story from an idea
to a merged, deployed change waiting for your QA. You file and triage stories, answer the questions the agents raise,
approve the PRD and the prototype, and decide when to ship. How it works: [`kit/WORKFLOW.md`](kit/WORKFLOW.md).

The kit is **stack-neutral** — everything specific to a project (board, statuses, components, build and test
commands, models) lives in the project's profile, never in the prompts — and **harness-neutral**: one set of agent
sources, rendered for each coding agent.

| Harness | Status |
| --- | --- |
| [OpenCode](https://opencode.ai) | supported: agents, skills, subagents, permissions enforced |
| [Claude Code](https://code.claude.com) | supported: agents, skills, subagents; permissions enforced where expressible |
| Others reading `AGENTS.md` and `.agents/skills/` (Codex, …) | the skills and instructions; the orchestrated workflow needs subagents |

## Requirements

- a GitHub repository and a GitHub Projects board whose Status options match the profile's `tracker.statuses`;
- the [`gh`](https://cli.github.com) CLI, signed in with access to the repository and the board;
- a harness above, with the [`superpowers`](https://github.com/obra/superpowers) skills and the design skills the
  designer loads ([`kit/WORKFLOW.md#requirements`](kit/WORKFLOW.md#requirements));
- Python 3.10+ for the sync, the renderer and the checks (standard library only).

## Install

```bash
git clone https://github.com/wutsi/bir.git
python3 bir/tools/sync.py path/to/your-project
```

The sync copies [`kit/`](kit) into the project's `.agents/`, writes `.agents/kit.lock`, creates
`.agents/project-profile.yaml` from [the template](templates/project-profile.yaml), links `.claude/skills` to
`.agents/skills`, and renders the agents into `.claude/agents/` and `.opencode/agents/`. Then:

1. fill in `.agents/project-profile.yaml` (every `CHANGE ME`); your editor validates it against
   `.agents/project-profile.schema.json`;
2. put your repository's instructions in `AGENTS.md`, with a one-line `CLAUDE.md` stub: `@AGENTS.md`;
3. run `python3 .agents/scripts/check_kit.py` — in CI too — and commit the result.

Then ask your harness: `Run the story skill for ship <story-id>`.

## Update

```bash
git -C bir pull && python3 bir/tools/sync.py path/to/your-project
```

The sync refuses to overwrite a kit file the project edited — change it here instead, or pass `--force` to discard the
local edit — and never touches the profile once it exists. `--check` reports drift without writing.

## Layout

| Path | What |
| --- | --- |
| [`kit/`](kit) | what a project vendors as `.agents/`: agents, skills, rule sets, scripts, the profile schema |
| [`templates/`](templates) | the starter profile |
| [`tools/sync.py`](tools/sync.py) | install and update a project |
| [`tests/`](tests) | the checks, the renderer and the sync, end to end |

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

Every change to `kit/` keeps a synced template project clean under `check_kit.py`; the tests prove it.

## License

[MIT](LICENSE).
