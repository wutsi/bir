<p align="center"><img src="assets/banner.jpeg" alt="bir" width="100%"></p>

# bir

**BIR** is a commando of AI agents, and its mission is to deliver software.

You file the idea. The squad takes it to production.

## The squad

| Agent | Mission |
| --- | --- |
| 🧭 **product** | Brainstorms the feature with you and writes it up as a PRD |
| 🎨 **designer** | Builds an HTML prototype from the PRD |
| 🔍 **analyst** | Gets each story ready for development: acceptance criteria, approved prototype, plan |
| 💻 **developer** | Takes a ready story and its prototype, implements it and opens a PR |
| 🛡️ **reviewer** | Reviews the PR |
| 🚀 **deployer** | Merges the PR and makes sure it deploys |
| 🎬 **presenter** | Replays a story's manual QA scripts on this machine, from its pull request, and posts screenshots of each step on the story |

```
idea → PRD → prototype → stories → code → review → demo → deploy → QA
```

## Install

Install the `bir` CLI:
```bash
curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash
```

Setup your project:
```bash
bir init path/to/your-project
```

Fill in every `CHANGE ME` in `.agents/project-profile.yaml`, and describe your product in `PRODUCT.md`, your
design system in `DESIGN.md` and your domain language in `GLOSSARY.md`: the agents read all three and never write
them. To use `demo`, fill in the profile's commented `demo` block: how to start the app on this machine (`urls`,
`before`), its personas and viewports.

Update with
```bash
bir update
```

## Use it

Tell your coding agent:

```
prd    <feature>       → PRD + prototype
slice  PRD-001         → stories on the board
groom  42              → a story ready to build
revise 42              → fix a groomed story's plan (an agent's plan gate, or a QA script you could not follow)
ship   42 | sprint     → merged, deployed, ready for your manual QA
demo   42              → screenshots of its manual QA scripts, run locally, on the story (optional; auto with demo.auto)
retro-sprint           → after a sprint: where the time went, and what to change
```

Each step ends with the next command. Walkthrough: [`kit/LIFECYCLE.md`](kit/LIFECYCLE.md) · Reference: [`kit/WORKFLOW.md`](kit/WORKFLOW.md)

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
│   ├── agents/               the seven agents, one harness-neutral prompt each
│   ├── skills/               the skills you call: prd, slice, groom, story, ship, ship-sprint, retro-sprint
│   ├── references/           the rules the agents follow
│   │   └── engineering/      coding, API and data, security, privacy, tenancy, operations, web
│   ├── scripts/              check_kit.py (kit and project checks), gh-board.sh (board snapshot), demo.py (demos), sprint-log.sh (sprint events), sprint-retro.py (a sprint's facts for its retro), record.py (records on the bir branch)
│   ├── LIFECYCLE.md          the walkthrough, from idea to done
│   ├── WORKFLOW.md           the reference: board, permissions, review loop, which rules win
│   ├── agent-report.md       the report every agent ends with
│   ├── project-profile.schema.json   the schema of a project's .agents/project-profile.yaml
│   └── VERSION               the kit version
├── templates/                project-profile.yaml, copied by `bir init`
├── tools/                    bir.py (the bir CLI) and release.py (the release check and tag)
├── tests/                    the tests of the CLI, the kit checks and the release check
├── docs/superpowers/         design specs and plans for changes to bir itself
├── assets/                   the README's banner and logos
├── .github/workflows/        test.yml (shared), pr.yml (every PR), main.yml (a merge: tests, then the tag), release.yml (opens the release PR, by hand)
├── install.sh                the install line's script
├── CHANGELOG.md              what changed, per release
└── CONTRIBUTING.md           how to change bir
```

Every file in `kit/` is described in [`kit/README.md`](kit/README.md).

## License

[MIT](LICENSE)
