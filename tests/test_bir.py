"""Tests for tools/bir.py: install, update, uninstall, init and doctor, against a scratch home directory."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


class ScratchHome(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "home"
        (self.home / ".claude").mkdir(parents=True)
        (self.home / ".config/opencode").mkdir(parents=True)
        self.env = {**os.environ, "HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home / ".config")}
        self.checkout = BIR

    def tearDown(self):
        self._tmp.cleanup()

    def bir(self, *args, checkout=None):
        script = (checkout or self.checkout) / "tools/bir.py"
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, env=self.env)

    def manifest(self):
        return json.loads((self.home / ".config/bir/installed.json").read_text())

    def _origin(self):
        origin = Path(self._tmp.name) / "origin"
        shutil.copytree(BIR, origin, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        _git(origin, "init", "-q", "-b", "main")
        _git(origin, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "seed")
        (origin / "kit/VERSION").write_text("0.2.0\n")
        _git(origin, "add", "-A")
        _git(origin, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "v0.2.0")
        _git(origin, "tag", "v0.2.0")
        (origin / "kit/VERSION").write_text("0.2.1\n")
        _git(origin, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-am", "v0.2.1")
        _git(origin, "tag", "v0.2.1")
        return origin


class BirTest(ScratchHome):
    def test_install_renders_agents_and_links_skills_for_both_harnesses(self):
        result = self.bir("install")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(BIR, (self.home / ".bir").resolve())
        claude = (self.home / ".claude/agents/designer.md").read_text()
        self.assertIn("disallowedTools: Agent, AskUserQuestion\n", claude)
        self.assertNotIn("\nmodel:", claude.split("\n---\n", 1)[0])
        opencode = (self.home / ".config/opencode/agents/designer.md").read_text()
        self.assertIn("mode: subagent\n", opencode)
        self.assertIn("permissions:\n", opencode)
        link = self.home / ".claude/skills/story"
        self.assertEqual(str(self.home / ".bir/kit/skills/story"), os.readlink(link))
        self.assertTrue((link / "SKILL.md").exists())
        self.assertTrue((self.home / ".config/opencode/skills/ship-sprint/SKILL.md").exists())
        self.assertEqual(["claude", "opencode"], self.manifest()["harnesses"])

    def test_install_one_harness(self):
        self.assertEqual(0, self.bir("install", "--harness", "claude").returncode)
        self.assertTrue((self.home / ".claude/agents/developer.md").exists())
        self.assertFalse((self.home / ".config/opencode/agents").exists())

    def test_reinstall_is_idempotent(self):
        self.bir("install")
        result = self.bir("install")
        self.assertEqual(0, result.returncode, result.stdout)

    def test_a_skill_of_yours_is_never_overwritten(self):
        mine = self.home / ".claude/skills/prd"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine\n")
        result = self.bir("install")
        self.assertEqual(1, result.returncode)
        self.assertIn(str(mine), result.stdout)
        self.assertEqual("mine\n", (mine / "SKILL.md").read_text())
        self.assertFalse((self.home / ".claude/agents/developer.md").exists())

    def test_force_moves_yours_aside(self):
        mine = self.home / ".claude/skills/prd"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine\n")
        self.assertEqual(0, self.bir("install", "--force").returncode)
        self.assertEqual("mine\n", (self.home / ".claude/skills/prd.pre-bir/SKILL.md").read_text())
        self.assertTrue(os.readlink(mine).endswith("kit/skills/prd"))

    def test_uninstall_removes_only_what_bir_created(self):
        self.bir("install")
        mine = self.home / ".claude/agents/mine.md"
        mine.write_text("mine\n")
        self.assertEqual(0, self.bir("uninstall").returncode)
        self.assertFalse((self.home / ".claude/agents/developer.md").exists())
        self.assertFalse((self.home / ".claude/skills/story").is_symlink())
        self.assertTrue(mine.exists())
        self.assertFalse((self.home / ".bir").exists())

    def test_an_agent_dropped_from_the_kit_is_removed(self):
        self.bir("install")
        path = self.home / ".claude/agents/retired.md"
        path.write_text("old\n")
        manifest = self.manifest()
        manifest["files"][str(path)] = ""
        (self.home / ".config/bir/installed.json").write_text(json.dumps(manifest))
        self.assertEqual(0, self.bir("install").returncode)
        self.assertFalse(path.exists())

    def test_init_then_doctor_a_project(self):
        project = Path(self._tmp.name) / "project"
        project.mkdir()
        self.assertEqual(0, self.bir("init", str(project)).returncode)
        self.assertEqual("@AGENTS.md\n", (project / "CLAUDE.md").read_text())
        self.assertTrue((project / ".agents/project-profile.yaml").exists())
        self.bir("install")
        result = self.bir("doctor", str(project))
        self.assertIn(f"project: {project.resolve()} — clean", result.stdout)
        self.assertIn("missing skill: grill-with-docs", result.stdout)

    def test_doctor_flags_a_shadowing_project_copy(self):
        project = Path(self._tmp.name) / "project"
        project.mkdir()
        self.bir("init", str(project))
        (project / ".claude/agents").mkdir(parents=True)
        (project / ".claude/agents/developer.md").write_text("---\nname: developer\n---\n")
        self.assertIn("shadows the shared kit", self.bir("doctor", str(project)).stdout)

    def _release_repo(self):
        """A bir origin with releases v0.2.0 and v0.2.1, built from this working tree, and a clone of it at v0.2.0."""
        origin = self._origin()
        clone = self.home / ".bir"
        subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True)
        _git(clone, "checkout", "-q", "v0.2.0")
        return clone

    def test_update_moves_to_the_newest_release_and_reinstalls(self):
        clone = self._release_repo()
        self.assertEqual(0, self.bir("install", checkout=clone).returncode)
        result = self.bir("update", checkout=clone)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("0.2.0 -> 0.2.1", result.stdout)
        self.assertEqual("0.2.1", self.manifest()["version"])

    def test_update_refuses_a_checkout_with_local_changes(self):
        clone = self._release_repo()
        (clone / "kit/VERSION").write_text("9.9.9\n")
        result = self.bir("update", checkout=clone)
        self.assertEqual(1, result.returncode)
        self.assertIn("local changes", result.stdout)


class InstallScriptTest(ScratchHome):
    """install.sh, run by the system bash (3.2 on macOS) against a local origin, as `curl … | bash` would."""

    def setUp(self):
        super().setUp()
        self.origin = self._origin()
        self.bin = self.home / ".local/bin"
        self.env = {**self.env, "BIR_REPO": str(self.origin), "PATH": f"{self.bin}:{os.environ['PATH']}"}

    def script(self, *args, **env):
        return subprocess.run(["/bin/bash", "-s", "--", *args], input=(BIR / "install.sh").read_text(),
                              capture_output=True, text=True, env={**self.env, **env})

    def installed(self):
        return subprocess.run(["git", "-C", str(self.home / ".bir"), "describe", "--tags"],
                              capture_output=True, text=True).stdout.strip()

    def test_first_run_clones_the_newest_release_installs_and_writes_the_bir_command(self):
        result = self.script()
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual("v0.2.1", self.installed())
        self.assertEqual("0.2.1", self.manifest()["version"])
        self.assertTrue((self.home / ".claude/skills/story/SKILL.md").exists())
        self.assertIn("kit: bir 0.2.1", result.stdout)
        shim = subprocess.run(["bir", "doctor"], capture_output=True, text=True, env=self.env)
        self.assertIn("installed: 0.2.1", shim.stdout)

    def test_a_pinned_version_then_a_plain_run_updates(self):
        self.assertEqual(0, self.script(BIR_VERSION="v0.2.0").returncode)
        self.assertEqual("v0.2.0", self.installed())
        result = self.script()
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("0.2.0 -> 0.2.1", result.stdout)
        self.assertEqual("0.2.1", self.manifest()["version"])

    def test_a_pinned_version_moves_an_existing_install_back(self):
        self.script()
        result = self.script(BIR_VERSION="v0.2.0")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual("v0.2.0", self.installed())
        self.assertEqual("0.2.0", self.manifest()["version"])

    def test_arguments_reach_the_installer(self):
        self.assertEqual(0, self.script("--harness", "claude").returncode)
        self.assertEqual(["claude"], self.manifest()["harnesses"])

    def test_an_unknown_version_fails(self):
        result = self.script(BIR_VERSION="v9.9.9")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("no release v9.9.9", result.stderr)

    def test_a_linked_bir_home_is_refused(self):
        (self.home / ".bir").symlink_to(self.origin)
        result = self.script()
        self.assertEqual(1, result.returncode)
        self.assertIn("is a link", result.stderr)

    def test_a_bir_command_of_yours_is_left_alone(self):
        self.bin.mkdir(parents=True)
        (self.bin / "bir").write_text("#!/bin/sh\necho mine\n")
        result = self.script()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("left it alone", result.stderr)
        self.assertEqual("#!/bin/sh\necho mine\n", (self.bin / "bir").read_text())

    def test_uninstall_removes_the_bir_command(self):
        self.script()
        self.assertEqual(0, subprocess.run(["bir", "uninstall"], capture_output=True, env=self.env).returncode)
        self.assertFalse((self.bin / "bir").exists())


if __name__ == "__main__":
    unittest.main()
