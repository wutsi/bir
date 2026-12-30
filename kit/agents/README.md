# The agents

The ten agent definitions that run the workflow are `bir`, `product`,
`analyst`, `designer`, `developer`, `reviewer`, `deployer`, `tester`,
`presenter` and `investigator`.
`bir` is the main agent: the user starts it, and it dispatches the nine
others.
The `tester` checks a deployed story from the plan's `## QA` entries, and the
user checks what it leaves.
Their roles, models and permissions are in
[`../WORKFLOW.md`](../WORKFLOW.md#the-agents); this page covers what each one
needs in order to run.

Each file is the source of one agent: its prompt, and its permissions in a harness-neutral frontmatter. No harness
reads this directory: `tools/bir.py install` renders each harness's copy into its user agents directory — see
[`../README.md`](../README.md). Models live in
the project's `opencode.jsonc` for OpenCode and the profile's `agent_models.claude` for Claude Code; the
repository values in [`templates/project-profile.yaml`](../../templates/project-profile.yaml).

`designer` is dispatched by `bir`, or by the session that runs the skill. No other agent does. When it is not
registered, `bir` reports it, and a session dispatches the general-purpose helper with the
same instructions. Which step dispatches whom is in
[`../LIFECYCLE.md`](../LIFECYCLE.md). Every
dispatched agent's final message is its report, in the shape of [`../agent-report.md`](../agent-report.md) — that file is a
template and is never edited.

## Required skills

The agents are prompts only: what they do comes from the skills the harness loads. A missing skill is not silent — the
`designer` returns `GATE: question` naming it — but for the others, check the list before a run rather than discovering
it mid-story. Installation (the plugin, the three repositories, the keys) is in
[`../WORKFLOW.md#requirements`](../WORKFLOW.md#requirements).

### The Superpowers plugin

| Agent | Skills it must be able to load |
| --- | --- |
| `bir` | none: it dispatches the other agents, and runs a sprint's own commands |
| `product` | `superpowers:brainstorming`, and the `bir-prd` skill, which also loads `grilling`; `bir-slice` to slice a PRD |
| `analyst` | the `bir-groom` skill, `superpowers:brainstorming`, `superpowers:writing-plans` |
| `developer` | the `bir-implement` skill, `superpowers:using-git-worktrees`, `superpowers:subagent-driven-development` (or `superpowers:executing-plans` when subagents are unavailable), `superpowers:test-driven-development`, `superpowers:verification-before-completion` |
| `reviewer` | the `bir-review` skill — it reads, runs the repository's checks and posts its review |
| `deployer` | the `bir-deploy` skill — it merges, waits, restarts a failed run and reports |
| `tester` | none — it reads the kit's `bir-verify` skill as a file, and needs `playwright-cli` to check a page |
| `presenter` | none — it reads the kit's `bir-demo` skill as a file, and needs `playwright-cli` and `ffmpeg` |
| `investigator` | the `bir-investigate` skill, `superpowers:systematic-debugging`; the `bir-retro` skill for a sprint's retro, read as a file; it needs `playwright-cli` to reproduce a bug on a page |

### The design skills

The `designer` loads them through the [`bir-prototype`](../skills/bir-prototype/SKILL.md) skill, in this order:

| Skill | Role in the sequence |
| --- | --- |
| `ux-journey-architect` | reads the journey map and the personas the story's flow touches |
| `power-design` | applies the visual language and the project's tokens |
| `impeccable` | critiques the result, and ships the `impeccable` CLI the plans use (`impeccable detect`) |

The critique renders each viewport in a real browser: Chrome, or the Chromium of
[`playwright-cli`](https://github.com/microsoft/playwright-cli). `bir doctor` checks for one and `bir skills` offers
to install `playwright-cli` and its Chromium.

Their output is governed by the prototype process (`UX-1`–`UX-5`) in
[`../references/engineering/web/prototype-design-process.md`](../references/engineering/web/prototype-design-process.md).

### Skills in this repository

`bir-prd`, `bir-slice`, `bir-investigate`, `bir-prototype`, `bir-groom`, `bir-implement`, `bir-review`, `bir-deploy`, `bir-verify`, `bir-demo`, `bir-ship`, `bir-story`, `bir-retro` and `bir-align` ship here and need no install; see [`../skills/README.md`](../skills/README.md).
`grilling` comes from [mattpocock/skills](https://github.com/mattpocock/skills),
installed in the agent environment like the Superpowers skills. Never `grill-with-docs` or `domain-modeling`: they write
ADRs, and the glossary, which only an alignment changes ([`../references/README.md`](../references/README.md#the-glossary)).

## What a run also needs

Beyond the skills: story runs need a `gh` login that can read this repository and edit the board named by the profile's
`tracker.project`, the agents' API keys, and a profile with `platform: github` — an agent stops and asks when the
profile is missing or a value it needs is absent.
All of it is in [`../WORKFLOW.md#requirements`](../WORKFLOW.md#requirements), with the board and the review loop in
the same page.

## When editing an agent

- **Edit the source, then release.** Change the file here, push it, and try it with `bir update --channel main`;
  machines get it at the next release with `bir update`. Never edit the rendered copies in `~/.claude/agents/`
  and `~/.config/opencode/agents/`, which every install overwrites.
- **No model in the agent files.** OpenCode's models are in `opencode.jsonc`, Claude Code's in the profile's
  `agent_models.claude`, which the story skills pass at dispatch. The frontmatter keys are `name`,
  `description`, `mode` and `permissions`; the renderer refuses any other.
  `mode` is `primary` for `bir`, and `subagent` for every other agent.
- **Keep the prompt project-agnostic.** Repository values (paths, statuses, branch pattern, prototype directory) belong
  in [`templates/project-profile.yaml`](../../templates/project-profile.yaml); the static permissions are bound to the fixed layout
  (`.bir/prd/`, `.bir/stories/`), not to profile values — see *Static permissions* in [`../README.md`](../README.md).
- **Keep an agent's file to what is its own.** What every agent does the same way (the start, untrusted content,
  attribution, the board, stops, the report) is in [`../references/agent-contract.md`](../references/agent-contract.md):
  change it there, once. How every agent decides, proves and writes is in
  [`../references/principles/`](../references/principles/README.md). Its file
  names only its mode, in a *Decisions* section. Its procedure is its skill (`../skills/<skill>/SKILL.md`), and
  steps it needs only sometimes go in a file beside it. A rule with thresholds, retries or ids is a script in `../scripts/`, with tests,
  and the agent acts on its exit code and last line.
- **Keep the prompt harness-neutral.** A co-author trailer, a footer, a helper subagent's name or a model source
  differs per harness: it lives in [`../references/harnesses.md`](../references/harnesses.md), and the agent says
  "the trailer and footer that file defines". `check_kit.py` fails on a hard-coded one.
- **The repository wins.** `AGENTS.md`, the touched module's `AGENTS.md` and the approved prototype outrank an agent
  prompt; a rule that has to change for a repository belongs in those files.