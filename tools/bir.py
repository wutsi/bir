"""Install the bir kit once per machine, shared by every repository: python3 ~/.bir/tools/bir.py <command>.

Commands:

- `install [--harness claude,opencode] [--force]` — renders each agent into the harness's user agents directory
  (`~/.claude/agents/`, `~/.config/opencode/agents/`) and links each kit skill into its user skills directory
  (`~/.claude/skills/<skill>`, `~/.config/opencode/skills/<skill>` → `~/.bir/kit/skills/<skill>`). Without
  `--harness`, every harness whose config directory exists. A path that exists and bir did not create is never
  overwritten: the install stops and names it, unless `--force`, which moves it aside to `<path>.pre-bir`.
- `update [--channel release|main] [--version vX.Y.Z] [--force]` — moves this checkout to the newest release tag
  (`release`, the default), the tip of `main`, or the release `--version` names, then installs again (`--force` as for
  `install`). A change reaches every repository on the machine only when it is tagged.
- `uninstall` — removes what the install created, and nothing else; with it the `bir` command `install.sh` wrote.
- `doctor [project]` — the kit version, what is installed and current, the third-party skills the agents need, and,
  given a project, the kit check on it (`kit/scripts/check_kit.py`).
- `init <project>` — writes `.agents/project-profile.yaml` from the template, and the `AGENTS.md` / `CLAUDE.md`
  instructions pair, where missing.

The checkout must live at `~/.bir`, the path the prompts name; installed elsewhere, `install` links `~/.bir` to it.
`install.sh`, at the repository root, is the one-line install and update: it clones or updates `~/.bir` and writes a
`bir` command into `~/.local/bin`. What the install created is recorded in `~/.config/bir/installed.json`. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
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
}
# Third-party skills the agents load; `doctor` looks for each by name (README, *Required skills*).
REQUIRED_SKILLS = {
    "brainstorming": "obra/superpowers",
    "writing-plans": "obra/superpowers",
    "test-driven-development": "obra/superpowers",
    "verification-before-completion": "obra/superpowers",
    "grill-with-docs": "mattpocock/skills",
    "ux-journey-architect": "Cornjebus/neo-user-journey",
    "power-design": "ItsssssJack/power-design",
    "impeccable": "pbakaus/impeccable",
}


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
        "opencode": {"root": config_home() / "opencode", "agents": config_home() / "opencode/agents",
                     "skills": config_home() / "opencode/skills"},
    }


def kit_version() -> str:
    return (KIT / "VERSION").read_text().strip()


# --- agent sources -------------------------------------------------------------------------------------------------


def parse_source(path: Path) -> dict:
    """The neutral frontmatter (`name`, `description`, `subagent_only`, `permissions`) and the body of an agent source."""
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
    unknown = set(fields) - {"name", "description", "subagent_only"}
    if unknown:
        raise ValueError(f"{path}: frontmatter keys not in the neutral format: {sorted(unknown)}")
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
    actions = []
    for action in CLAUDE_TOOLS:
        mine = [rule for rule in rules if rule.get("action") == action]
        if any(r.get("resource") == "*" and r.get("effect") == "deny" for r in mine) and not any(
            r.get("effect") == "allow" for r in mine
        ):
            actions.append(action)
    return actions


def _header(name: str) -> str:
    return f"# Installed by bir {kit_version()} from ~/.bir/kit/agents/{name}.md: edit the source, then `bir.py install`."


def render(agent: dict, harness: str) -> str:
    fields = agent["fields"]
    lines = ["---", _header(fields["name"]), f"name: {fields['name']}", f"description: {fields['description']}"]
    if harness == "opencode":
        lines.append(f"mode: {'subagent' if fields.get('subagent_only') == 'true' else 'all'}")
        if agent["permissions"]:
            lines.append("permissions:")
            lines.extend(agent["permissions"])
        return "\n".join(lines).rstrip("\n") + "\n---\n" + agent["body"]
    tools = [tool for action in denied_outright(agent["rules"]) for tool in CLAUDE_TOOLS[action]]
    if tools:
        lines.append(f"disallowedTools: {', '.join(tools)}")
    return "\n".join(lines) + "\n---\n" + agent["body"]


# --- install ---------------------------------------------------------------------------------------------------------


def read_manifest() -> dict:
    if manifest_path().exists():
        return json.loads(manifest_path().read_text())
    return {"version": None, "files": {}, "links": {}}


def planned(selected: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    """What an install creates: (rendered file path -> text, symlink path -> target)."""
    files, links = {}, {}
    dirs = harnesses()
    for harness in selected:
        for source in agent_sources():
            files[str(dirs[harness]["agents"] / source.name)] = render(parse_source(source), harness)
        for skill in kit_skills():
            links[str(dirs[harness]["skills"] / skill.name)] = str(home_link() / "kit/skills" / skill.name)
    return files, links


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
    manifest = read_manifest()
    files, links = planned(selected)
    foreign = [
        path for path in list(files) + list(links)
        if (Path(path).exists() or Path(path).is_symlink()) and not _claimed(Path(path), manifest)
        and not (path in links and Path(path).is_symlink() and os.readlink(path) == links[path])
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
        Path(path).write_text(text, encoding="utf-8")
    for path, target in links.items():
        link = Path(path)
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink():
            link.unlink()
        link.symlink_to(target, target_is_directory=True)
    manifest_path().parent.mkdir(parents=True, exist_ok=True)
    manifest_path().write_text(json.dumps({"version": kit_version(), "harnesses": selected, "files": {p: "" for p in files},
                                    "links": links}, indent=2, sort_keys=True) + "\n")
    print(f"installed bir {kit_version()} for {', '.join(selected)}: {len(files)} agents, {len(links)} skill links")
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
    print(f"removed {len(manifest['files'])} agents and {len(manifest['links'])} skill links")
    return 0


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(BIR), *args], capture_output=True, text=True)


def update(channel: str, selected: list[str], force: bool = False, version: str | None = None) -> int:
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
    return install(selected or read_manifest().get("harnesses") or detected(), force)


def detected() -> list[str]:
    return [name for name, dirs in harnesses().items() if dirs["root"].exists()]


# --- doctor and init -------------------------------------------------------------------------------------------------


def _skill_present(name: str) -> bool:
    roots = [dirs["skills"] for dirs in harnesses().values()] + [Path.home() / ".claude/plugins"]
    for root in roots:
        if not root.exists():
            continue
        if (root / name / "SKILL.md").exists():
            return True
        if root.name == "plugins" and any(root.glob(f"**/skills/{name}/SKILL.md")):
            return True
    return False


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
    missing = [name for name in REQUIRED_SKILLS if not _skill_present(name)]
    for name in missing:
        print(f"missing skill: {name} (github.com/{REQUIRED_SKILLS[name]}; see the README, Required skills)")
    problems += len(missing)
    if project is not None:
        spec = __import__("importlib.util").util.spec_from_file_location("check_kit", KIT / "scripts/check_kit.py")
        check_kit = __import__("importlib.util").util.module_from_spec(spec)
        spec.loader.exec_module(check_kit)
        findings = check_kit.main(project.resolve(), BIR)
        for finding in findings:
            print(f"project: {finding}")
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
    print("next: fill in every CHANGE ME in .agents/project-profile.yaml, then `bir.py doctor <project>`")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Install the bir agent kit once per machine.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("install", "update"):
        command = sub.add_parser(name)
        command.add_argument("--harness", help="comma-separated: claude, opencode (default: those configured here)")
        command.add_argument("--force", action="store_true", help="move aside paths bir did not create")
        if name == "update":
            command.add_argument("--channel", choices=["release", "main"], default="release")
            command.add_argument("--version", help="a release tag, e.g. v0.2.0, instead of the newest")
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
        selected = selected or detected()
        if not selected:
            print("no harness configured here (~/.claude or ~/.config/opencode); pass --harness")
            return 1
        return install(selected, args.force)
    if args.command == "update":
        return update(args.channel, selected, args.force, args.version)
    if args.command == "uninstall":
        return uninstall()
    if args.command == "doctor":
        return doctor(args.project)
    return init(args.project)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
