# Changelog

## Unreleased

- `playwright-cli` and a browser for the designer: `doctor` reports a missing `playwright-cli`, or no Chrome and no
  Playwright Chromium; `skills` (so `install` and `update`, unless `--no-skills`) installs them —
  `npm install --global @playwright/cli@latest`, then `playwright-cli install-browser chromium`. The designer critiques
  real renders at 390/768/1440 px (`impeccable shot`, or `playwright-cli screenshot`), points `IMPECCABLE_BROWSER` at
  the Playwright Chromium when there is no Chrome, and asks rather than settling for a CSS-only review.
- Four commands, typed as a plain prompt: `prd <feature>` → `slice PRD-NNN` → `groom <story-id>` →
  `ship <story-id>` | `ship sprint`. `prd-to-story` is renamed `slice` (the old name still triggers it); new `groom` and
  `ship` skills hand off to `story` and `ship-sprint`; `prd`'s new *Entry* dispatches the `product-manager`. Each step ends with the next command. The
  longer prompts (`Run the story skill for ship 42`, …) still work.
- README rewritten short: the team, install, the four commands; development moved to `CONTRIBUTING.md`.
- `install` and `update` install the missing third-party skills and update the present ones, without asking:
  `claude plugin update` for a Claude Code plugin, `git pull --ff-only` for a clone bir made, the `npx` installer run
  again (`impeccable@latest`). A skill you put in the skills directory yourself is left alone, and a failed update
  keeps the installed version. `--no-skills` (or `BIR_SKILLS=0`) skips the step.
- `bir skills` no longer asks: `--yes` is gone; `install.sh` accepts `--with-skills` and `--yes` and ignores them.
- Docs: `kit/LIFECYCLE.md`, the lifecycle step by step; the README's *Using the agents*; shorter *Install*, *Update*
  and *Required skills*.

## v0.2.1

- `install.sh`: one line installs or updates the kit —
  `curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash` — and writes a `bir` command into
  `~/.local/bin`; `BIR_VERSION` pins a release, and arguments reach the installer.
- `bir.py update --version <tag>` and `update --force`; `uninstall` also removes the `bir` command.
- `bir skills [--harness …] [--yes] [--dry-run]`: installs the third-party skills each harness lacks, one command per
  source, each shown and confirmed first; skips a command whose tool is missing, prints the manual step where there is
  no unattended install. `install.sh --with-skills` runs it, confirming on the terminal through the pipe.
- `doctor` reports missing skills per harness; OpenCode counts Claude Code's skills and a Superpowers plugin entry.
- A harness is found by its config directory or its command on the `PATH`; `install` says which it found.
- Docs: develop in a checkout of your own; `~/.bir` stays the install.

## v0.2.0

The kit is installed once per machine and shared by every repository, instead of vendored into each.

- `tools/bir.py`: `install` renders the agents into the harnesses' user agents directories and links the skills into
  their user skills directories, from a checkout at `~/.bir`; `update` follows release tags; `uninstall`, `doctor`
  (installed state, missing third-party skills, a project's fit) and `init` (a repository's profile and `AGENTS.md`).
- A repository keeps only its `AGENTS.md`, `CLAUDE.md` stub, `.agents/project-profile.yaml` and `MEMORY.md`.
- Profile: `references.rules` names the kit rule sets by ID; `kit.min_version` stops the agents on an older kit.
- Claude Code models are passed at dispatch from `agent_models.claude`, no longer rendered into the agent files.
- `check_kit.py [project]` checks the kit and, given a project, its profile, rule IDs, minimum version and any
  shadowing copy of a kit agent or skill.
- Removed: `tools/sync.py`, `kit.lock`, `render_agents.py`. Migrating from v0.1: delete the vendored `.agents/`
  files except the profile, the rendered `.claude/agents/` and `.opencode/agents/`, and the `.claude/skills` link.

## v0.1.1

- Docs: the README lists every third-party skill the agents need, linked to its repository, with its install
  command per harness; the kit names the source of `grill-with-docs` (mattpocock/skills).

## v0.1.0

First release, extracted from a production monorepo.

- Six agents (`product-manager`, `analyst`, `designer`, `developer`, `reviewer`, `deployer`) and four skills
  (`story`, `ship-sprint`, `prd`, `prd-to-story`) driving a GitHub Projects board.
- Harness-neutral agent sources, rendered for OpenCode and Claude Code (`render_agents.py`).
- Rule sets: coding, security, tenancy (opt-in), API and data, web, operations, privacy.
- `tools/sync.py` with `kit.lock`; `check_kit.py`; the profile's JSON Schema and template.
