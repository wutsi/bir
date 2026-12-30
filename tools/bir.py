"""Install the bir kit once per machine, shared by every repository: python3 ~/.bir/tools/bir.py <command>.

Commands (`--version` prints the kit version, `bir X.Y.Z`):

- `install [--harness claude,opencode] [--force] [--no-skills]` — renders each agent once per harness,
  with only the keys that harness knows (`~/.claude/agents/<agent>.md`, `~/.config/opencode/agents/<agent>.md`), then
  links each kit skill into the user skills folders
  (`~/.agents/skills/<skill>` → `~/.bir/kit/skills/<skill>`, the folder every harness reads but Claude Code, and,
  when Claude Code is installed, `~/.claude/skills/<skill>` → `~/.agents/skills/<skill>`). It first moves bir's skills
  out of `~/.config/opencode/skills` and `~/.claude/skills`, where bir 0.2.x put them. Without
  `--harness`, every harness found here: its config directory exists or its command is on the PATH. A path that exists and bir did not create is never
  overwritten: the install stops and names it, unless `--force`, which moves it aside to `<path>.pre-bir`. Then it runs
  `skills` (`--no-skills`, or `BIR_SKILLS=0` in the environment, skips it).
- `update [--channel release|main] [--version vX.Y.Z] [--force] [--no-skills]` — moves this checkout to the newest release tag
  (`release`, the default), the tip of `main`, or the release `--version` names, then installs again with the new
  version's own code (`--force` as for `install`), skills included. A change reaches every repository on the machine
  only when it is tagged.
- `skills [--harness …] [--dry-run]` — installs the third-party skills the agents need and the harness lacks, and
  updates those it can (a Claude Code plugin, a clone bir made, an `npx` installer run again), one command per source,
  each shown as it runs; a command whose tool (`claude`, `npx`, `git`) is not installed is skipped, and a source with
  no unattended install prints its manual step. Claude Code's official marketplace is added first when the machine has
  never had it; Superpowers on OpenCode is added to the user's `opencode.json(c)`, its comments kept, a `.pre-bir`
  copy saved first.
- `uninstall` — removes what the install created, and nothing else; with it the `bir` command `install.sh` wrote.
- `doctor [project]` — the kit version, what is installed and current, the third-party skills and tools the agents
  need, `gh` and `git` and the `gh` login, and, given a project, the kit check on it (`kit/scripts/check_kit.py`),
  including each environment's variable readiness, never a variable's value.
- `init <project>` — writes `.agents/project-profile.yaml` from the template, and the `AGENTS.md` / `CLAUDE.md`
  instructions pair, where missing; ignores `.bir/` (bir's records), and leaves the `bir` branch and the
  retired `demo` branch out of the clone's fetches.

The checkout must live at `~/.bir`, the path the prompts name; installed elsewhere, `install` links `~/.bir` to it.
`install.sh`, at the repository root, is the one-line install and update: it clones or updates `~/.bir` and writes a
`bir` command into `~/.local/bin`. What the install created is recorded in `~/.config/bir/installed.json`. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
KIT = BIR / "kit"
TEMPLATE = BIR / "templates/project-profile.yaml"
CLAUDE_TOOLS = {
    "edit": ["Edit", "Write", "NotebookEdit"],
    "shell": ["Bash"],
    "subagent": ["Agent"],
    "question": ["AskUserQuestion"],
    "skill": ["Skill"],
}
# Third-party skills the agents load (README, *Required skills*), by source: the skills `doctor` looks for, and the
# command `skills` runs per harness — `{skills}` is the harness's user skills directory, `{shared}` ~/.agents/skills, where
# a clone lives for every harness (Claude Code gets a link to it) — or, where the source has no
# non-interactive install for that harness, the manual step it prints instead.
SKILL_SOURCES = {
    "obra/superpowers": {
        "skills": ["brainstorming", "writing-plans", "using-git-worktrees", "subagent-driven-development",
                   "executing-plans", "test-driven-development", "verification-before-completion",
                   "systematic-debugging"],
        "claude": ["claude", "plugin", "install", "superpowers@claude-plugins-official"],
        "opencode": {"opencode_plugin": "superpowers@git+https://github.com/obra/superpowers.git"},
        "opencode_config": "obra/superpowers",
    },
    "mattpocock/skills": {
        "skills": ["grilling"],
        "claude": ["claude", "plugin", "install", "mattpocock-skills@claude-plugins-official"],
        # -g: user-level, not into whatever folder bir runs from; --skill and -y: no prompt.
        # Only `grilling`: the repository's `domain-modeling` and `grill-with-docs` write the user's glossary.
        "opencode": ["npx", "skills@latest", "add", "mattpocock/skills", "--global", "--agent", "opencode",
                     "--skill", "grilling", "--yes"],
    },
    "Cornjebus/neo-user-journey": {
        "skills": ["ux-journey-architect"],
        "claude": ["git", "clone", "--quiet", "https://github.com/Cornjebus/neo-user-journey.git",
                   "{shared}/ux-journey-architect"],
        "opencode": ["git", "clone", "--quiet", "https://github.com/Cornjebus/neo-user-journey.git",
                     "{shared}/ux-journey-architect"],
    },
    "ItsssssJack/power-design": {
        "skills": ["power-design"],
        "claude": ["git", "clone", "--quiet", "https://github.com/ItsssssJack/power-design.git", "{shared}/power-design"],
        "opencode": ["git", "clone", "--quiet", "https://github.com/ItsssssJack/power-design.git", "{shared}/power-design"],
    },
    "pbakaus/impeccable": {
        "skills": ["impeccable"],
        "claude": ["npx", "impeccable@latest", "install", "--providers=claude", "--scope=global"],
        "opencode": "run `npx impeccable install` and choose OpenCode (github.com/pbakaus/impeccable)",
    },
}
# Tools the agents run, beside the skills: the designer renders each viewport in a real browser (Chrome, or a Playwright
# Chromium) for its 390/768/1440 px critique. `skills` installs a missing one with the command given, in this order.
REQUIRED_TOOLS = {
    "playwright-cli": {
        "why": "the designer's screenshots (github.com/microsoft/playwright-cli)",
        "install": ["npm", "install", "--global", "@playwright/cli@latest"],
    },
    "browser": {
        "why": "a Chrome or Playwright Chromium for the designer's 390/768/1440 px renders",
        "install": ["playwright-cli", "install-browser", "chromium"],
    },
}
# Tools one skill needs and the rest do without: `skills` installs a missing one with Homebrew when it is there, and names
# the command otherwise, since bir never runs as root. A missing one is a note, never a problem.
OPTIONAL_TOOLS = {
    "ffmpeg": {
        "why": "`bir-demo` makes a WebM video instead of an MP4 without it",
        "install": ["brew", "install", "ffmpeg"],
        "by_hand": "`sudo apt install ffmpeg` on Debian or Ubuntu, or https://ffmpeg.org/download.html",
    },
}
# Commands bir never installs, that you install yourself: `doctor` reports a missing one, and `gh` without a login.
PREREQUISITES = {
    "git": {"why": "branches, worktrees and the `bir` records branch", "get": "https://git-scm.com/downloads"},
    "gh": {"why": "every agent's issues, board, pull requests and reviews", "get": "https://cli.github.com"},
}
CHROME_PATHS = ["/Applications/Google Chrome.app", "/Applications/Chromium.app"]
CHROME_COMMANDS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]
REQUIRED_SKILLS = {skill: source for source, spec in SKILL_SOURCES.items() for skill in spec["skills"]}


SHIM_MARKER = "# bir command, written by install.sh"


def shim_path() -> Path:
    return Path(os.environ.get("BIR_BIN_DIR") or Path.home() / ".local/bin") / "bir"


def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def home_link() -> Path:
    return Path.home() / ".bir"


def manifest_path() -> Path:
    return config_home() / "bir/installed.json"


def harnesses() -> dict[str, dict[str, Path]]:
    return {
        "claude": {"root": Path.home() / ".claude", "agents": Path.home() / ".claude/agents",
                   "skills": Path.home() / ".claude/skills"},
        # OpenCode reads ~/.agents/skills, the folder every harness but Claude Code shares (Codex too).
        "opencode": {"root": config_home() / "opencode", "agents": config_home() / "opencode/agents",
                     "skills": Path.home() / ".agents/skills"},
    }


def shared_skills() -> Path:
    """The user skills folder every harness reads except Claude Code, which has its own (`~/.claude/skills`)."""
    return Path.home() / ".agents/skills"


def legacy_opencode_skills() -> Path:
    """Where bir 0.2.x put OpenCode's skills, before `~/.agents/skills`; `install` moves bir's out of it."""
    return config_home() / "opencode/skills"


def kit_version() -> str:
    return (KIT / "VERSION").read_text().strip()


# --- agent sources -------------------------------------------------------------------------------------------------


def parse_source(path: Path) -> dict:
    """The neutral frontmatter (`name`, `description`, `mode`, `permissions`) and the body of an agent source."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: no frontmatter")
    end = text.index("\n---\n", 4)
    lines, body = text[4:end].split("\n"), text[end + len("\n---\n") :]
    fields: dict[str, str] = {}
    block: list[str] = []
    in_permissions = False
    for line in lines:
        if line.startswith("permissions:"):
            in_permissions = True
            continue
        if in_permissions and (line.startswith(" ") or not line):
            block.append(line)
            continue
        in_permissions = False
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    unknown = set(fields) - {"name", "description", "mode"}
    if unknown:
        raise ValueError(f"{path}: frontmatter keys not in the neutral format: {sorted(unknown)}")
    if fields.get("mode") not in ("primary", "subagent"):
        raise ValueError(f"{path}: mode {fields.get('mode')!r} is not `primary` or `subagent`")
    if fields.get("name") != path.stem:
        raise ValueError(f"{path}: name {fields.get('name')!r} does not match the file name")
    rules, current = [], None
    for line in block:
        match = re.match(r"\s*(-\s+)?(action|resource|effect):\s*(.*)", line)
        if not match:
            continue
        if match.group(1):
            current = {}
            rules.append(current)
        current[match.group(2)] = match.group(3).strip().strip('"')
    return {"fields": fields, "permissions": block, "rules": rules, "body": body}


def agent_sources() -> list[Path]:
    return [path for path in sorted((KIT / "agents").glob("*.md")) if path.name != "README.md"]


def kit_skills() -> list[Path]:
    return sorted(path for path in (KIT / "skills").iterdir() if (path / "SKILL.md").exists())


def denied_outright(rules: list[dict]) -> list[str]:
    """The actions Claude Code blocks as a whole: those denied with no exception, and a shell limited to a list. Claude
    Code cannot hold a command list, and dropping the block would open every command."""
    actions = []
    for action in CLAUDE_TOOLS:
        mine = [rule for rule in rules if rule.get("action") == action]
        if any(r.get("resource") == "*" and r.get("effect") == "deny" for r in mine) and (
            action == "shell" or not any(r.get("effect") == "allow" for r in mine)
        ):
            actions.append(action)
    return actions


def _header(name: str) -> str:
    return f"# Installed by bir {kit_version()} from ~/.bir/kit/agents/{name}.md: edit the source, then `bir.py install`."


def render(agent: dict, harness: str) -> str:
    """One harness's agent file, with only the keys that harness knows.

    OpenCode before 2.2 reads a file with one unknown key as version 1, and drops its `permissions`: the agent then has
    no limit. It takes the agent's name from the file's."""
    fields = agent["fields"]
    lines = ["---", _header(fields["name"])]
    # Quoted, as a JSON string is in YAML: a `: ` in a plain description makes the file invalid.
    description = f"description: {json.dumps(fields['description'], ensure_ascii=False)}"
    if harness == "claude":
        lines += [f"name: {fields['name']}", description]
        tools = [tool for action in denied_outright(agent["rules"]) for tool in CLAUDE_TOOLS[action]]
        if tools:
            lines.append(f"disallowedTools: {', '.join(tools)}")
    else:
        # OpenCode never dispatches a `primary` agent, and never starts a session on a `subagent`. Claude Code has no
        # such mode: the description says it.
        lines += [description, f"mode: {fields['mode']}"]
        if agent["permissions"]:
            lines += ["permissions:", *agent["permissions"]]
    return "\n".join(lines).rstrip("\n") + "\n---\n" + agent["body"]


# --- install ---------------------------------------------------------------------------------------------------------


def read_manifest() -> dict:
    if manifest_path().exists():
        return json.loads(manifest_path().read_text())
    return {"version": None, "files": {}, "links": {}}


def planned(selected: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    """What an install creates: (rendered file path -> text, symlink path -> target)."""
    files, links = {}, {}
    dirs = harnesses()
    for source in agent_sources():
        agent = parse_source(source)
        for harness in selected:
            files[str(dirs[harness]["agents"] / source.name)] = render(agent, harness)
    # The kit's skills live in the shared folder; Claude Code, which does not read it, gets a link to each one there.
    for skill in kit_skills():
        links[str(shared_skills() / skill.name)] = str(home_link() / "kit/skills" / skill.name)
        if "claude" in selected:
            links[str(dirs["claude"]["skills"] / skill.name)] = str(shared_skills() / skill.name)
    return files, links


def _clone_sources() -> dict[str, str]:
    """Skill name -> the repository bir clones it from, for the third-party skills installed by `git clone`."""
    clones = {}
    for spec in SKILL_SOURCES.values():
        step = spec.get("opencode")
        if isinstance(step, list) and step[0] == "git":
            clones[Path(step[-1]).name] = step[-2]  # step[-1] is "{shared}/<name>"
    return clones


def migrate_legacy_skills() -> list[str]:
    """Move bir's skills to where they live now, `~/.agents/skills`, from where bir 0.2.x put them:

    - a link into the kit in `~/.config/opencode/skills` is removed (the install links it in the shared folder);
    - a skill bir cloned (its `origin` is the repository bir clones it from), in `~/.config/opencode/skills` or as a
      folder in `~/.claude/skills`, moves to the shared folder, or is removed when the shared folder has it already;
      Claude Code then gets a link to the shared copy.

    Anything else in those folders is yours and stays. Returns what it did, one line each."""
    legacy, claude, done = legacy_opencode_skills(), harnesses()["claude"]["skills"], []
    kit = (home_link() / "kit/skills").resolve()
    # Any link into the kit, not only today's names: bir's skills had no `bir-` prefix then.
    for path in sorted(legacy.iterdir()) if legacy.is_dir() else []:
        if path.is_symlink() and Path(os.path.realpath(path)).parent == kit:
            path.unlink()
            done.append(f"removed {path} (now in {shared_skills()})")
    for name, url in _clone_sources().items():
        moved_from_claude = False
        for path in (legacy / name, claude / name):
            lines = _move_clone(path, name, url)
            done.extend(lines)
            moved_from_claude |= bool(lines) and path.parent == claude
        if moved_from_claude:
            (claude / name).symlink_to(shared_skills() / name, target_is_directory=True)
            done.append(f"linked {claude / name} -> {shared_skills() / name}")
    return done


def _move_clone(path: Path, name: str, url: str) -> list[str]:
    """Move a skill bir cloned outside the shared folder into it, or remove it when the shared folder has it."""
    if path.is_symlink() or not (path / ".git").is_dir():
        return []
    origin = subprocess.run(["git", "-C", str(path), "remote", "get-url", "origin"], capture_output=True, text=True)
    if origin.stdout.strip().removesuffix(".git") != url.removesuffix(".git"):
        return []
    target = shared_skills() / name
    if target.exists() or target.is_symlink():
        shutil.rmtree(path)
        return [f"removed {path} ({target} has it)"]
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), str(target))
    return [f"moved {path} -> {target}"]


def ensure_home_link() -> str | None:
    if home_link().resolve() == BIR:
        return None
    if home_link().exists() or home_link().is_symlink():
        return f"{home_link()} exists and is not this checkout ({BIR}); move it, or install from {home_link()}"
    home_link().symlink_to(BIR)
    return None


def _claimed(path: Path, manifest: dict) -> bool:
    return str(path) in manifest["files"] or str(path) in manifest["links"]


def install(selected: list[str], force: bool) -> int:
    problem = ensure_home_link()
    if problem:
        print(problem)
        return 1
    folders = {harness: harnesses()[harness]["agents"] for harness in selected}
    if len({folder.resolve() for folder in folders.values()}) < len(folders):
        print(f"{' and '.join(map(str, folders.values()))} are the same folder, and each harness needs its own agent "
              "files: separate them, or pass --harness with one")
        return 1
    for line in migrate_legacy_skills():
        print(line)
    manifest = read_manifest()
    files, links = planned(selected)
    foreign = [
        path for path in list(files) + list(links)
        if (Path(path).exists() or Path(path).is_symlink()) and not _claimed(Path(path), manifest)
        and not (path in links and Path(path).is_symlink() and os.readlink(path) == links[path])
        and not (Path(path).is_symlink() and Path(os.path.realpath(path)).parent == (home_link() / "kit/skills").resolve())
    ]
    if foreign and not force:
        print("These paths exist and bir did not create them; rename yours, or rerun with --force to move them aside:")
        for path in foreign:
            print(f"  {path}")
        return 1
    for path in foreign:
        Path(path).rename(f"{path}.pre-bir")
        print(f"moved aside: {path} -> {path}.pre-bir")
    stale = (set(manifest["files"]) - set(files)) | (set(manifest["links"]) - set(links))
    for path in stale:
        Path(path).unlink(missing_ok=True)
    for path, text in files.items():
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        if Path(path).is_symlink():
            Path(path).unlink()  # never write through a link: its target is someone else's file
        Path(path).write_text(text, encoding="utf-8")
    for path, target in links.items():
        link = Path(path)
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink() or (link.is_file() and path in manifest["files"]):
            link.unlink()
        link.symlink_to(target, target_is_directory=Path(target).is_dir())
    manifest_path().parent.mkdir(parents=True, exist_ok=True)
    manifest_path().write_text(json.dumps({"version": kit_version(), "harnesses": selected, "files": {p: "" for p in files},
                                    "links": links}, indent=2, sort_keys=True) + "\n")
    print(f"installed bir {kit_version()} for {', '.join(selected)}: {len(agent_sources())} agents, {len(links)} skill links")
    return 0


def uninstall() -> int:
    manifest = read_manifest()
    for path in list(manifest["files"]) + list(manifest["links"]):
        Path(path).unlink(missing_ok=True)
    manifest_path().unlink(missing_ok=True)
    if home_link().is_symlink() and home_link().resolve() == BIR:
        home_link().unlink()
    if shim_path().is_file() and SHIM_MARKER in shim_path().read_text():
        shim_path().unlink()
    print(f"removed {len(manifest['files'])} agent files and {len(manifest['links'])} skill links")
    return 0


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(BIR), *args], capture_output=True, text=True)


def update(channel: str, selected: list[str], force: bool = False, version: str | None = None,
           with_skills: bool = True) -> int:
    if _git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        print(f"{BIR} has local changes; commit or discard them before updating")
        return 1
    before = kit_version()
    fetched = _git("fetch", "--quiet", "--tags", "origin")
    if fetched.returncode != 0:
        print(fetched.stderr.strip())
        return 1
    if version:
        if not _git("rev-parse", "--quiet", "--verify", f"refs/tags/{version}").stdout.strip():
            print(f"no release {version}")
            return 1
        moved = _git("checkout", "--quiet", version)
        channel = version
    elif channel == "main":
        moved = _git("checkout", "--quiet", "main")
        moved = moved if moved.returncode else _git("merge", "--quiet", "--ff-only", "origin/main")
    else:
        tags = [t for t in _git("tag", "--list", "v*", "--sort=-v:refname").stdout.split() if t]
        if not tags:
            print("no release tag found")
            return 1
        moved = _git("checkout", "--quiet", tags[0])
    if moved.returncode != 0:
        print(moved.stderr.strip())
        return 1
    print(f"bir {before} -> {kit_version()} ({channel})")
    selected = selected or read_manifest().get("harnesses") or detected()
    # The checkout is the new version now, but this process still runs the old one's code: install with the new one's.
    command = [sys.executable, str(BIR / "tools/bir.py"), "install", "--harness", ",".join(selected)]
    command += (["--force"] if force else []) + ([] if with_skills else ["--no-skills"])
    return subprocess.run(command).returncode


def install_and_skills(selected: list[str], force: bool, with_skills: bool) -> int:
    """Install the kit, then the third-party skills; a skill that fails is reported here and by `doctor`, and does not
    fail the install."""
    code = install(selected, force)
    if code == 0 and with_skills and os.environ.get("BIR_SKILLS") != "0":
        skills(selected)
    return code


HARNESS_COMMANDS = {"claude": "claude", "opencode": "opencode"}


def detected() -> list[str]:
    """The harnesses on this machine: its config directory exists, or its command is on the PATH."""
    return [name for name, dirs in harnesses().items() if dirs["root"].exists() or shutil.which(HARNESS_COMMANDS[name])]


# --- doctor and init -------------------------------------------------------------------------------------------------


def _skill_present(name: str, harness: str) -> bool:
    """Whether the harness loads the skill: from its user skills directory, Claude Code's plugins, or (OpenCode, which
    reads Claude Code's skills too) a plugin named in its config."""
    if (harnesses()[harness]["skills"] / name / "SKILL.md").exists():
        return True
    if harness == "claude":
        return any(any(root.glob(f"**/{name}/SKILL.md")) for root in claude_plugin_dirs())
    if any((folder / name / "SKILL.md").exists() for folder in (Path.home() / ".claude/skills", legacy_opencode_skills())):
        return True
    marker = SKILL_SOURCES[REQUIRED_SKILLS[name]].get("opencode_config")
    configs = [config_home() / "opencode" / f for f in ("opencode.json", "opencode.jsonc")]
    return bool(marker) and any(c.exists() and marker in c.read_text() for c in configs)


def claude_plugin_dirs() -> list[Path]:
    """The folders of the Claude Code plugins installed for this user, from `installed_plugins.json`: a skill counts at any
    depth in one (`skills/productivity/grilling/`), but not in a marketplace's copy of a plugin never installed."""
    record = Path.home() / ".claude/plugins/installed_plugins.json"
    try:
        plugins = json.loads(record.read_text()).get("plugins", {})
    except (OSError, ValueError, AttributeError):
        return []
    return [Path(e["installPath"]) for entries in plugins.values() for e in entries
            if isinstance(e, dict) and e.get("installPath") and Path(e["installPath"]).is_dir()]


OFFICIAL_MARKETPLACE = ("claude-plugins-official", "anthropics/claude-plugins-official")


def _official_marketplace_known() -> bool:
    """Claude Code adds its official marketplace at the first interactive start; until then a plugin install fails."""
    try:
        known = json.loads((Path.home() / ".claude/plugins/known_marketplaces.json").read_text())
    except (OSError, ValueError):
        return False
    return OFFICIAL_MARKETPLACE[0] in known


def _opencode_version() -> tuple[int, ...] | None:
    try:
        out = subprocess.run(["opencode", "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", out)
    return tuple(int(n) for n in match.groups()) if match else None


def _strip_jsonc(text: str) -> str:
    """The text with its `//` and `/* */` comments and trailing commas removed, strings untouched."""
    out, i, quote = [], 0, False
    while i < len(text):
        c = text[i]
        if quote:
            out.append(c)
            if c == "\\":
                out.append(text[i + 1:i + 2])
                i += 1
            elif c == '"':
                quote = False
        elif c == '"':
            quote = True
            out.append(c)
        elif text.startswith("//", i):
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = len(text) if end < 0 else end + 2
            continue
        else:
            out.append(c)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def opencode_add_plugin(entry: str, dry_run: bool) -> tuple[bool, str]:
    """Add a plugin to the user's OpenCode config — `plugins` from OpenCode 2.0.4, `plugin` before — editing the file's
    text so its comments survive, and saving a `.pre-bir` copy first. Returns (done, message); not done, the message is
    the manual step."""
    manual = f'add "{entry}" to `plugins` (OpenCode 2.0.4+, `plugin` before) in opencode.json, then restart OpenCode'
    version = _opencode_version()
    if version is None:
        return False, f"by hand (no `opencode --version`): {manual}"
    key = "plugins" if version >= (2, 0, 4) else "plugin"
    folder = config_home() / "opencode"
    path = next((folder / f for f in ("opencode.jsonc", "opencode.json") if (folder / f).exists()), folder / "opencode.json")
    text = path.read_text() if path.exists() else "{}\n"
    try:
        config = json.loads(_strip_jsonc(text))
    except ValueError:
        return False, f"by hand ({path} does not parse): {manual}"
    if not isinstance(config, dict) or not isinstance(config.get(key, []), list):
        return False, f"by hand ({path}: `{key}` is not a list): {manual}"
    if entry in config.get(key, []):
        return True, f"already in {path}"
    if key in config:
        match = re.search(r'"%s"\s*:\s*\[' % key, text)
        if not match:
            return False, f"by hand ({path}: `{key}` not found as written): {manual}"
        rest = text[match.end():]
        sep = "" if re.match(r"\s*\]", rest) else ", "
        edited = text[:match.end()] + json.dumps(entry) + sep + rest
    else:
        brace = text.find("{")
        body = _strip_jsonc(text)[_strip_jsonc(text).find("{") + 1:].strip()
        sep = "" if body.startswith("}") else ","
        edited = text[:brace + 1] + f'\n  "{key}": [{json.dumps(entry)}]{sep}' + text[brace + 1:]
    try:
        if entry not in json.loads(_strip_jsonc(edited)).get(key, []):
            raise ValueError
    except ValueError:
        return False, f"by hand (could not edit {path} safely): {manual}"
    if dry_run:
        return True, f"would add {entry} to `{key}` in {path}"
    if path.exists() and not path.with_name(path.name + ".pre-bir").exists():
        shutil.copy2(path, path.with_name(path.name + ".pre-bir"))
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(edited)
    return True, f"added {entry} to `{key}` in {path}; restart OpenCode"


def missing_skills(selected: list[str]) -> dict[str, list[str]]:
    """Harness -> the required skills it does not load."""
    return {h: [n for n in REQUIRED_SKILLS if not _skill_present(n, h)] for h in selected}


def playwright_browsers() -> Path:
    """Where Playwright keeps its browsers: `PLAYWRIGHT_BROWSERS_PATH`, else its per-platform cache."""
    if os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
        return Path(os.environ["PLAYWRIGHT_BROWSERS_PATH"])
    if sys.platform == "darwin":
        return Path.home() / "Library/Caches/ms-playwright"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "ms-playwright"


def _tool_present(name: str) -> bool:
    if name == "playwright-cli":
        return bool(shutil.which(name))
    if any(Path(p).exists() for p in CHROME_PATHS) or any(shutil.which(c) for c in CHROME_COMMANDS):
        return True
    cache = playwright_browsers()
    return cache.exists() and any(cache.glob("chromium*/INSTALLATION_COMPLETE"))


def missing_prerequisites() -> list[str]:
    return [name for name in PREREQUISITES if not shutil.which(name)]


def gh_signed_in() -> bool | None:
    """Whether `gh auth status` accepts a login (or `GH_TOKEN`); None when it does not answer in time."""
    try:
        return subprocess.run(["gh", "auth", "status"], capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return None


def missing_tools() -> list[str]:
    return [name for name in REQUIRED_TOOLS if not _tool_present(name)]


def missing_optional_tools() -> list[str]:
    return [name for name in OPTIONAL_TOOLS if not shutil.which(name)]


def install_optional_tools(dry_run: bool) -> None:
    for name in missing_optional_tools():
        spec = OPTIONAL_TOOLS[name]
        if not shutil.which(spec["install"][0]):
            print(f"optional tool: {name} — by hand: {spec['by_hand']} ({spec['why']})")
            continue
        print(f"optional tool: {name} — install: $ {shlex.join(spec['install'])}")
        if not dry_run and subprocess.run(spec["install"], stdin=subprocess.DEVNULL).returncode != 0:
            print(f"  failed: {shlex.join(spec['install'])} ({spec['why']})")


def _update_command(spec: dict, harness: str, install_command: list[str]) -> list[str] | None:
    """The command that brings an installed source to its newest version, or None when bir cannot update it: a Claude
    Code plugin is updated in place, a clone bir made is pulled, an `npx` installer is run again; a skill you put in
    the skills directory yourself is left alone."""
    tool = install_command[0]
    if tool == "claude":
        user_dir = harnesses()[harness]["skills"]
        if any((user_dir / name / "SKILL.md").exists() for name in spec["skills"]):
            return None
        return ["claude", "plugin", "update", install_command[-1]]
    if tool == "git":
        target = Path(install_command[-1])
        return ["git", "-C", str(target), "pull", "--ff-only", "--quiet"] if (target / ".git").exists() else None
    return install_command


def _link_for_claude(harness: str, clone: Path) -> bool:
    """Claude Code does not read the shared folder: give it a link to the clone there. False when a folder of yours is
    in the way."""
    if harness != "claude":
        return True
    link = harnesses()["claude"]["skills"] / clone.name
    if link.is_symlink() and os.readlink(link) == str(clone):
        return True
    if link.exists() or link.is_symlink():
        print(f"  {link} exists and is not a link to {clone}; left it alone")
        return False
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(clone, target_is_directory=True)
    print(f"  linked {link} -> {clone}")
    return True


def skills(selected: list[str], dry_run: bool = False) -> int:
    """Install the missing third-party skills and update the present ones — one command per source and harness — then
    install the missing tools: `playwright-cli`, and its Chromium when there is no Chrome (`REQUIRED_TOOLS`), and `ffmpeg`
    (`OPTIONAL_TOOLS`), whose absence is no failure."""
    failed = 0
    for harness, names in missing_skills(selected).items():
        for source, spec in SKILL_SOURCES.items():
            missing = bool(set(spec["skills"]) & set(names))
            step = spec[harness]
            if isinstance(step, str):
                if missing:
                    print(f"{harness}: {source} — by hand: {step}")
                continue
            if isinstance(step, dict):
                if missing:
                    done, message = opencode_add_plugin(step["opencode_plugin"], dry_run)
                    print(f"{harness}: {source} — {message}")
                    failed += not done
                continue
            command = [part.replace("{skills}", str(harnesses()[harness]["skills"])).replace("{shared}", str(shared_skills()))
                       for part in step]
            if missing and command[0] == "git" and (Path(command[-1]) / "SKILL.md").exists():
                print(f"{harness}: {source} — already in {command[-1]}")
                failed += not _link_for_claude(harness, Path(command[-1]))
                continue
            if not missing:
                command = _update_command(spec, harness, command)
                if command is None:
                    continue
            if not shutil.which(command[0]):
                print(f"{harness}: {source} — skipped, needs `{command[0]}`")
                failed += missing
                continue
            print(f"{harness}: {source} — {'install' if missing else 'update'}: $ {shlex.join(command)}")
            if dry_run:
                continue
            if missing and command[0] == "git":
                Path(command[-1]).parent.mkdir(parents=True, exist_ok=True)
            if command[:3] == ["claude", "plugin", "install"] and command[-1].endswith("@" + OFFICIAL_MARKETPLACE[0]) \
                    and not _official_marketplace_known():
                add = ["claude", "plugin", "marketplace", "add", OFFICIAL_MARKETPLACE[1]]
                print(f"{harness}: {OFFICIAL_MARKETPLACE[0]} — add: $ {shlex.join(add)}")
                subprocess.run(add, stdin=subprocess.DEVNULL)
            if subprocess.run(command, stdin=subprocess.DEVNULL).returncode != 0:
                print(f"  failed: {shlex.join(command)}" + ("" if missing else " (the installed version stays)"))
                failed += missing
            elif missing and command[0] == "git":
                failed += not _link_for_claude(harness, Path(command[-1]))
    for name in missing_tools():
        command = REQUIRED_TOOLS[name]["install"]
        if not shutil.which(command[0]):
            print(f"tool: {name} — skipped, needs `{command[0]}`")
            failed += 1
            continue
        print(f"tool: {name} — install: $ {shlex.join(command)}")
        if dry_run:
            continue
        if subprocess.run(command, stdin=subprocess.DEVNULL).returncode != 0:
            print(f"  failed: {shlex.join(command)}")
            failed += 1
    install_optional_tools(dry_run)
    left = {h: n for h, n in missing_skills(selected).items() if n}
    tools_left = [] if dry_run else missing_tools()
    if not dry_run:
        print("skills: all present" if not left else
              "skills: still missing — " + "; ".join(f"{h}: {', '.join(n)}" for h, n in left.items()))
        print("tools: all present" if not tools_left else f"tools: still missing — {', '.join(tools_left)}")
    return 1 if failed or ((left or tools_left) and not dry_run) else 0


def doctor(project: Path | None) -> int:
    problems = 0
    manifest = read_manifest()
    print(f"kit: bir {kit_version()} at {BIR}" + ("" if home_link().resolve() == BIR else f" (but {home_link()} is not it)"))
    if not manifest.get("version"):
        print("installed: nothing yet — run `bir.py install`")
        problems += 1
    else:
        files, links = planned(manifest.get("harnesses", []))
        stale = [p for p, text in files.items() if not Path(p).exists() or Path(p).read_text() != text]
        stale += [p for p, t in links.items() if not Path(p).is_symlink() or os.readlink(p) != t]
        print(f"installed: {manifest['version']} for {', '.join(manifest.get('harnesses', []))}"
              + (f"; {len(stale)} stale — run `bir.py install`" if stale else "; current"))
        problems += bool(stale)
    if "opencode" in (manifest.get("harnesses") or detected()):
        version = _opencode_version()
        if version and version < (2, 0, 0):
            print(f"opencode {'.'.join(map(str, version))}: the agents have no limits, it ignores their `permissions`; "
                  "upgrade to 2.0 or later")
            problems += 1
    for harness, names in missing_skills(manifest.get("harnesses") or detected()).items():
        for name in names:
            print(f"missing skill: {name} for {harness} (github.com/{REQUIRED_SKILLS[name]}); run `bir skills`")
        problems += len(names)
    for name in missing_tools():
        print(f"missing tool: {name} — {REQUIRED_TOOLS[name]['why']}; run `bir skills`")
        problems += 1
    for name in missing_optional_tools():
        print(f"optional tool missing: {name} — {OPTIONAL_TOOLS[name]['why']}; run `bir skills`")
    missing = missing_prerequisites()
    for name in missing:
        print(f"missing tool: {name} — {PREREQUISITES[name]['why']}; install it: {PREREQUISITES[name]['get']}")
        problems += 1
    if "gh" not in missing:
        signed_in = gh_signed_in()
        if signed_in is None:
            print("gh: `gh auth status` did not answer in 30 s; check your login with it")
        elif not signed_in:
            print("gh: not signed in — run `gh auth login`")
            problems += 1
    if project is not None:
        spec = __import__("importlib.util").util.spec_from_file_location("check_kit", KIT / "scripts/check_kit.py")
        check_kit = __import__("importlib.util").util.module_from_spec(spec)
        spec.loader.exec_module(check_kit)
        findings = check_kit.main(project.resolve(), BIR)
        for finding in findings:
            print(f"project: {finding}")
        for env, status in check_kit.environment_requirements(project.resolve()).items():
            if not status["missing"]:
                print(f"project: {env}: ready")
        print(f"project: {project.resolve()} — " + ("clean" if not findings else f"{len(findings)} findings"))
        problems += len(findings)
    return 1 if problems else 0


def init(project: Path) -> int:
    project = project.resolve()
    created = []
    profile = project / ".agents/project-profile.yaml"
    if not profile.exists():
        profile.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TEMPLATE, profile)
        created.append(profile)
    agents = project / "AGENTS.md"
    if not agents.exists():
        agents.write_text("# AGENTS.md\n\nThe repository's conventions and cross-cutting rules for every coding agent.\n")
        created.append(agents)
    claude = project / "CLAUDE.md"
    if not claude.exists():
        claude.write_text("@AGENTS.md\n")
        created.append(claude)
    for path in created:
        print(f"created {path}")
    for change in prepare_records(project) + prepare_fetches(project):
        print(change)
    print("next: fill in every CHANGE ME in .agents/project-profile.yaml, write PRODUCT.md, DESIGN.md, GLOSSARY.md"
          " and ARCHITECTURE.md (the agents read them), then `bir.py doctor <project>`")
    return 0


# Left out of a clone's fetches: the `bir` branch, for its prototypes and the demo screenshots an older bir published
# (`git fetch origin bir` still fetches it), and the retired `demo` branch, kept for the comments that link to it.
FETCH_EXCLUDES = ("^refs/heads/bir", "^refs/heads/demo")
RECORDS_IGNORE = ".bir/"


def _ignore(project: Path, entry: str) -> list[str]:
    ignore = project / ".gitignore"
    text = ignore.read_text() if ignore.exists() else ""
    if entry in text.splitlines():
        return []
    ignore.write_text(text + ("" if not text or text.endswith("\n") else "\n") + entry + "\n")
    return [f"added {entry} to {ignore}"]


def prepare_records(project: Path) -> list[str]:
    """`.bir/` is ignored on every branch of the code: its records (sprints, plans, PRDs) reach the
    repository only on the `bir` branch, through `kit/scripts/record.py`."""
    return _ignore(project, RECORDS_IGNORE)


def prepare_fetches(project: Path) -> list[str]:
    """The `bir` branch and the retired `demo` branch are left out of this clone's fetches, once (git 2.29+ negative
    refspec), so a plain `git fetch` never downloads their images. A record reader names the
    branch (`git fetch origin bir`), which a negative refspec does not stop."""
    changes = []
    git = ["git", "-C", str(project)]
    remote = subprocess.run(git + ["remote", "get-url", "origin"], capture_output=True, text=True)
    if remote.returncode:
        return changes
    version = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout
    if tuple(int(n) for n in re.findall(r"\d+", version)[:2]) < (2, 29):
        return changes + ["git is older than 2.29: the bir and demo branches stay in this clone's fetches"]
    fetch = subprocess.run(git + ["config", "--get-all", "remote.origin.fetch"], capture_output=True, text=True).stdout
    for refspec in FETCH_EXCLUDES:
        if refspec not in fetch.split():
            subprocess.run(git + ["config", "--add", "remote.origin.fetch", refspec], check=True)
            changes.append(f"left {refspec[len('^refs/heads/'):]} out of this clone's fetches ({refspec})")
    return changes


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Install the bir agent kit once per machine.")
    parser.add_argument("--version", action="version", version=f"bir {kit_version()}")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("install", "update"):
        command = sub.add_parser(name)
        command.add_argument("--harness", help="comma-separated: claude, opencode (default: those configured here)")
        command.add_argument("--force", action="store_true", help="move aside paths bir did not create")
        command.add_argument("--no-skills", action="store_true", help="do not install or update the third-party skills")
        if name == "update":
            command.add_argument("--channel", choices=["release", "main"], default="release")
            command.add_argument("--version", help="a release tag, e.g. v0.2.0, instead of the newest")
    skills_cmd = sub.add_parser("skills", help="install or update the third-party skills the agents need")
    skills_cmd.add_argument("--harness", help="comma-separated: claude, opencode (default: those installed)")
    skills_cmd.add_argument("--dry-run", action="store_true", help="only list the commands")
    sub.add_parser("uninstall")
    doctor_cmd = sub.add_parser("doctor")
    doctor_cmd.add_argument("project", nargs="?", type=Path)
    init_cmd = sub.add_parser("init")
    init_cmd.add_argument("project", type=Path)
    args = parser.parse_args(argv)
    selected = [h.strip() for h in (getattr(args, "harness", None) or "").split(",") if h.strip()]
    unknown = set(selected) - set(harnesses())
    if unknown:
        parser.error(f"unknown harness: {', '.join(sorted(unknown))}")
    if args.command == "install":
        if not selected:
            selected = detected()
            if not selected:
                print("no harness found (no ~/.claude or ~/.config/opencode, no `claude` or `opencode` command); "
                      "pass --harness")
                return 1
            print(f"found: {', '.join(selected)} (pass --harness to choose)")
        return install_and_skills(selected, args.force, not args.no_skills)
    if args.command == "update":
        return update(args.channel, selected, args.force, args.version, not args.no_skills)
    if args.command == "skills":
        return skills(selected or read_manifest().get("harnesses") or detected(), args.dry_run)
    if args.command == "uninstall":
        return uninstall()
    if args.command == "doctor":
        return doctor(args.project)
    return init(args.project)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
