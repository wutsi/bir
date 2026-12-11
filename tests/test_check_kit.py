"""Tests for check_kit: one failing fixture per rule, in a scratch project that vendors the kit."""

import tempfile
import unittest
from pathlib import Path

import importlib.util

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_kit", BIR / "kit/scripts/check_kit.py")
check_kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_kit)

AGENT = "---\nname: x\ndescription: d\n---\n# a\n\nOUTCOME: done\n"
SKILL = "# s\n\nOUTCOME: staged\n\nReport `staged` when the chain stops at the review.\n"
PROFILE = """# profile

repository:
  default_branch: main

tracker:
  statuses:
    ready: Ready

agent_models:
  claude:
    x: sonnet
"""


class CheckKitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.write(".agents/agents/x.md", AGENT)
        self.write(".agents/skills/s/SKILL.md", SKILL)
        self.write(".agents/project-profile.yaml", PROFILE)
        self.write(".agents/scripts/render_agents.py", (BIR / "kit/scripts/render_agents.py").read_text())
        self.write(".agents/project-profile.schema.json", '{"required": ["repository"]}')
        self.write("AGENTS.md", "# AGENTS.md\n")
        self.write("CLAUDE.md", check_kit.CLAUDE_STUB)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def render(self):
        render_agents = check_kit.importlib.util.spec_from_file_location(
            "render_agents", self.root / ".agents/scripts/render_agents.py"
        )
        module = check_kit.importlib.util.module_from_spec(render_agents)
        render_agents.loader.exec_module(module)
        for path, text in module.render(self.root).items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

    def findings(self, render=True):
        """The checker's findings; the agent copies are rendered first unless a test checks the render itself."""
        if render:
            self.render()
        return check_kit.main(self.root)

    def test_clean_tree(self):
        self.assertEqual([], self.findings())

    def test_hard_coded_co_author_trailer(self):
        self.write(".agents/agents/x.md", AGENT + "\nEnd with `Co-authored-by: OpenCode <noreply@opencode.ai>`.\n")
        self.assertTrue(any("harness-specific attribution" in f for f in self.findings()))

    def test_hard_coded_footer_harness(self):
        self.write(".agents/skills/s/SKILL.md", SKILL + "\n🤖 s · m/1 · via OpenCode\n")
        self.assertTrue(any("harness-specific attribution" in f for f in self.findings()))

    def test_attribution_section_without_the_reference(self):
        self.write(".agents/agents/x.md", AGENT + "\n## Attribution\n\nSign your work.\n")
        self.assertTrue(any("does not point at" in f for f in self.findings()))

    def test_attribution_section_with_the_reference(self):
        self.write(".agents/agents/x.md", AGENT + "\n## Attribution\n\nSee `.agents/references/harnesses.md`.\n")
        self.assertEqual([], self.findings())

    def test_unknown_outcome(self):
        self.write(".agents/agents/x.md", AGENT + "\nOUTCOME: shipped\n")
        self.assertTrue(any("unknown OUTCOME 'shipped'" in f for f in self.findings()))

    def test_staged_is_not_an_agent_outcome(self):
        self.write(".agents/agents/x.md", AGENT + "\nOUTCOME: staged\n")
        self.assertTrue(any("staged" in f for f in self.findings()))

    def test_round_label(self):
        self.write(".agents/skills/s/SKILL.md", SKILL + "\nRound 9 — Approved\n")
        self.assertTrue(any("Round 9" in f for f in self.findings()))

    def test_ascii_hyphen_round_label(self):
        self.write(".agents/skills/s/SKILL.md", SKILL + "\nRound 1 - Approved\n")
        self.assertTrue(any("ASCII hyphen" in f for f in self.findings()))

    def test_changes_requested_names_a_fixer(self):
        self.write(".agents/skills/s/SKILL.md", SKILL + "\nRound 1 — Changes requested\n")
        self.assertTrue(any("without (author) or (reviewer)" in f for f in self.findings()))

    def test_changes_requested_with_fixer(self):
        self.write(".agents/skills/s/SKILL.md", SKILL + "\nRound 1 — Changes requested (author)\n")
        self.assertEqual([], self.findings())

    def test_conflict_pass_denominator(self):
        self.write(".agents/agents/x.md", AGENT + "\nConflict-Pass: 1/3\n")
        self.assertTrue(any("Conflict-Pass" in f for f in self.findings()))

    def test_undefined_profile_key(self):
        self.write(".agents/skills/s/SKILL.md", SKILL + "\nUse `tracker.statuses.nope`.\n")
        self.assertTrue(any("tracker.statuses.nope" in f for f in self.findings()))

    def test_model_in_agent_frontmatter(self):
        self.write(".agents/agents/x.md", "---\nname: x\nmodel: m/1\n---\n\nOUTCOME: done\n")
        self.assertTrue(any("model:" in f for f in self.findings(render=False)))

    def test_force_push_instruction(self):
        self.write(".agents/agents/x.md", AGENT + "\nRun `git push --force origin main`.\n")
        self.assertTrue(any("force" in f for f in self.findings()))

    def test_force_push_short_flag(self):
        self.write(".agents/agents/x.md", AGENT + "\nRun `git push -f origin main`.\n")
        self.assertTrue(any("force" in f for f in self.findings()))

    def test_force_with_lease_is_a_finding(self):
        self.write(".agents/agents/x.md", AGENT + "\nRun `git push --force-with-lease origin main`.\n")
        self.assertTrue(any("--force-with-lease" in f for f in self.findings()))

    def test_never_force_prohibition_is_allowed(self):
        self.write(".agents/agents/x.md", AGENT + "\nNever `git push --force`.\n")
        self.assertEqual([], self.findings())

    def test_never_elsewhere_does_not_excuse_a_force_instruction(self):
        self.write(".agents/agents/x.md", AGENT + "\nRun `git push --force origin main`; never skip this step.\n")
        self.assertTrue(any("force" in f for f in self.findings()))

    def test_skill_outcome_without_handling(self):
        self.write(".agents/skills/s/SKILL.md", "# s\n\nOUTCOME: staged|paused\n")
        self.assertTrue(any("'paused'" in f and "never handled" in f for f in self.findings()))

    def test_next_mode_without_a_handler(self):
        self.write(".agents/skills/story/SKILL.md", "# story\n\n| `review <pr>` | reviewer |\n")
        self.write(".agents/agents/x.md", AGENT + "\nNEXT: implement <id>\n")
        self.assertTrue(any("NEXT 'implement' is not handled" in f for f in self.findings()))

    def test_next_mode_handled(self):
        self.write(".agents/skills/story/SKILL.md", "# story\n\nreviewer `NEXT: implement <id>` → developer\n")
        self.write(".agents/agents/x.md", AGENT + "\nNEXT: implement <id>\n")
        self.assertEqual([], self.findings())

    def test_next_free_form_is_allowed(self):
        self.write(".agents/skills/story/SKILL.md", "# story\n\n| `review <pr>` | reviewer |\n")
        self.write(".agents/agents/x.md", AGENT + "\nNEXT: answer the questions\n")
        self.assertEqual([], self.findings())

    def test_next_entry_mode_is_not_a_target(self):
        self.write(".agents/agents/x.md", AGENT + "\nNEXT: ship <id>\n")
        self.assertEqual([], self.findings())

    def test_force_deny_rule_is_allowed(self):
        self.write(
            ".agents/agents/x.md",
            AGENT + '\npermissions:\n  - action: shell\n    resource: "git push*--force"\n    effect: deny\n',
        )
        self.assertEqual([], self.findings())

    def test_claude_stub_missing(self):
        self.write("modules/m/AGENTS.md", "# m\n")
        self.assertTrue(any("modules/m/CLAUDE.md: missing" in f for f in self.findings()))

    def test_claude_stub_with_instructions(self):
        self.write("CLAUDE.md", check_kit.CLAUDE_STUB + "\nAlways run the tests.\n")
        self.assertTrue(any("CLAUDE.md: must be exactly" in f for f in self.findings()))

    def test_claude_without_agents(self):
        self.write("modules/m/CLAUDE.md", check_kit.CLAUDE_STUB)
        self.assertTrue(any("has no AGENTS.md beside it" in f for f in self.findings()))

    def test_module_with_stub_is_clean(self):
        self.write("modules/m/AGENTS.md", "# m\n")
        self.write("modules/m/CLAUDE.md", check_kit.CLAUDE_STUB)
        self.assertEqual([], self.findings())

    def test_required_profile_key_missing(self):
        self.write(".agents/project-profile.schema.json", '{"required": ["repository", "verify"]}')
        self.assertTrue(any("required key verify is missing" in f for f in self.findings()))

    def test_nested_required_profile_key_missing(self):
        self.write(
            ".agents/project-profile.schema.json",
            '{"required": ["repository"], "properties": {"repository": {"type": "object", "required": ["merge_method"]}}}',
        )
        self.assertTrue(any("repository.merge_method is missing" in f for f in self.findings()))

    def test_unsupported_platform(self):
        self.write(".agents/project-profile.yaml", "platform: gitlab\n" + PROFILE)
        self.assertTrue(any("platform 'gitlab' is not supported" in f for f in self.findings()))

    def test_stub_under_a_hidden_directory_is_ignored(self):
        self.write(".claude/worktrees/w/AGENTS.md", "# w\n")
        self.assertEqual([], self.findings())

    def test_kit_lock_detects_a_local_edit(self):
        digest = check_kit.file_hash(self.root / ".agents/agents/x.md")
        self.write(".agents/kit.lock", '{"files": {"agents/x.md": "%s"}}' % digest)
        self.assertEqual([], self.findings())
        self.write(".agents/agents/x.md", AGENT + "\nA local tweak.\n")
        self.assertTrue(any(".agents/agents/x.md: edited locally" in f for f in self.findings()))

    def test_kit_lock_detects_a_missing_file(self):
        self.write(".agents/kit.lock", '{"files": {"agents/gone.md": "sha256:0"}}')
        self.assertTrue(any(".agents/agents/gone.md: listed" in f for f in self.findings()))

    def test_rendered_agent_stale(self):
        self.render()
        self.write(".agents/agents/x.md", AGENT + "\nA new rule.\n")
        self.assertTrue(any(".claude/agents/x.md: stale" in f for f in self.findings(render=False)))

    def test_rendered_agent_orphan(self):
        self.write(".opencode/agents/gone.md", "---\nname: gone\n---\n")
        self.assertTrue(any(".opencode/agents/gone.md: no source" in f for f in self.findings()))

    def test_rendered_claude_agent_takes_model_and_denials(self):
        self.write(
            ".agents/agents/x.md",
            "---\nname: x\ndescription: d\npermissions:\n  - action: subagent\n    resource: \"*\"\n"
            "    effect: deny\n  - action: edit\n    resource: \"*\"\n    effect: deny\n"
            "  - action: edit\n    resource: \"docs/*\"\n    effect: allow\n---\n# a\n\nOUTCOME: done\n",
        )
        self.assertEqual([], self.findings())
        claude = (self.root / ".claude/agents/x.md").read_text()
        self.assertIn("model: sonnet\n", claude)
        self.assertIn("disallowedTools: Agent\n", claude)
        opencode = (self.root / ".opencode/agents/x.md").read_text()
        self.assertIn("mode: all\n", opencode)
        self.assertIn("    resource: \"docs/*\"", opencode)

    def test_rendered_subagent_only(self):
        self.write(".agents/agents/x.md", AGENT.replace("description: d\n", "description: d\nsubagent_only: true\n"))
        self.assertEqual([], self.findings())
        self.assertIn("mode: subagent\n", (self.root / ".opencode/agents/x.md").read_text())

    def test_source_with_harness_key_is_refused(self):
        self.write(".agents/agents/x.md", AGENT.replace("description: d\n", "description: d\nmode: all\n"))
        self.assertTrue(any("not in the neutral format" in f for f in self.findings(render=False)))


if __name__ == "__main__":
    unittest.main()
