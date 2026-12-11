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
- a harness above, with the skills below installed;
- Python 3.10+ for the installer and the checks (standard library only).

## Required skills

The agents are prompts: much of what they do comes from skills the harness loads. The kit ships its own four
(`story`, `ship-sprint`, `prd`, `prd-to-story`); the others are third-party, and never installed without your say:
`bir skills` (or `--with-skills` on the install line) runs the commands below for each one your harnesses lack,
showing and confirming each before it runs, and prints the manual step where the source has no unattended install
(Superpowers and impeccable on OpenCode). `bir skills --dry-run` only lists them.

| Skill | Source | Used by | Install |
| --- | --- | --- | --- |
| Superpowers (`brainstorming`, `writing-plans`, `using-git-worktrees`, `subagent-driven-development`, `test-driven-development`, `receiving-code-review`, `verification-before-completion`, …) | [obra/superpowers](https://github.com/obra/superpowers) | `product-manager`, `analyst`, `developer`, `reviewer` | Claude Code: `claude plugin install superpowers@claude-plugins-official`; OpenCode: [its install guide](https://github.com/obra/superpowers#opencode) |
| `grill-with-docs` (`grilling`, `domain-modeling`) | [mattpocock/skills](https://github.com/mattpocock/skills) | `product-manager`, through the `prd` skill | Claude Code: `claude plugin install mattpocock-skills@claude-plugins-official`; OpenCode: `npx skills@latest add mattpocock/skills -a opencode` |
| `ux-journey-architect` | [Cornjebus/neo-user-journey](https://github.com/Cornjebus/neo-user-journey) | `designer` (1st: the journey) | `git clone https://github.com/Cornjebus/neo-user-journey.git <skills dir>/ux-journey-architect` |
| `power-design` | [ItsssssJack/power-design](https://github.com/ItsssssJack/power-design) | `designer` (2nd: the visual language) | `git clone https://github.com/ItsssssJack/power-design <skills dir>/power-design` |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | `designer` (3rd: the critique), and the `impeccable detect` CLI the plans run | Claude Code: `npx impeccable install --providers=claude --scope=global`; OpenCode: `npx impeccable install`, choosing OpenCode |

`<skills dir>` is the harness's user skills directory: `~/.claude/skills` for Claude Code,
`~/.config/opencode/skills` for OpenCode. Which agent needs which skill, and in what order the designer runs its three,
is in [`kit/agents/README.md`](kit/agents/README.md#required-skills). A missing design skill stops the designer with a
question naming it; for the others, `bir doctor` lists what is missing, per harness.

## Install

Once per machine, and again whenever you want the newest release:

```bash
curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash
```

The first run clones bir into `~/.bir` at the newest release tag and installs it; a later run updates `~/.bir` to the
newest release and reinstalls. Either way it then puts a `bir` command in `~/.local/bin` (it says so if that is not
on your `PATH`) and runs `bir doctor`, which lists the third-party skills still missing. It needs `git` and Python
3.10+, writes only under your home directory, refuses to run as root, and never touches a `~/.bir` with local changes.

- Arguments reach the installer: `curl … | bash -s -- --harness claude --force`.
- The third-party skills too: `curl … | bash -s -- --with-skills`, which runs `bir skills` and asks on your terminal
  before each command; add `--yes` to run them without asking.
- A given release instead of the newest: `curl … | BIR_VERSION=v0.2.0 bash`.
- To read it before running it: `curl -fsSLO https://raw.githubusercontent.com/wutsi/bir/main/install.sh`, then
  `bash install.sh`. The script is short; everything it does after cloning is `tools/bir.py` at the release tag.

`install` renders the agents into `~/.claude/agents/` and `~/.config/opencode/agents/`, and links each kit skill into
`~/.claude/skills/` and `~/.config/opencode/skills/` — for each harness found on the machine (its config directory
exists or its command is on the `PATH`; the install says which), or those `--harness` names. It refuses to replace a file or folder it did not install (a skill of yours with the same name,
say) and lists them; `--force` moves each aside to `<name>.pre-bir`. What it wrote is recorded in
`~/.config/bir/installed.json`, so `bir uninstall` removes exactly that, and the `bir` command with it.

Then, once per repository:

```bash
bir init path/to/your-project
```

`init` writes the three files a repository owns — `.agents/project-profile.yaml` from
[the template](templates/project-profile.yaml), and an `AGENTS.md` with its one-line `CLAUDE.md` stub
(`@AGENTS.md`) — and never overwrites one. Then:

1. fill in the profile (every `CHANGE ME`); its first line points your editor at the schema;
2. put your repository's instructions in `AGENTS.md`;
3. run `bir doctor path/to/your-project` and commit the three files.

Then ask your harness: `Run the story skill for ship <story-id>`.

## Update

```bash
bir update                                     # or the curl line again
bir update --channel main                      # the tip of main instead of the newest release
bir update --version v0.2.0                    # a given release
```

`update` moves `~/.bir` to the release and re-renders the agents; skills are links, so they follow at once. It
refuses a checkout with local changes. A repository can require a minimum kit with `kit.min_version` in its profile:
on an older kit the agents stop and ask you to update.

In CI, check a repository against the kit it requires:

```bash
git clone --depth 1 --branch v0.2.0 https://github.com/wutsi/bir.git ~/.bir
python3 ~/.bir/kit/scripts/check_kit.py .
```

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
