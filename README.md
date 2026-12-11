<p align="center"><img src="assets/banner.jpeg" alt="bir" width="100%"></p>

# bir

A fleet of AI coding agents for the whole software lifecycle, driven from a GitHub Projects board:

**PRD → stories → grooming → implementation → review → deployment → QA**

Six agents — `product-manager`, `analyst`, `designer`, `developer`, `reviewer`, `deployer` — and the skills that
orchestrate them (`story` for one story, `ship-sprint` for a whole sprint in parallel lanes) take a story from an idea
to a merged, deployed change waiting for your QA. You file and triage stories, answer the questions the agents raise,
approve the PRD and the prototype, and decide when to ship. Using it, step by step — what each agent does for
you and what it leaves behind: [`kit/LIFECYCLE.md`](kit/LIFECYCLE.md). The reference: [`kit/WORKFLOW.md`](kit/WORKFLOW.md).

The kit is **stack-neutral** — everything specific to a project (board, statuses, components, build and test
commands, models) lives in the project's profile, never in the prompts — and **harness-neutral**: one set of agent
sources, rendered for each coding agent. It is installed **once per machine** and shared by every repository: an
improvement to an agent or a skill reaches all of them at the next `bir.py update`, with nothing to change in any
repository.

| Harness | Status |
| --- | --- |
| [OpenCode](https://opencode.ai) | supported: agents, skills, subagents, permissions enforced |
| [Claude Code](https://code.claude.com) | supported: agents, skills, subagents; permissions enforced where expressible |
| Others reading `AGENTS.md` (Codex, …) | the instructions; link `~/.bir/kit/skills/*` into their skills directory by hand; the orchestrated workflow needs subagents |

## Requirements

- a GitHub repository and a GitHub Projects board whose Status options match the profile's `tracker.statuses`;
- the [`gh`](https://cli.github.com) CLI, signed in with access to the repository and the board;
- a harness above;
- Python 3.10+ for the installer and the checks (standard library only).

## Required skills

The agents rely on these third-party skills. `install` and `update` install the missing ones and update the others
for you; `bir doctor` lists any still missing.

| Skill | Source | Used by |
| --- | --- | --- |
| Superpowers | [obra/superpowers](https://github.com/obra/superpowers) | `product-manager`, `analyst`, `developer`, `reviewer` |
| `grill-with-docs` | [mattpocock/skills](https://github.com/mattpocock/skills) | `product-manager` |
| `ux-journey-architect` | [Cornjebus/neo-user-journey](https://github.com/Cornjebus/neo-user-journey) | `designer` |
| `power-design` | [ItsssssJack/power-design](https://github.com/ItsssssJack/power-design) | `designer` |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | `designer` |

On OpenCode, Superpowers and impeccable have no unattended install: the installer prints the step to run. Which skill
each agent loads, and when: [`kit/agents/README.md`](kit/agents/README.md#required-skills).

## Install

**1. On your machine, once:**

```bash
curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash
```

It installs bir into `~/.bir`, adds a `bir` command, and installs the third-party skills the agents need. It needs
`git` and Python 3.10+.

**2. In each repository, once:**

```bash
bir init path/to/your-project
```

Fill in every `CHANGE ME` in `.agents/project-profile.yaml`, put your instructions in `AGENTS.md`, run
`bir doctor path/to/your-project`, and commit the three files `init` wrote.

**3. Ask your harness:** `Run the story skill for ship <story-id>`.

<details>
<summary>Options and what the install does</summary>

- **Options:** pass them after `bash -s --`, for example `--harness claude`, `--force`, or `--no-skills` to leave
  the third-party skills alone. Pin a release with `curl … | BIR_VERSION=v0.2.0 bash`.
- **Read it first:** `curl -fsSLO https://raw.githubusercontent.com/wutsi/bir/main/install.sh`, then
  `bash install.sh`. Everything after the clone is `tools/bir.py` at the release tag.
- **What it writes:** only under your home directory, never as root. It renders the agents into `~/.claude/agents/`
  and `~/.config/opencode/agents/` and links the kit skills into `~/.claude/skills/` and
  `~/.config/opencode/skills/`, for each harness it finds (its config directory or its command). The `bir` command
  goes in `~/.local/bin`; it warns if that is not on your `PATH`.
- **Your files are safe:** it refuses to replace a file it did not install; `--force` moves it aside to
  `<name>.pre-bir`. It never touches a `~/.bir` with local changes.
- **Uninstall:** `bir uninstall` removes exactly what `~/.config/bir/installed.json` records.
- **The repository files:** `init` writes `.agents/project-profile.yaml` (from [the template](templates/project-profile.yaml)),
  `AGENTS.md`, and a one-line `CLAUDE.md` (`@AGENTS.md`), and never overwrites one.

</details>

## Using the agents

You drive every step with a plain prompt to your harness. The agent does the work and stops only when it needs your
decision. Each step below links to its walkthrough in [`kit/LIFECYCLE.md`](kit/LIFECYCLE.md): what you do, what the
agent does for you, the artifacts it leaves and where, and the decision that stays yours.

| Step | Say | Agent | You get |
| --- | --- | --- | --- |
| [1 · Define the feature](kit/LIFECYCLE.md#1--define-the-feature) | `Run the product-manager for <feature>` | `product-manager`, `designer` | the PRD and its approved prototype in `docs/prd/<NNN>-<slug>/` |
| [2 · Slice it into stories](kit/LIFECYCLE.md#2--slice-it-into-stories) | `Run the prd-to-story skill for PRD-<NNN>` | — | an epic and its stories in the backlog |
| [3 · Triage](kit/LIFECYCLE.md#3--triage) | (you, on the board) | — | the stories worth building |
| [4 · Groom the story](kit/LIFECYCLE.md#4--groom-the-story) | `Run the story skill for groom <story-id>` | `analyst`, `designer` | acceptance criteria, an approved prototype, a plan on the `design` branch |
| [5 · Implement](kit/LIFECYCLE.md#5--implement) | `Run the story skill for implement <story-id>` | `developer` | the branch, the code and its tests, the pull request |
| [6 · Review](kit/LIFECYCLE.md#6--review) | `Run the story skill for review <pr-number>` | `reviewer` | an approved pull request, findings fixed |
| [7 · Deploy](kit/LIFECYCLE.md#7--deploy) | `Run the story skill for merge <pr-number>` | `deployer` | merged, deployed, the story in testing |
| [8 · QA](kit/LIFECYCLE.md#8--qa) | (you, where it is deployed) | — | the story done, or a new story for the failure |

Steps 5 to 7 run as one command with `Run the story skill for ship <story-id>`, and for every story in Ready with
`Run the ship-sprint skill`. The points where the agents wait for you are listed in
[*Your checkpoints*](kit/LIFECYCLE.md#your-checkpoints). The reference behind all of this (board statuses, agent
permissions, review rules) is [`kit/WORKFLOW.md`](kit/WORKFLOW.md).

## Update

```bash
bir update
```

It moves `~/.bir` to the newest release, re-renders the agents, and updates the third-party skills. Running the
install line again does the same.

<details>
<summary>Other versions and CI</summary>

- `bir update --channel main` for the tip of main; `bir update --version v0.2.0` for a given release.
- It refuses a `~/.bir` with local changes. Skills are links, so they follow at once.
- A repository can require a minimum kit with `kit.min_version` in its profile; on an older kit the agents stop and
  ask you to update.
- In CI, check a repository against the kit it requires:

  ```bash
  git clone --depth 1 --branch v0.2.0 https://github.com/wutsi/bir.git ~/.bir
  python3 ~/.bir/kit/scripts/check_kit.py .
  ```

</details>

## Layout

| Path | What |
| --- | --- |
| [`kit/`](kit) | what every repository on the machine shares: agents, skills, rule sets, scripts, the profile schema |
| [`templates/`](templates) | the starter profile |
| [`install.sh`](install.sh) | the one-line install and update |
| [`tools/bir.py`](tools/bir.py) | `install`, `update`, `uninstall`, `doctor`, `init` — the `bir` command |
| [`tests/`](tests) | the checks and the installer, end to end |

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

Every change to `kit/` keeps the kit, and a project made from the template, clean under `check_kit.py`; the tests
prove it.

Develop in a checkout of your own, never in `~/.bir`: the install stays a separate clone that only `update` moves, so
your work in progress never reaches the other repositories. To try a pushed, unreleased change in a real repository,
run `bir update --channel main`; `bir update` alone goes back to the newest release.

## License

[MIT](LICENSE).
