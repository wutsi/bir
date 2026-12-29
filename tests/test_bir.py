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
sys.path.insert(0, str(BIR / "tools"))
import bir as bir_tool  # noqa: E402


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


class ScratchHome(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "home"
        (self.home / ".claude").mkdir(parents=True)
        (self.home / ".config/opencode").mkdir(parents=True)
        # BIR_SKILLS=0: an install or update in a test never runs the real `claude`, `npx` or `git clone`.
        self.env = {**os.environ, "HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home / ".config"),
                    "BIR_SKILLS": "0"}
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
    def test_version_prints_the_kit_version(self):
        result = self.bir("--version")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(f"bir {(BIR / 'kit/VERSION').read_text().strip()}\n", result.stdout)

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
        link = self.home / ".claude/skills/bir-story"
        self.assertEqual(str(self.home / ".agents/skills/bir-story"), os.readlink(link))
        self.assertEqual(str(self.home / ".bir/kit/skills/bir-story"), os.readlink(self.home / ".agents/skills/bir-story"))
        self.assertTrue((link / "SKILL.md").exists())
        self.assertTrue((self.home / ".agents/skills/bir-ship/SKILL.md").exists())
        self.assertFalse(os.path.lexists(self.home / ".agents/skills/bir-ship-sprint"))
        self.assertTrue((self.home / ".bir/kit/playbooks/ship-sprint/steps.md").exists())
        self.assertFalse((self.home / ".config/opencode/skills").exists())
        self.assertEqual(["claude", "opencode"], self.manifest()["harnesses"])

    def test_the_reviewer_loses_its_edit_tools_but_keeps_its_shell(self):
        # WORKFLOW.md, *How the limits hold*: the reviewer's edit tools are blocked on Claude Code, its shell is not.
        self.assertEqual(0, self.bir("install").returncode)
        header = (self.home / ".claude/agents/reviewer.md").read_text().split("\n---\n", 1)[0]
        self.assertTrue(header.endswith("\ndisallowedTools: Edit, Write, NotebookEdit"), header)

    def keys(self, path):
        header = (self.home / path).read_text().split("\n---\n", 1)[0].split("\n")[1:]
        return [line.partition(":")[0] for line in header if line[0] not in " #"]

    def test_each_harness_gets_a_file_with_only_the_keys_it_knows(self):
        # OpenCode before 2.2 reads a file with one unknown key (`name`, `disallowedTools`) as version 1, and drops
        # `permissions`: the agent then has no limit.
        self.assertEqual(0, self.bir("install").returncode)
        names = {path.stem for path in (BIR / "kit/agents").glob("*.md")} - {"README"}
        self.assertEqual(names, {path.stem for path in (self.home / ".config/opencode/agents").glob("*.md")})
        for name in names:
            self.assertEqual(["description", "mode", "permissions"], self.keys(f".config/opencode/agents/{name}.md"), name)
            self.assertLessEqual({"name", "description"}, set(self.keys(f".claude/agents/{name}.md")), name)
            self.assertLessEqual(set(self.keys(f".claude/agents/{name}.md")), {"name", "description", "disallowedTools"}, name)
            for folder in (".claude/agents", ".config/opencode/agents"):
                self.assertFalse((self.home / folder / f"{name}.md").is_symlink(), name)
        self.assertFalse((self.home / ".agents/agents").exists())

    def test_a_description_is_quoted(self):
        # The reviewer's holds `edits: `, which plain YAML reads as a second key: the whole file is then invalid.
        self.assertEqual(0, self.bir("install").returncode)
        source = (BIR / "kit/agents/reviewer.md").read_text().split("\ndescription: ", 1)[1].split("\n", 1)[0]
        for folder in (".claude/agents", ".config/opencode/agents"):
            text = (self.home / folder / "reviewer.md").read_text()
            self.assertEqual(source, json.loads(text.split("\ndescription: ", 1)[1].split("\n", 1)[0]), folder)

    def test_both_harnesses_get_the_same_prompt(self):
        self.assertEqual(0, self.bir("install").returncode)
        bodies = {(self.home / folder / "developer.md").read_text().split("\n---\n", 1)[1]
                  for folder in (".claude/agents", ".config/opencode/agents")}
        self.assertEqual(1, len(bodies))

    def test_a_shell_limited_to_a_list_is_no_shell_on_claude_code(self):
        # Claude Code cannot hold a command list: an open shell would be the alternative.
        rules = [{"action": "shell", "resource": "*", "effect": "deny"},
                 {"action": "shell", "resource": "sleep *", "effect": "allow"},
                 {"action": "edit", "resource": "*", "effect": "deny"},
                 {"action": "edit", "resource": "*DESIGN.md", "effect": "allow"}]
        self.assertEqual(["shell"], bir_tool.denied_outright(rules))
        rules[0]["effect"], rules[1]["effect"] = "allow", "deny"
        self.assertEqual([], bir_tool.denied_outright(rules))

    def test_bir_is_a_main_agent_that_can_only_dispatch(self):
        self.assertEqual(0, self.bir("install").returncode)
        header = (self.home / ".claude/agents/bir.md").read_text().split("\n---\n", 1)[0]
        self.assertIn("\ndisallowedTools: Edit, Write, NotebookEdit, Bash, Skill", header)
        opencode = (self.home / ".config/opencode/agents/bir.md").read_text().split("\n---\n", 1)[0]
        self.assertIn("\nmode: primary\n", opencode)
        # A sprint's commands: OpenCode holds the list, and Claude Code, which cannot, gives no shell at all.
        self.assertIn('  - action: shell\n    resource: "python3 ~/.bir/kit/scripts/sprint.py *"\n    effect: allow', opencode)

    def test_every_agent_but_bir_is_a_subagent(self):
        self.assertEqual(0, self.bir("install").returncode)
        modes = {}
        for path in (self.home / ".config/opencode/agents").glob("*.md"):
            header = path.read_text().split("\n---\n", 1)[0]
            modes[path.stem] = [line for line in header.split("\n") if line.startswith("mode:")]
        self.assertEqual(["mode: primary"], modes.pop("bir"))
        self.assertIn("designer", modes)
        self.assertEqual({name: ["mode: subagent"] for name in modes}, modes)

    def test_only_the_product_may_edit_the_glossary(self):
        self.assertEqual(0, self.bir("install").returncode)
        rule = '  - action: edit\n    resource: "*GLOSSARY.md"\n    effect: allow\n'
        agents = (self.home / ".config/opencode/agents").glob("*.md")
        self.assertEqual(["product"], [path.stem for path in agents if rule in path.read_text()])

    def test_each_project_document_has_one_owner_that_may_edit_it(self):
        self.assertEqual(0, self.bir("install").returncode)
        agents = list((self.home / ".config/opencode/agents").glob("*.md"))
        for document, owner in (("PRODUCT.md", "product"), ("DESIGN.md", "designer")):
            rule = f'  - action: edit\n    resource: "*{document}"\n    effect: allow\n'
            self.assertEqual([owner], [path.stem for path in agents if rule in path.read_text()], document)

    def test_the_product_launches_no_subagent(self):
        self.assertEqual(0, self.bir("install").returncode)
        header = (self.home / ".claude/agents/product.md").read_text().split("\n---\n", 1)[0]
        self.assertIn("\ndisallowedTools: Agent", header)

    def test_one_harness_gets_its_own_file_alone(self):
        self.assertEqual(0, self.bir("install", "--harness", "opencode").returncode)
        self.assertTrue((self.home / ".config/opencode/agents/developer.md").is_file())
        self.assertFalse((self.home / ".claude/agents/developer.md").exists())

    def test_the_shared_files_and_links_of_an_older_bir_are_replaced(self):
        self.assertEqual(0, self.bir("install").returncode)
        manifest = self.manifest()
        shared = self.home / ".agents/agents/developer.md"
        shared.parent.mkdir(parents=True)
        shared.write_text("one file for every harness\n")
        manifest["files"] = {str(shared): ""}
        for folder in (".claude/agents", ".config/opencode/agents"):
            link = self.home / folder / "developer.md"
            link.unlink()
            link.symlink_to(shared)
            manifest["links"][str(link)] = str(shared)
            for path in (self.home / folder).glob("*.md"):
                if not path.is_symlink():
                    path.unlink()
        (self.home / ".config/bir/installed.json").write_text(json.dumps(manifest))
        result = self.bir("install")
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertFalse(shared.exists())
        for folder in (".claude/agents", ".config/opencode/agents"):
            path = self.home / folder / "developer.md"
            self.assertFalse(path.is_symlink())
            self.assertIn("# Story developer", path.read_text())

    def test_an_agent_file_you_replaced_with_a_link_is_never_written_through(self):
        self.assertEqual(0, self.bir("install").returncode)
        mine, path = self.home / "mine.md", self.home / ".claude/agents/developer.md"
        mine.write_text("mine\n")
        path.unlink()
        path.symlink_to(mine)
        self.assertEqual(0, self.bir("install").returncode)
        self.assertEqual("mine\n", mine.read_text())
        self.assertFalse(path.is_symlink())

    def test_two_harnesses_on_one_agents_folder_are_refused(self):
        (self.home / ".claude/agents").mkdir()
        (self.home / ".config/opencode/agents").symlink_to(self.home / ".claude/agents")
        result = self.bir("install")
        self.assertEqual(1, result.returncode, result.stdout)
        self.assertIn("are the same folder", result.stdout)
        self.assertEqual([], list((self.home / ".claude/agents").iterdir()))

    def test_an_upgrade_removes_an_agent_the_kit_no_longer_has(self):
        self.assertEqual(0, self.bir("install").returncode)
        manifest = self.manifest()
        old = self.home / ".claude/agents/presenter.md"
        old.write_text("an agent from an older kit\n")
        manifest["files"][str(old)] = ""
        (self.home / ".config/bir/installed.json").write_text(json.dumps(manifest))
        self.assertEqual(0, self.bir("install").returncode)
        self.assertFalse(old.exists())

    def test_uninstall_removes_the_rendered_agents(self):
        self.bir("install")
        self.bir("uninstall")
        for folder in (".claude/agents", ".config/opencode/agents"):
            self.assertFalse((self.home / folder / "developer.md").exists())

    def test_opencode_alone_links_the_skills_into_the_shared_folder_only(self):
        self.assertEqual(0, self.bir("install", "--harness", "opencode").returncode)
        self.assertTrue((self.home / ".agents/skills/bir-story/SKILL.md").exists())
        self.assertFalse((self.home / ".claude/skills/bir-story").exists())

    def test_claude_alone_links_the_skills_into_both_folders(self):
        self.assertEqual(0, self.bir("install", "--harness", "claude").returncode)
        self.assertTrue((self.home / ".agents/skills/bir-story/SKILL.md").exists())
        self.assertTrue((self.home / ".claude/skills/bir-story/SKILL.md").exists())

    def legacy(self, name):
        return self.home / ".config/opencode/skills" / name

    def clone_into(self, path, origin):
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text("x")
        _git(path, "init", "-q")
        _git(path, "remote", "add", "origin", origin)

    def test_install_takes_birs_links_out_of_the_old_opencode_folder(self):
        self.legacy("bir-story").parent.mkdir(parents=True)
        self.legacy("bir-story").symlink_to(self.home / ".bir/kit/skills/bir-story")
        result = self.bir("install")
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertFalse(self.legacy("bir-story").is_symlink())
        self.assertIn("removed", result.stdout)

    def test_install_takes_a_link_with_an_old_skill_name_out_of_the_old_opencode_folder(self):
        self.legacy("story").parent.mkdir(parents=True)
        self.legacy("story").symlink_to(self.home / ".bir/kit/skills/story")
        self.assertEqual(0, self.bir("install").returncode)
        self.assertFalse(self.legacy("story").is_symlink())

    def test_install_moves_a_skill_bir_cloned_into_the_shared_folder(self):
        self.clone_into(self.legacy("power-design"), "https://github.com/ItsssssJack/power-design.git")
        result = self.bir("install")
        self.assertIn("moved", result.stdout)
        self.assertFalse(self.legacy("power-design").exists())
        self.assertTrue((self.home / ".agents/skills/power-design/SKILL.md").exists())

    def test_a_cloned_skill_already_in_the_shared_folder_is_removed_from_the_old_one(self):
        self.clone_into(self.legacy("power-design"), "https://github.com/ItsssssJack/power-design")
        (self.home / ".agents/skills/power-design").mkdir(parents=True)
        self.bir("install")
        self.assertFalse(self.legacy("power-design").exists())
        self.assertTrue((self.home / ".agents/skills/power-design").exists())

    def test_a_clone_in_claudes_folder_moves_to_the_shared_one_and_is_linked(self):
        self.clone_into(self.home / ".claude/skills/power-design", "https://github.com/ItsssssJack/power-design.git")
        result = self.bir("install")
        self.assertEqual(0, result.returncode, result.stdout)
        shared = self.home / ".agents/skills/power-design"
        self.assertTrue((shared / ".git").is_dir())
        self.assertEqual(str(shared), os.readlink(self.home / ".claude/skills/power-design"))

    def test_an_old_direct_link_of_bir_in_claudes_folder_is_repointed(self):
        (self.home / ".claude/skills").mkdir(parents=True)
        (self.home / ".claude/skills/bir-story").symlink_to(self.home / ".bir/kit/skills/bir-story")
        self.assertEqual(0, self.bir("install").returncode)
        self.assertEqual(str(self.home / ".agents/skills/bir-story"), os.readlink(self.home / ".claude/skills/bir-story"))

    def test_your_own_skills_in_the_old_opencode_folder_stay(self):
        self.clone_into(self.legacy("power-design"), "https://github.com/someone/fork-of-power-design.git")
        (self.legacy("mine")).mkdir()
        (self.legacy("mine/SKILL.md")).write_text("x")
        self.bir("install")
        self.assertTrue(self.legacy("power-design/SKILL.md").exists())
        self.assertTrue(self.legacy("mine/SKILL.md").exists())

    def test_install_one_harness(self):
        self.assertEqual(0, self.bir("install", "--harness", "claude").returncode)
        self.assertTrue((self.home / ".claude/agents/developer.md").exists())
        self.assertFalse((self.home / ".config/opencode/agents").exists())

    def test_reinstall_is_idempotent(self):
        self.bir("install")
        result = self.bir("install")
        self.assertEqual(0, result.returncode, result.stdout)

    def test_reinstall_removes_the_link_of_a_skill_the_kit_dropped(self):
        self.assertEqual(0, self.bir("install").returncode)
        old = self.home / ".claude/skills/prd-to-story"
        old.symlink_to(self.home / ".bir/kit/skills/prd-to-story", target_is_directory=True)
        manifest = self.manifest()
        manifest["links"][str(old)] = str(self.home / ".bir/kit/skills/prd-to-story")
        (self.home / ".config/bir/installed.json").write_text(json.dumps(manifest))
        result = self.bir("install")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertFalse(old.is_symlink())
        self.assertNotIn(str(old), self.manifest()["links"])
        self.assertTrue((self.home / ".claude/skills/bir-slice/SKILL.md").exists())

    def test_a_skill_of_yours_without_the_prefix_does_not_collide(self):
        mine = self.home / ".claude/skills/prd"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine\n")
        self.assertEqual(0, self.bir("install").returncode)
        self.assertEqual("mine\n", (mine / "SKILL.md").read_text())
        self.assertTrue((self.home / ".claude/skills/bir-prd/SKILL.md").exists())

    def test_a_skill_of_yours_is_never_overwritten(self):
        mine = self.home / ".claude/skills/bir-prd"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine\n")
        result = self.bir("install")
        self.assertEqual(1, result.returncode)
        self.assertIn(str(mine), result.stdout)
        self.assertEqual("mine\n", (mine / "SKILL.md").read_text())
        self.assertFalse((self.home / ".claude/agents/developer.md").exists())

    def test_force_moves_yours_aside(self):
        mine = self.home / ".claude/skills/bir-prd"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine\n")
        self.assertEqual(0, self.bir("install", "--force").returncode)
        self.assertEqual("mine\n", (self.home / ".claude/skills/bir-prd.pre-bir/SKILL.md").read_text())
        self.assertEqual(str(self.home / ".agents/skills/bir-prd"), os.readlink(mine))

    def test_uninstall_removes_only_what_bir_created(self):
        self.bir("install")
        mine = self.home / ".claude/agents/mine.md"
        mine.write_text("mine\n")
        self.assertEqual(0, self.bir("uninstall").returncode)
        self.assertFalse((self.home / ".claude/agents/developer.md").exists())
        self.assertFalse((self.home / ".claude/skills/bir-story").is_symlink())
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
        self.assertIn("missing skill: grilling for", result.stdout)

    def test_init_prepares_a_repository_for_records(self):
        project = Path(self._tmp.name) / "project"
        project.mkdir()
        _git(project, "init", "-q")
        _git(project, "remote", "add", "origin", "https://example.com/o/r.git")
        (project / ".gitignore").write_text("node_modules/")
        self.assertEqual(0, self.bir("init", str(project)).returncode)
        self.assertEqual("node_modules/\n.bir/\n", (project / ".gitignore").read_text())
        fetch = subprocess.run(["git", "-C", str(project), "config", "--get-all", "remote.origin.fetch"],
                               capture_output=True, text=True).stdout.split()
        self.assertIn("^refs/heads/bir", fetch)
        self.assertIn("^refs/heads/demo", fetch)
        self.bir("init", str(project))  # twice changes nothing
        self.assertEqual("node_modules/\n.bir/\n", (project / ".gitignore").read_text())
        fetch = subprocess.run(["git", "-C", str(project), "config", "--get-all", "remote.origin.fetch"],
                               capture_output=True, text=True).stdout.split()
        self.assertEqual(1, fetch.count("^refs/heads/bir"))
        self.assertEqual(1, fetch.count("^refs/heads/demo"))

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
        self.assertTrue((self.home / ".claude/skills/bir-story/SKILL.md").exists())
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

    def _stubbed(self):
        stubs = Path(self._tmp.name) / "stubs"
        stubs.mkdir(exist_ok=True)
        for name in ("claude", "npx"):
            (stubs / name).write_text(STUB)
            (stubs / name).chmod(0o755)
        # git: a clone from the network is faked, everything else is the real git the install needs.
        (stubs / "git").write_text(GIT_STUB.replace("REAL_GIT", shutil.which("git")))
        (stubs / "git").chmod(0o755)
        log = Path(self._tmp.name) / "stub.log"
        return {"PATH": f"{stubs}:{self.env['PATH']}", "STUB_LOG": str(log), "BIR_SKILLS": "1"}, log

    def test_the_skills_are_installed_without_being_asked(self):
        env, log = self._stubbed()
        result = self.script("--harness", "claude", **env)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["claude"], self.manifest()["harnesses"])
        self.assertIn("claude plugin install superpowers@claude-plugins-official", log.read_text())
        self.assertIn("git clone --quiet https://github.com/Cornjebus/neo-user-journey.git", log.read_text())

    def test_an_update_through_the_script_installs_the_skills_too(self):
        env, log = self._stubbed()
        self.assertEqual(0, self.script("--harness", "claude", BIR_VERSION="v0.2.0", **env).returncode)
        log.write_text("")
        result = self.script(**env)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("0.2.0 -> 0.2.1", result.stdout)
        self.assertIn("claude plugin install superpowers@claude-plugins-official", log.read_text())

    def test_no_skills_through_the_script_installs_none(self):
        env, log = self._stubbed()
        self.assertEqual(0, self.script("--harness", "claude", "--no-skills", **env).returncode)
        self.assertNotIn("claude plugin", log.read_text() if log.exists() else "")

    def test_an_older_install_line_still_works(self):
        env, log = self._stubbed()
        result = self.script("--with-skills", "--yes", "--harness", "claude", **env)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("claude plugin install superpowers@claude-plugins-official", log.read_text())

    def test_no_skills_leaves_them_alone(self):
        env, log = self._stubbed()
        result = self.script("--no-skills", "--harness", "claude", **env)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertFalse(log.exists())

    def test_uninstall_removes_the_bir_command(self):
        self.script()
        self.assertEqual(0, subprocess.run(["bir", "uninstall"], capture_output=True, env=self.env).returncode)
        self.assertFalse((self.bin / "bir").exists())


STUB = """#!/bin/sh
echo "$(basename "$0") $*" >> "$STUB_LOG"
if [ "$(basename "$0")" = git ] && [ "$1" = clone ]; then
    for target; do :; done
    mkdir -p "$target" && touch "$target/SKILL.md"
fi
"""


GIT_STUB = """#!/bin/sh
if [ "$1" = clone ] && case "$*" in *https://*) true ;; *) false ;; esac; then
    echo "git $*" >> "$STUB_LOG"
    for target; do :; done
    mkdir -p "$target" && touch "$target/SKILL.md"
    exit 0
fi
exec REAL_GIT "$@"
"""


class StubbedTools(ScratchHome):
    """A scratch home with stub `claude`, `npx` and `git` commands that only log what they were asked."""

    def setUp(self):
        super().setUp()
        self.stubs = Path(self._tmp.name) / "stubs"
        self.stubs.mkdir()
        self.log = Path(self._tmp.name) / "stub.log"
        browsers = Path(self._tmp.name) / "ms-playwright"
        (browsers / "chromium-1").mkdir(parents=True)
        (browsers / "chromium-1/INSTALLATION_COMPLETE").touch()
        self.env = {**self.env, "PATH": f"{self.stubs}:/usr/bin:/bin", "STUB_LOG": str(self.log),
                    "PLAYWRIGHT_BROWSERS_PATH": str(browsers)}
        self.stub("playwright-cli")

    def stub(self, *names):
        for name in names:
            (self.stubs / name).write_text(STUB)
            (self.stubs / name).chmod(0o755)

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []


class SkillsTest(StubbedTools):
    """`bir skills`, with stub `claude`, `npx` and `git` commands that only log what they were asked."""

    def test_dry_run_lists_one_command_per_source_and_runs_none(self):
        self.stub("claude", "npx", "git")
        result = self.bir("skills", "--harness", "claude", "--dry-run")
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertIn("$ claude plugin install superpowers@claude-plugins-official", result.stdout)
        self.assertIn("install: $ npx impeccable@latest install --providers=claude --scope=global", result.stdout)
        self.assertIn(f"{self.home}/.agents/skills/power-design", result.stdout)
        self.assertEqual([], self.calls())

    def test_each_command_runs_without_asking(self):
        self.stub("claude", "npx", "git")
        self.bir("skills", "--harness", "claude")
        calls = self.calls()
        self.assertIn("claude plugin install superpowers@claude-plugins-official", calls)
        self.assertIn("claude plugin install mattpocock-skills@claude-plugins-official", calls)
        self.assertIn("npx impeccable@latest install --providers=claude --scope=global", calls)
        self.assertEqual(2, sum(c.startswith("git clone") for c in calls))
        self.assertTrue((self.home / ".agents/skills/ux-journey-architect/SKILL.md").exists())
        self.assertEqual(str(self.home / ".agents/skills/ux-journey-architect"),
                         os.readlink(self.home / ".claude/skills/ux-journey-architect"))

    def test_a_clone_in_the_shared_folder_only_gets_claudes_link(self):
        self.stub("claude", "npx", "git")
        shared = self.home / ".agents/skills/power-design"
        shared.mkdir(parents=True)
        (shared / "SKILL.md").write_text("x")
        result = self.bir("skills", "--harness", "claude")
        self.assertFalse(any(c.startswith("git clone") and "power-design" in c for c in self.calls()))
        self.assertEqual(str(shared), os.readlink(self.home / ".claude/skills/power-design"))
        self.assertIn("already in", result.stdout)

    def test_a_skill_of_yours_is_neither_installed_again_nor_updated(self):
        self.stub("claude", "npx", "git")
        (self.home / ".claude/skills/power-design").mkdir(parents=True)
        (self.home / ".claude/skills/power-design/SKILL.md").write_text("x")
        self.bir("skills", "--harness", "claude")
        self.assertFalse(any("power-design" in c for c in self.calls()))

    def test_present_skills_are_updated(self):
        self.stub("claude", "npx", "git")
        clone = self.home / ".agents/skills/power-design"
        (clone / ".git").mkdir(parents=True)
        (clone / "SKILL.md").write_text("x")
        (self.home / ".claude/skills").mkdir(parents=True, exist_ok=True)
        (self.home / ".claude/skills/power-design").symlink_to(clone)
        self.install_plugin("superpowers", "brainstorming", "writing-plans", "using-git-worktrees",
                            "subagent-driven-development", "executing-plans", "test-driven-development",
                            "verification-before-completion", "systematic-debugging")
        result = self.bir("skills", "--harness", "claude")
        calls = self.calls()
        self.assertIn(f"git -C {clone} pull --ff-only --quiet", calls)
        self.assertIn("claude plugin update superpowers@claude-plugins-official", calls)
        self.assertNotIn("claude plugin install superpowers@claude-plugins-official", calls)
        self.assertIn("update: $ claude plugin update", result.stdout)

    def test_a_missing_tool_is_skipped_and_named(self):
        self.stub("git")
        result = self.bir("skills", "--harness", "claude")
        self.assertEqual(1, result.returncode)
        self.assertIn("skipped, needs `claude`", result.stdout)
        self.assertIn("skipped, needs `npx`", result.stdout)

    def test_opencode_gets_its_manual_steps_and_reads_claude_skills(self):
        self.stub("claude", "npx", "git")
        (self.home / ".claude/skills/power-design").mkdir(parents=True)
        (self.home / ".claude/skills/power-design/SKILL.md").write_text("x")
        result = self.bir("skills", "--harness", "opencode", "--dry-run")
        self.assertIn("opencode: obra/superpowers — by hand (no `opencode --version`): add", result.stdout)
        self.assertIn("opencode: pbakaus/impeccable — by hand:", result.stdout)
        self.assertIn("$ npx skills@latest add mattpocock/skills --global --agent opencode --skill grilling --yes", result.stdout)
        self.assertNotIn("power-design", result.stdout)

    def install_plugin(self, plugin, *skills, nested=""):
        """A Claude Code plugin recorded in installed_plugins.json, with its skills under `skills/<nested>/<name>`."""
        root = self.home / f".claude/plugins/cache/claude-plugins-official/{plugin}/1.0.0"
        for name in skills:
            (root / "skills" / nested / name).mkdir(parents=True)
            (root / "skills" / nested / name / "SKILL.md").write_text("x")
        record = self.home / ".claude/plugins/installed_plugins.json"
        data = json.loads(record.read_text()) if record.exists() else {"version": 2, "plugins": {}}
        data["plugins"][f"{plugin}@claude-plugins-official"] = [{"scope": "user", "installPath": str(root)}]
        record.write_text(json.dumps(data))

    def opencode(self, version):
        (self.stubs / "opencode").write_text(f"#!/bin/sh\necho {version}\n")
        (self.stubs / "opencode").chmod(0o755)

    def config(self, name="opencode.json"):
        return self.home / ".config/opencode" / name

    def test_a_skill_nested_in_an_installed_plugin_counts(self):
        self.stub("claude", "npx", "git")
        self.install_plugin("mattpocock-skills", "grilling", nested="productivity")
        result = self.bir("skills", "--harness", "claude", "--dry-run")
        self.assertIn("update: $ claude plugin update mattpocock-skills@claude-plugins-official", result.stdout)

    def test_a_marketplace_copy_of_a_plugin_never_installed_does_not_count(self):
        self.stub("claude", "npx", "git")
        copy = self.home / ".claude/plugins/marketplaces/claude-plugins-official/plugins/superpowers/skills"
        (copy / "brainstorming").mkdir(parents=True)
        (copy / "brainstorming/SKILL.md").write_text("x")
        result = self.bir("skills", "--harness", "claude", "--dry-run")
        self.assertIn("install: $ claude plugin install superpowers@claude-plugins-official", result.stdout)

    def test_the_official_marketplace_is_added_before_a_plugin_install(self):
        self.stub("claude", "npx", "git")
        self.bir("skills", "--harness", "claude")
        calls = self.calls()
        add = calls.index("claude plugin marketplace add anthropics/claude-plugins-official")
        self.assertLess(add, calls.index("claude plugin install superpowers@claude-plugins-official"))

    def test_a_known_official_marketplace_is_not_added_again(self):
        self.stub("claude", "npx", "git")
        (self.home / ".claude/plugins").mkdir(parents=True, exist_ok=True)
        (self.home / ".claude/plugins/known_marketplaces.json").write_text('{"claude-plugins-official": {}}')
        self.bir("skills", "--harness", "claude")
        self.assertNotIn("claude plugin marketplace add anthropics/claude-plugins-official", self.calls())

    def test_opencode_2_gets_superpowers_in_plugins(self):
        self.opencode("2.1.0")
        result = self.bir("skills", "--harness", "opencode")
        self.assertIn("added superpowers@git+https://github.com/obra/superpowers.git to `plugins`", result.stdout)
        self.assertEqual({"plugins": ["superpowers@git+https://github.com/obra/superpowers.git"]},
                         json.loads(self.config().read_text()))

    def test_opencode_1_gets_superpowers_in_plugin(self):
        self.opencode("opencode 1.14.2")
        self.bir("skills", "--harness", "opencode")
        self.assertIn("plugin", json.loads(self.config().read_text()))

    def test_a_jsonc_config_keeps_its_comments_and_a_copy(self):
        self.opencode("2.1.0")
        original = '{\n  // my theme\n  "theme": "dark",\n  "plugins": ["other@1"], /* mine */\n}\n'
        self.config("opencode.jsonc").write_text(original)
        self.bir("skills", "--harness", "opencode")
        edited = self.config("opencode.jsonc").read_text()
        self.assertIn("// my theme", edited)
        self.assertIn("/* mine */", edited)
        self.assertIn('"plugins": ["superpowers@git+https://github.com/obra/superpowers.git", "other@1"]', edited)
        self.assertEqual(original, self.config("opencode.jsonc.pre-bir").read_text())
        self.assertFalse(self.config().exists())

    def test_a_config_without_the_key_gets_it_first(self):
        self.opencode("2.1.0")
        self.config().write_text('{"theme": "dark"}')
        self.bir("skills", "--harness", "opencode")
        config = json.loads(self.config().read_text())
        self.assertEqual("dark", config["theme"])
        self.assertEqual(["superpowers@git+https://github.com/obra/superpowers.git"], config["plugins"])

    def test_an_unreadable_config_is_left_alone_with_the_manual_step(self):
        self.opencode("2.1.0")
        self.config().write_text("{ not json")
        result = self.bir("skills", "--harness", "opencode")
        self.assertIn("by hand (", result.stdout)
        self.assertIn("does not parse", result.stdout)
        self.assertEqual("{ not json", self.config().read_text())

    def test_the_dry_run_writes_no_config(self):
        self.opencode("2.1.0")
        result = self.bir("skills", "--harness", "opencode", "--dry-run")
        self.assertIn("would add superpowers@git+https://github.com/obra/superpowers.git", result.stdout)
        self.assertFalse(self.config().exists())

    def test_superpowers_in_the_opencode_config_counts(self):
        (self.home / ".config/opencode/opencode.json").write_text(
            '{"plugins": ["superpowers@git+https://github.com/obra/superpowers.git"]}')
        result = self.bir("skills", "--harness", "opencode", "--dry-run")
        self.assertNotIn("obra/superpowers", result.stdout)

    def test_a_harness_found_by_its_command_alone(self):
        shutil.rmtree(self.home / ".config/opencode")
        self.stub("opencode")
        result = self.bir("install")
        self.assertIn("found: claude, opencode", result.stdout)
        self.assertTrue((self.home / ".config/opencode/agents/developer.md").exists())

    def test_no_harness_found(self):
        shutil.rmtree(self.home / ".config/opencode")
        shutil.rmtree(self.home / ".claude")
        result = self.bir("install")
        self.assertEqual(1, result.returncode)
        self.assertIn("no harness found", result.stdout)



class ToolsTest(StubbedTools):
    """The tools `bir skills` installs and `doctor` reports: `playwright-cli` and a browser for the designer."""

    def test_doctor_names_an_opencode_that_ignores_the_permissions(self):
        self.assertEqual(0, self.bir("install", "--harness", "opencode").returncode)
        for version, old in (("1.19.6", True), ("2.0.0", False), ("2.7.0", False)):
            (self.stubs / "opencode").write_text(f"#!/bin/sh\necho {version}\n")
            (self.stubs / "opencode").chmod(0o755)
            self.assertEqual(old, f"opencode {version}: the agents have no limits" in self.bir("doctor").stdout, version)

    def test_a_missing_playwright_cli_is_installed_with_npm(self):
        (self.stubs / "playwright-cli").unlink()
        self.stub("claude", "npx", "git", "npm")
        self.bir("skills", "--harness", "claude")
        self.assertIn("npm install --global @playwright/cli@latest", self.calls())

    def test_no_npm_skips_playwright_cli_and_names_npm(self):
        (self.stubs / "playwright-cli").unlink()
        self.stub("claude", "npx", "git")
        result = self.bir("skills", "--harness", "claude")
        self.assertEqual(1, result.returncode)
        self.assertIn("tool: playwright-cli — skipped, needs `npm`", result.stdout)

    def test_doctor_names_a_missing_playwright_cli(self):
        (self.stubs / "playwright-cli").unlink()
        result = self.bir("doctor")
        self.assertIn("missing tool: playwright-cli", result.stdout)

    def doctor_on_stubs_alone(self):
        """`doctor` with nothing on its PATH but the stubs: a CI runner has its own `gh` and `git` in /usr/bin."""
        env = {**self.env, "PATH": str(self.stubs)}
        return subprocess.run([sys.executable, str(BIR / "tools/bir.py"), "doctor"], capture_output=True, text=True,
                              env=env)

    def test_doctor_names_a_missing_gh(self):
        self.stub("git")
        result = self.doctor_on_stubs_alone()
        self.assertEqual(1, result.returncode)
        self.assertIn("missing tool: gh — every agent's issues, board, pull requests and reviews; install it:", result.stdout)
        self.assertNotIn("missing tool: git", result.stdout)

    def test_doctor_names_a_missing_git(self):
        self.stub("gh")
        result = self.doctor_on_stubs_alone()
        self.assertIn("missing tool: git — ", result.stdout)
        self.assertNotIn("missing tool: gh", result.stdout)

    def test_doctor_names_a_gh_without_a_login(self):
        (self.stubs / "gh").write_text("#!/bin/sh\nexit 1\n")
        (self.stubs / "gh").chmod(0o755)
        result = self.bir("doctor")
        self.assertEqual(1, result.returncode)
        self.assertIn("gh: not signed in — run `gh auth login`", result.stdout)

    def test_doctor_accepts_a_signed_in_gh(self):
        self.stub("gh")
        result = self.bir("doctor")
        self.assertIn("gh auth status", self.calls())
        self.assertNotIn("missing tool: gh", result.stdout)
        self.assertNotIn("gh: not signed in", result.stdout)

    def test_doctor_and_skills_never_ask_for_hurl(self):
        (self.stubs / "hurl").unlink(missing_ok=True)
        self.stub("claude", "npx", "git", "npm")
        self.assertNotIn("hurl", self.bir("doctor").stdout)
        self.assertNotIn("hurl", self.bir("skills", "--harness", "claude").stdout)

    def test_a_present_tool_is_not_installed_again(self):
        self.stub("claude", "npx", "git", "npm")
        self.bir("skills", "--harness", "claude")
        self.assertFalse(any(c.startswith(("npm ", "playwright-cli ", "brew ")) for c in self.calls()))


class OptionalToolsTest(StubbedTools):
    """`ffmpeg`, which only `bir-demo` uses: installed when Homebrew is there, and never a problem when it is not."""

    def setUp(self):
        super().setUp()
        (self.stubs / "basename").symlink_to(shutil.which("basename"))  # the stubs log their own name with it

    def only_stubs(self, *args):
        env = {**self.env, "PATH": str(self.stubs)}
        return subprocess.run([sys.executable, str(BIR / "tools/bir.py"), *args], capture_output=True, text=True, env=env)

    def test_a_missing_ffmpeg_is_installed_with_homebrew(self):
        self.stub("claude", "npx", "git", "npm", "brew")
        self.only_stubs("skills", "--harness", "claude")
        self.assertIn("brew install ffmpeg", self.calls())

    def test_a_dry_run_installs_no_ffmpeg(self):
        self.stub("claude", "npx", "git", "npm", "brew")
        result = self.only_stubs("skills", "--harness", "claude", "--dry-run")
        self.assertIn("optional tool: ffmpeg — install: $ brew install ffmpeg", result.stdout)
        self.assertNotIn("brew install ffmpeg", self.calls())

    def test_without_homebrew_the_command_is_given(self):
        self.stub("claude", "npx", "git", "npm")
        result = self.only_stubs("skills", "--harness", "claude", "--dry-run")
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertIn("optional tool: ffmpeg — by hand: `sudo apt install ffmpeg`", result.stdout)

    def test_a_present_ffmpeg_is_left_alone(self):
        self.stub("claude", "npx", "git", "npm", "brew", "ffmpeg")
        self.assertNotIn("ffmpeg", self.only_stubs("skills", "--harness", "claude").stdout)
        self.assertTrue(any(c.startswith("npx ") for c in self.calls()))
        self.assertFalse(any(c.startswith("brew ") for c in self.calls()))

    def test_doctor_notes_a_missing_ffmpeg_without_counting_it(self):
        self.stub("git", "gh")
        without = self.only_stubs("doctor")
        self.assertIn("optional tool missing: ffmpeg — ", without.stdout)
        self.stub("ffmpeg")
        present = self.only_stubs("doctor")
        self.assertNotIn("ffmpeg", present.stdout)
        self.assertEqual([l for l in without.stdout.splitlines() if "ffmpeg" not in l], present.stdout.splitlines())


class BrowserTest(unittest.TestCase):
    """Where `bir` looks for a browser: Chrome, or Playwright's Chromium cache."""

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("bir_tool", BIR / "tools/bir.py")
        self.bir = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.bir)
        self.bir.CHROME_PATHS, self.bir.CHROME_COMMANDS = [], []
        self._tmp = tempfile.TemporaryDirectory()
        self.cache = Path(self._tmp.name)
        self._env = dict(os.environ)
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(self.cache)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)
        self._tmp.cleanup()

    def test_no_chrome_and_no_chromium_is_missing(self):
        self.assertIn("browser", self.bir.missing_tools())

    def test_a_half_downloaded_chromium_does_not_count(self):
        (self.cache / "chromium-1234").mkdir()
        self.assertIn("browser", self.bir.missing_tools())

    def test_an_installed_playwright_chromium_counts(self):
        (self.cache / "chromium_headless_shell-1234").mkdir()
        (self.cache / "chromium_headless_shell-1234/INSTALLATION_COMPLETE").touch()
        self.assertNotIn("browser", self.bir.missing_tools())

    def test_chrome_counts(self):
        self.bir.CHROME_PATHS = [str(self.cache)]
        self.assertNotIn("browser", self.bir.missing_tools())

    def test_a_missing_browser_is_installed_through_playwright_cli(self):
        self.assertEqual(["playwright-cli", "install-browser", "chromium"], self.bir.REQUIRED_TOOLS["browser"]["install"])
        self.assertEqual(["playwright-cli", "browser"], list(self.bir.REQUIRED_TOOLS))

if __name__ == "__main__":
    unittest.main()
