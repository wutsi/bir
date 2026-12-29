# Getting started

This page takes you from a repository to your first shipped story with bir. Follow it top to bottom, once per
machine (steps 1–2) and once per project (steps 3–6). It takes about half an hour, most of it filling in your
project's profile.

When you are done, [`kit/LIFECYCLE.md`](kit/LIFECYCLE.md) walks through the full flow, from an idea to a feature in
production.

---

## 1 · Before you start

You need, on your machine:

| What | Why | Check |
| --- | --- | --- |
| git | branches, worktrees, the `bir` records branch | `git --version` |
| Python 3.10+ | the `bir` CLI and the kit's scripts | `python3 -V` |
| [GitHub CLI](https://cli.github.com) (`gh`) | every agent's issues, board, pull requests and reviews | `gh --version` |
| jq | the agents read the board's JSON with it | `jq --version` |
| npm | installs `playwright-cli`, which the designer uses to screenshot its prototypes | `npm -v` |
| [Claude Code](https://code.claude.com) or [OpenCode](https://opencode.ai) | the coding agent the bir agents run in | `claude --version` or `opencode --version` |
| an account or API key for the models your agent uses | the agents run on them | your agent starts and answers |

And a GitHub repository for your project, cloned on this machine, that you can push to.

Then sign `gh` in, and give it access to GitHub Projects. The default login does **not** include it, and bir's
board lives in a GitHub Project:

```bash
gh auth login
gh auth refresh -s project
```

## 2 · Install bir

```bash
curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash
```

This clones bir into `~/.bir`, installs the agents and skills into your coding agent's user folders (for every
agent it finds), installs the third-party skills and tools the agents need, writes a `bir` command into
`~/.local/bin`, and runs `bir doctor`. It never needs root.

- If it says to add `…/.local/bin` to your PATH (the line comes before `bir doctor`'s output), do it (for example `export PATH="$HOME/.local/bin:$PATH"` in your
  `~/.zshrc` or `~/.bashrc`) and open a new terminal.
- **Restart your coding agent**, so it picks up the new agents and skills.

Later, `bir update` moves you to the newest release.

## 3 · Prepare GitHub

bir works from a GitHub Project board. Every step reads and moves the stories on it.

**Create the board** under the same owner as your repository (the organisation, or you for a personal repository):
bir looks for it there, then among your own projects.

```bash
gh project create --owner <owner> --title "My Project"
```

**Give it bir's statuses.** A new board's *Status* field has three options (Todo, In Progress, Done). bir needs
eight, one per step. Open the board on GitHub, open the *Status* field's settings, and set its options to:

```
Backlog · Triaged · Ready · In progress · In review · Deploying · In Testing · Done
```

Spell them exactly so, capitals included: the default option is "In Progress", and the profile expects "In
progress". The names are yours to choose: your profile maps each step to the board's name for it (step 4). Using
these names means you can leave that part of the profile as it is.

**Labels.** bir files stories and epics as `enhancement` and QA bugs as `bug`. A new GitHub repository already has
both. If yours does not, create them (`gh label create enhancement`, `gh label create bug`) or name your own in the
profile.

**The `bir` branch.** bir keeps its records (PRDs, prototypes, plans, sprint logs) on an orphan branch named `bir`,
never merged into your code. It is created on first use. You need push access to it: if you have branch protection
rules or a repository ruleset, make sure none of them covers `bir`. If your repository already has a branch named
`bir` that bir did not create, rename it.

## 4 · Set up your project

From your project's folder:

```bash
bir init .
```

It creates `.agents/project-profile.yaml`, and, where they are missing, an `AGENTS.md` (your repository's rules for
every coding agent) and a one-line `CLAUDE.md` pointing to it. It also adds `.bir/` to `.gitignore`. If you already
have a `CLAUDE.md`, move its content into `AGENTS.md` and leave `CLAUDE.md` with the single line `@AGENTS.md`: bir
checks for it.

### The profile

`.agents/project-profile.yaml` is long, but on day one only three parts need your values. Everything else has a
working default. Each setting has a comment, and the full reference is in
[`kit/README.md`](kit/README.md#the-profile).

**Needed now:**

- **`tracker.project`:** your board's title, exactly as `gh project list` shows it. If you renamed the
  statuses in step 3, update `tracker.statuses` to match.
- **`components`:** each unit of your repository that builds or deploys on its own: its `name`, its `path`, its
  `kind` (`library`, `service`, `web` or `cli`) and the `title_prefix` its stories' titles start with.
- **`verify`:** the commands that build and test it. `{path}` is the component's path, `{tests}` the tests a change
  touches. Or set `tool: maven` and bir supplies the commands.

For example, a single Node web app. Change only these values in the template, and keep the settings around them
(`tracker.statuses`, `tracker.issue_labels` and the rest):

```yaml
tracker:
  project: Shop                # the rest of `tracker` stays as the template has it

verify:
  full: "npm --prefix {path} run verify"      # whole suite + formatter check
  fast: "npm --prefix {path} test -- {tests}"
  compile: "npm --prefix {path} run build"
  format: "npm --prefix {path} run format"
  coverage_gate: false
  notes: ""

components:
  - name: shop
    path: "."
    kind: web
    title_prefix: shop
```

**Fine at defaults for now:** everything else. Check `repository.default_branch` and
`repository.merge_method`, which must match your repository. `environment.sandbox`
is optional and off until you fill it in.

A value can name an environment variable as `${NAME}`, for a value that differs per machine. Never put a password or
a token in the profile.

### Your four documents

The agents read four documents you write, and never change them as they work. When the code and a document disagree,
they log it, and suggest `bir-align` once the story shipped. It proposes updates from the code, and changes only the
lines you approve, in a pull request. A missing one is skipped, so you can start
without them, but the agents are much better with them: they stop asking what these already answer.

- **`PRODUCT.md`:** what the product is, who uses it and the problems it solves.

  ```markdown
  # Shop
  An online shop for independent bakeries. Customers order for pickup; bakers manage their menu and orders.
  ## Users
  - Customer: orders from a phone, often in a hurry.
  - Baker: updates the menu once a day, from a laptop.
  ```

- **`DESIGN.md`:** your design system: colours, type, components and how screens are laid out. The designer builds
  prototypes from it, so they look like your product. Format:
  [the DESIGN.md specification](https://stitch.google.com/docs/design-md/specification).
- **`GLOSSARY.md`:** your domain language. One term per entry, with the words to avoid.

  ```markdown
  **Order**: what a customer places for one pickup. _Avoid_: cart, basket, purchase.
  **Pickup slot**: the 15-minute window a customer collects an order in. _Avoid_: delivery time, booking.
  ```

- **`ARCHITECTURE.md`:** how your code is structured: its components, their boundaries and what depends on what.
  Write what the code alone does not say. When the merged code disagrees with it, the agents follow the code and
  report it.

  ```markdown
  # Architecture
  - `web` renders pages. It calls `api` over HTTP, and never reads the database.
  - `api` owns the database. Its controllers call services, and only services call repositories.
  - Payments go through Stripe, from `api` alone.
  ```

Commit the profile, `AGENTS.md`, `CLAUDE.md` and your documents to your default branch.

## 5 · Check

```bash
bir doctor .
```

A clean result looks like:

```
kit: bir 0.4.8 at /Users/you/.bir
installed: 0.4.8 for claude; current
project: /Users/you/code/shop — clean
```

Every other line is something to fix. See [Troubleshooting](#troubleshooting) below.

`bir doctor` checks your machine and your profile's shape. It does not check GitHub: the `project` scope, the board
and its statuses are first used by `bir-groom`. A clean result with the template's `My Project` still in place means you
have not finished step 4.

## 6 · Your first story

Start with a small change before writing a full feature. You type `bir-groom` and `bir-ship` to your coding agent, not the
terminal: open Claude Code or OpenCode **in your project's folder** and type them as a message.

1. **File a story** from the terminal, or on GitHub: a title and a paragraph is enough, added to your board.

   ```bash
   gh issue create --title "shop: show the opening hours in the footer" \
     --body "Customers ask when we open. Show today's hours in the footer of every page." \
     --project "Shop"
   ```

   On the board, set its *Status* to **Backlog**.

2. **`bir-groom <id>`:** the analyst reads the story and the code, asks you its questions, writes the acceptance
   criteria and a plan, and the designer builds a prototype if the story changes the UI. You approve the prototype. The story
   moves to Ready.
3. **`bir-ship <id>`:** the developer implements it and opens a pull request; the reviewer reviews it, for a few rounds at most
   (`review.rounds`), after which it hands the rest to you; the deployer merges it and waits for the deployment. The
   story moves to In Testing. The tester then checks it, if your profile has a test environment or a sandbox: it posts the
   evidence, ticks what passed, and moves the story to Done when nothing is left.
4. **QA:** the story's `## QA` checklist lists what is left to check (the agents have already ticked what passed). Its **QA:** link opens the scripts: where to start, what to do, what you should see. Run them on your test
   environment, tick each, and move the story to Done. If a check fails, file a bug: see
   [LIFECYCLE step 6](kit/LIFECYCLE.md#6--qa).

Every step ends by telling you the next command.

**Next:** a whole feature starts with `bir-prd <feature>`, or with the `bir` agent (`claude --agent bir`): the product agent interviews you and writes the PRD, then
`bir-slice PRD-001` turns it into stories. [`kit/LIFECYCLE.md`](kit/LIFECYCLE.md) walks through every step.

---

## Troubleshooting

| What you see | What to do |
| --- | --- |
| `bir: command not found` | `~/.local/bin` is not on your `PATH`: add it and open a new terminal, or run `python3 ~/.bir/tools/bir.py` |
| `gh: not signed in` | `gh auth login` |
| `your authentication token is missing required scopes [read:project]` (or `project`) | `gh auth refresh -s project` |
| `no project titled '…'` | `tracker.project` must match the title in `gh project list` exactly; the board must be open and belong to the repository's owner or to you. bir reads only the first 30 boards `gh project list` returns: in an organisation with more, use a personal board |
| the agent says a status does not exist on the board | every value under `tracker.statuses` must be one of the board's *Status* options, spelled the same |
| the agent stops and names an environment variable | a `${NAME}` in your profile is not set in the shell your agent runs in: export it and restart the agent; `bir doctor .` lists every one |
| `missing skill: …`, or `missing tool: playwright-cli` / `browser` | `bir skills`, then restart your coding agent |
| `optional tool missing: ffmpeg` | only `bir-demo` uses it: run `bir skills`, which installs it with Homebrew or gives you the command |
| `missing tool: git` or `missing tool: gh` | install it yourself: the line gives the link |
| `jq: command not found` | install [jq](https://jqlang.org/download/) |
| `CLAUDE.md: must be exactly '@AGENTS.md'` | move your `CLAUDE.md` content into `AGENTS.md` and leave `CLAUDE.md` with `@AGENTS.md` |
| `push to bir refused: …` | you need push access to the repository, and no branch protection rule or ruleset may cover `bir` |
| `bir exists and was not written by bir` | rename your existing `bir` branch, then run the step again |
| the agent does not recognise `bir-groom`, `bir-ship` or `bir-prd` | restart your coding agent after the install; check `bir doctor` says `current` |
