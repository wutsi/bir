"""Vendor the bir kit into a project: python3 <bir>/tools/sync.py <project-root> [--check] [--force].

Copies every file of kit/ into <project>/.agents/, writes .agents/kit.lock (the kit version and a sha256 per file),
creates the profile from the template when the project has none, links .claude/skills to .agents/skills, and renders
each harness's agents. It never touches the project's profile once it exists.

A kit file that differs from the hash the previous lock recorded was edited in the project: the sync stops and names
it, so a local change is never lost silently. Move the change into the kit, or pass --force to discard it. A file the
previous lock listed and the kit no longer has is deleted. --check writes nothing and exits 1 when the project is not
in sync with this kit checkout. Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
KIT = BIR / "kit"
TEMPLATE = BIR / "templates/project-profile.yaml"
LOCK_NAME = "kit.lock"
PROJECT_OWNED = {"project-profile.yaml", LOCK_NAME}
SOURCE = "https://github.com/wutsi/bir"


def file_hash(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def kit_files() -> dict[str, Path]:
    files = {}
    for path in sorted(KIT.rglob("*")):
        rel = path.relative_to(KIT).as_posix()
        if path.is_file() and path.name != ".DS_Store" and "__pycache__" not in rel and rel not in PROJECT_OWNED:
            files[rel] = path
    return files


def kit_version() -> tuple[str, str]:
    def git(*args: str) -> str:
        result = subprocess.run(["git", "-C", str(BIR), *args], capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else ""

    commit = git("rev-parse", "HEAD") or "unknown"
    version = git("describe", "--tags", "--always", "--dirty") or "unversioned"
    return version, commit


def read_lock(agents: Path) -> dict:
    path = agents / LOCK_NAME
    if not path.exists():
        return {"files": {}}
    return json.loads(path.read_text())


def plan(project: Path, force: bool) -> tuple[dict, list[str], list[str]]:
    """What the sync would do: (the new lock, the paths it changes, the locally edited files it refuses to touch)."""
    agents = project / ".agents"
    old = read_lock(agents).get("files", {})
    files = kit_files()
    version, commit = kit_version()
    lock = {"source": SOURCE, "version": version, "commit": commit, "files": {}}
    changes, edited = [], []
    for rel, source in files.items():
        digest = file_hash(source)
        lock["files"][rel] = digest
        target = agents / rel
        if target.exists() and file_hash(target) == digest:
            continue
        if target.exists() and rel in old and file_hash(target) != old[rel] and not force:
            edited.append(f".agents/{rel}")
        elif target.exists() and rel not in old and not force:
            edited.append(f".agents/{rel} (exists and was never synced)")
        changes.append(f".agents/{rel}")
    for rel in sorted(set(old) - set(files)):
        if (agents / rel).exists():
            changes.append(f".agents/{rel} (removed from the kit)")
    if not (agents / "project-profile.yaml").exists():
        changes.append(".agents/project-profile.yaml (from the template)")
    if (read_lock(agents).get("commit"), read_lock(agents).get("version")) != (commit, version):
        changes.append(f".agents/{LOCK_NAME}")
    return lock, changes, edited


def link_skills(project: Path) -> str | None:
    link = project / ".claude/skills"
    if link.is_symlink():
        return None if os.readlink(link) == "../.agents/skills" else f"{link}: points elsewhere; leave or fix it by hand"
    if link.exists():
        return f"{link}: a real directory; move its skills into .agents/skills and replace it with the symlink"
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to("../.agents/skills")
    return None


def apply(project: Path, lock: dict) -> list[str]:
    agents = project / ".agents"
    old = read_lock(agents).get("files", {})
    for rel in sorted(set(old) - set(lock["files"])):
        (agents / rel).unlink(missing_ok=True)
    for rel in lock["files"]:
        target = agents / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(KIT / rel, target)
    profile = agents / "project-profile.yaml"
    if not profile.exists():
        shutil.copy2(TEMPLATE, profile)
    (agents / LOCK_NAME).write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    notes = [note for note in [link_skills(project)] if note]
    render = subprocess.run(
        [sys.executable, str(agents / "scripts/render_agents.py")], cwd=project, capture_output=True, text=True
    )
    if render.returncode != 0:
        notes.append(f"render_agents.py failed: {render.stdout}{render.stderr}".strip())
    return notes


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Vendor the bir kit into a project's .agents/.")
    parser.add_argument("project", type=Path, help="the project's repository root")
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 when the project is out of sync")
    parser.add_argument("--force", action="store_true", help="overwrite kit files edited in the project")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    if not (project / ".git").exists():
        print(f"{project}: not a git repository root", file=sys.stderr)
        return 2
    lock, changes, edited = plan(project, args.force)
    if edited:
        print("Kit files edited in the project; move the change into the kit, or rerun with --force to discard it:")
        for path in edited:
            print(f"  {path}")
        return 1
    if args.check:
        for change in changes:
            print(f"out of sync: {change}")
        return 1 if changes else 0
    notes = apply(project, lock)
    print(f"synced bir {lock['version']} ({len(lock['files'])} files, {len(changes)} changed) into {project}")
    for note in notes:
        print(f"note: {note}")
    return 1 if notes else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
