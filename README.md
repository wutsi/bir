<p align="center"><img src="assets/banner.jpeg" alt="bir" width="100%"></p>

# bir

**BIR** is a commando of AI agents, and its mission is to deliver software.

You file the idea. The squad takes it to production.

New to bir? [How the bir agents ship software](https://wutsi.github.io/bir/artifacts/HOW-BIR-WORKS.html) is a
23-slide overview of the squad, the board and the flow. More in [the artifacts](https://wutsi.github.io/bir/artifacts/).

## The squad

| Agent | Mission |
| --- | --- |
| 🎖️ **bir** | The one you talk to: leads the others, from your PRD and its prototype to a story or a whole sprint shipped |
| 🧭 **product** | Brainstorms the feature with you and writes it up as a PRD |
| 🎨 **designer** | Builds an HTML prototype from the PRD |
| 🔍 **analyst** | Gets each story ready for development: acceptance criteria, approved prototype, plan |
| 💻 **developer** | Takes a ready story and its prototype, implements it and opens a PR |
| 🛡️ **reviewer** | Reviews the PR |
| 🚀 **deployer** | Merges the PR and makes sure it deploys |
| 🧪 **tester** | Checks each shipped story against its acceptance criteria |
| 🎬 **presenter** | Records a demo video for a story or PRD |
| 🔬 **investigator** | Finds the root cause of a bug and files it with its evidence |

```
idea → PRD → prototype → stories → code → review → deploy → verify → QA
```

## Install

Follow [`GETTING-STARTED.md`](GETTING-STARTED.md): what you need, installing bir, setting up GitHub and your project,
and your first story.

## Update

```bash
bir update
```

## Use it

To specify a feature, start the `bir` agent in your project's folder (`claude --agent bir`, or pick it in OpenCode) and
describe it in your own words. It creates the PRD and its prototype, then its stories, grooms them one at a time, and ships each one when you say so. Describe a bug to it, and it has the root cause found and filed.

Ask `bir` for a demo video of a story or PRD. It asks before rebuilding an
existing demo.

To ship every Ready story, ask `bir` to `ship the sprint`. You can also name the stories.

- `bir` ships them in parallel, and brings you the agents' questions while they run.
- It needs OpenCode 2. Before OpenCode 2.6, set `experimental.subagent_depth` to 2 in your project's `opencode.jsonc`.
- At the end, you get the sprint's retro. You can ask `bir` for one later too.

For every step, open your coding agent in your project's folder and type:

```
bir-prd <feature>          → PRD + prototype
bir-slice PRD-001          → stories on the board
bir-investigate <symptom>  → a bug's root cause, filed as a story with its evidence
bir-prototype 42 | PRD-001 → its screens as HTML pages, to approve before the plan
bir-groom 42               → a story ready to build
revise 42                  → fix a groomed story's plan (an agent's plan gate, or a QA script you could not follow)
bir-ship 42                → merged, deployed and verified; what is left to check is yours
bir-implement 42           → one phase alone: its code and pull request, or the fixes its review asked for
bir-review 57              → one phase alone: the review of its pull request
bir-deploy 57              → one phase alone: the approved pull request merged and deployed
bir-verify 42              → a verdict and its evidence for each acceptance criterion on the story (--env local, sandbox, test or production; --dry-run prints it)
bir-demo PRD-001 | 42      → a short captioned video that shows the feature to stakeholders (--env sandbox, test or production)
bir-retro                  → after a sprint: where the time went, and what to change
bir-align                  → your four documents compared with the code, and the lines you approve updated
```

Each step ends with the next command. Walkthrough: [`kit/LIFECYCLE.md`](kit/LIFECYCLE.md) · Reference: [`kit/WORKFLOW.md`](kit/WORKFLOW.md)

Declare the environment variables a project's scripts read under
`environment.<name>.requires.env` in its profile. `bir doctor .` reports every
missing or empty variable of each environment, and what the gap blocks, never
a value. Shipping checks that environment before any code is written.

## Coding agents

<p style="text-align: center;">
  <a href="https://opencode.ai"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/harness/opencode-dark.svg">
    <img src="assets/harness/opencode-light.svg" alt="OpenCode" height="32">
  </picture></a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://code.claude.com"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/harness/claude-code-dark.svg">
    <img src="assets/harness/claude-code-light.svg" alt="Claude Code" height="28">
  </picture></a>
</p>

## Repository layout

```
bir/
├── kit/                      the kit installed at ~/.bir/kit and shared by every project
│   ├── agents/               the ten agents, one harness-neutral prompt each
│   ├── skills/               the skills you call: bir-prd, bir-slice, bir-investigate, bir-prototype, bir-groom, bir-implement, bir-review, bir-deploy, bir-verify, bir-demo, bir-story, bir-ship, bir-retro, bir-align
│   ├── playbooks/            the steps an agent reads when it needs them: a sprint (ship-sprint), the app under test (environment)
│   ├── references/           the rules the agents follow
│   │   └── engineering/      coding, API and data, security, privacy, tenancy, operations, web
│   ├── scripts/              check_kit.py (kit and project checks), gh-board.sh (board snapshot), app-run.py (the app and browser sessions bir-verify, bir-investigate and bir-demo use), demo-video.py (records bir-demo's video), sprint.py (a sprint's queue and lanes), sprint-log.sh (sprint events), sprint-retro.py (a sprint's facts for its retro), record.py (records on the bir branch), sprint-record.py (a sprint's records, without a path to give), contradictions.py (where a project document and the code disagree), preflight.py (the environment check before a ship)
│   ├── LIFECYCLE.md          the walkthrough, from idea to done
│   ├── WORKFLOW.md           the reference: board, permissions, review loop, which rules win
│   ├── agent-report.md       the report every agent ends with
│   ├── project-profile.schema.json   the schema of a project's .agents/project-profile.yaml
│   └── VERSION               the kit version
├── templates/                project-profile.yaml, copied by `bir init`
├── tools/                    bir.py (the bir CLI) and release.py (the release check and tag)
├── tests/                    the tests of the CLI, the kit checks and the release check
├── docs/artifacts/           overviews to read or present (HOW-BIR-WORKS.html), served by GitHub Pages from docs/
├── assets/                   the README's banner and logos
├── .github/workflows/        test.yml (shared), pr.yml (every PR), main.yml (a merge: tests, then the tag), release.yml (opens the release PR, by hand)
├── install.sh                the install line's script
├── GETTING-STARTED.md        the first-time setup, from install to a first shipped story
├── CHANGELOG.md              what changed, per release
└── CONTRIBUTING.md           how to change bir
```

Every file in `kit/` is described in [`kit/README.md`](kit/README.md).

## License

[MIT](LICENSE)
