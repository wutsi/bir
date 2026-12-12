<p align="center"><img src="assets/banner.jpeg" alt="bir" width="100%"></p>

# bir

The **BIR** BIR is a commando of AI agents, and its mission is to deliver software.

You file the idea. The squad takes it to production.

## The squad

| Agent | Mission |
| --- | --- |
| 🧭 **product-manager** | Brainstorms the feature with you and writes it up as a PRD |
| 🎨 **designer** | Builds an HTML prototype from the PRD |
| 🔍 **analyst** | Slices the PRD into stories on GitHub Projects and gets each one ready for development |
| 💻 **developer** | Takes a ready story and its prototype, implements it and opens a PR |
| 🛡️ **reviewer** | Reviews the PR |
| 🚀 **deployer** | Merges the PR and makes sure it deploys |
| 🧪 **tester** | Tests the deployed change and shows you screenshots |

```
idea → PRD → prototype → stories → code → review → deploy → QA
```

## Install

Install the `bir` CLI:
```bash
curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash
```

Setup your project:
```bash
bir init path/to/your-project
````

Fill in every `CHANGE ME` in `.agents/project-profile.yaml`, and describe your product in `PRODUCT.md` and your
design system in `DESIGN.md`: the agents read both. 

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
ship   42 | sprint     → merged, deployed, ready for your QA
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

## License

[MIT](LICENSE)
