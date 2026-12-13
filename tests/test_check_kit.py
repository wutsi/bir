"""Tests for check_kit: one failing fixture per rule, with a scratch bir checkout and a scratch project."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import importlib.util

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_kit", BIR / "kit/scripts/check_kit.py")
check_kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_kit)

AGENT = "---\nname: x\ndescription: Dispatched by the story skill\n---\n# a\n\nOUTCOME: done\n"
SKILL = "# s\n\nOUTCOME: staged\n\nReport `staged` when the chain stops at the review.\n"
PROFILE = """# profile

repository:
  default_branch: main

tracker:
  statuses:
    ready: Ready

"""


class CheckKitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.bir = Path(self._tmp.name) / "bir"
        self.root = Path(self._tmp.name) / "project"
        self.write("kit/agents/x.md", AGENT)
        self.write("kit/skills/s/SKILL.md", SKILL)
        self.write("kit/VERSION", "0.2.0\n")
        self.write("kit/project-profile.schema.json", '{"required": ["repository"]}')
        self.write("kit/references/engineering/coding-principles.md", "# coding\n")
        self.write(".agents/project-profile.yaml", PROFILE)
        self.write("AGENTS.md", "# AGENTS.md\n")
        self.write("CLAUDE.md", check_kit.CLAUDE_STUB)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, path, text):
        """A `kit/` path goes to the bir checkout, anything else to the project."""
        file = (self.bir if path.startswith("kit/") else self.root) / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def findings(self):
        return check_kit.main(self.root, self.bir)

    def test_clean_tree(self):
        self.assertEqual([], self.findings())

    def test_hard_coded_co_author_trailer(self):
        self.write("kit/agents/x.md", AGENT + "\nEnd with `Co-authored-by: OpenCode <noreply@opencode.ai>`.\n")
        self.assertTrue(any("harness-specific attribution" in f for f in self.findings()))

    def test_hard_coded_footer_harness(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\n🤖 s · m/1 · via OpenCode\n")
        self.assertTrue(any("harness-specific attribution" in f for f in self.findings()))

    def test_attribution_section_without_the_reference(self):
        self.write("kit/agents/x.md", AGENT + "\n## Attribution\n\nSign your work.\n")
        self.assertTrue(any("does not point at" in f for f in self.findings()))

    def test_attribution_section_with_the_reference(self):
        self.write("kit/agents/x.md", AGENT + "\n## Attribution\n\nSee `~/.bir/kit/references/harnesses.md`.\n")
        self.assertEqual([], self.findings())

    def test_unknown_outcome(self):
        self.write("kit/agents/x.md", AGENT + "\nOUTCOME: shipped\n")
        self.assertTrue(any("unknown OUTCOME 'shipped'" in f for f in self.findings()))

    def test_unknown_gate(self):
        self.write("kit/agent-report.md", "```\nGATE: question|plan|-\n```\n")
        self.write("kit/agents/x.md", AGENT + "\nOUTCOME: gate\nGATE: plan\n")
        self.assertEqual([], self.findings())
        self.write("kit/agents/x.md", AGENT + "\nOUTCOME: gate\nGATE: permission\n")
        self.assertTrue(any("unknown GATE 'permission'" in f for f in self.findings()))

    def test_next_revise_must_be_routed(self):
        self.write("kit/agents/x.md", AGENT + "\nNEXT: revise 12\n")
        self.assertTrue(any("'revise' is not handled" in f for f in self.findings()))
        self.write("kit/skills/story/SKILL.md", "# story\n\n`NEXT: revise <id>` → the `revise` mode\n")
        self.assertEqual([], [f for f in self.findings() if "revise" in f])

    def test_ui_no_is_not_a_qa_skip_reason(self):
        self.write("kit/LIFECYCLE.md", "A story without QA scripts (`UI: no`) gets no report.\n")
        self.assertTrue(any("`UI: no` named in a QA sentence" in f for f in self.findings()))
        self.write("kit/LIFECYCLE.md", "A story with nothing a runner can check gets no QA report.\n")
        self.assertEqual([], [f for f in self.findings() if "UI: no" in f])

    def test_retired_key_in_the_kit(self):
        self.write("kit/agents/x.md", AGENT + "\nThe PRDs are under `<prd.dir>`.\n")
        self.assertTrue(any("retired profile key" in f for f in self.findings()))

    def test_retired_key_in_a_project_profile(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nprd:\n  dir: docs/prd\n")
        self.assertTrue(any("`prd` is no longer a setting" in f for f in self.findings()))
        self.write(".agents/project-profile.yaml", PROFILE + "\ncomponents:\n  - name: web\n    prototype: x\n")
        self.assertTrue(any("`prototype` is no longer a setting" in f for f in self.findings()))
        self.write(".agents/project-profile.yaml", PROFILE + "\nagent_models:\n  claude:\n    x: sonnet\n")
        self.assertTrue(any("`agent_models` is no longer a setting" in f for f in self.findings()))
        self.write(".agents/project-profile.yaml", PROFILE)
        self.assertEqual([], [f for f in self.findings() if "no longer a setting" in f])

    def test_description_names_the_dispatcher(self):
        self.write("kit/agents/x.md", AGENT.replace("Dispatched by the story skill", "Use when grooming"))
        self.assertTrue(any("must start with `Dispatched by`" in f for f in self.findings()))
        self.write("kit/agents/x.md", AGENT)
        self.assertEqual([], [f for f in self.findings() if "Dispatched by" in f])

    def test_staged_is_not_an_agent_outcome(self):
        self.write("kit/agents/x.md", AGENT + "\nOUTCOME: staged\n")
        self.assertTrue(any("staged" in f for f in self.findings()))

    def test_round_label(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\nRound 9 — Approved\n")
        self.assertTrue(any("Round 9" in f for f in self.findings()))

    def test_ascii_hyphen_round_label(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\nRound 1 - Approved\n")
        self.assertTrue(any("ASCII hyphen" in f for f in self.findings()))

    def test_changes_requested_names_the_author(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\nRound 1 — Changes requested\n")
        self.assertTrue(any("without (author)" in f for f in self.findings()))

    def test_changes_requested_with_author(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\nRound 1 — Changes requested (author)\n")
        self.assertEqual([], self.findings())

    def test_conflict_pass_denominator(self):
        self.write("kit/agents/x.md", AGENT + "\nConflict-Pass: 1/3\n")
        self.assertTrue(any("Conflict-Pass" in f for f in self.findings()))

    def test_undefined_profile_key(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\nUse `tracker.statuses.nope`.\n")
        self.assertTrue(any("tracker.statuses.nope" in f for f in self.findings()))

    def test_defined_qa_key(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nqa:\n  branch: qa\n")
        self.write("kit/agents/x.md", AGENT + "\nPush to `qa.branch`.\n")
        self.assertEqual([], self.findings())

    def test_runner_missing_a_section(self):
        self.write("kit/references/qa/ui.md", "# ui\n\n## Script fields\n## Profile block\n## Prerequisites\n## How to run\n")
        self.assertIn("kit/references/qa/ui.md: missing runner section '## Evidence'", self.findings())

    def test_runner_complete(self):
        self.write("kit/references/qa/ui.md", "# ui\n\n" + "\n".join(check_kit.RUNNER_SECTIONS) + "\n")
        self.assertEqual([], self.findings())

    def test_qa_readme_is_not_a_runner(self):
        self.write("kit/references/qa/README.md", "# contract\n\n`manual` and `covered` need no runner.\n")
        self.assertEqual([], self.findings())

    def test_qa_key_without_a_qa_block_is_optional(self):
        self.write("kit/agents/x.md", AGENT + "\nPush to `qa.branch`, label `tracker.issue_labels.bug`.\n")
        self.assertEqual([], self.findings())

    def test_qa_key_missing_from_a_present_qa_block(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nqa:\n  branch: qa\n")
        self.write("kit/agents/x.md", AGENT + "\nUse `qa.version_url`.\n")
        self.assertIn("qa.version_url is not defined", "\n".join(self.findings()))

    def test_model_in_agent_frontmatter(self):
        self.write("kit/agents/x.md", "---\nname: x\nmodel: m/1\n---\n\nOUTCOME: done\n")
        self.assertTrue(any("model:" in f for f in self.findings()))

    def test_force_push_instruction(self):
        self.write("kit/agents/x.md", AGENT + "\nRun `git push --force origin main`.\n")
        self.assertTrue(any("force" in f for f in self.findings()))

    def test_shell_agent_needs_the_force_push_denies(self):
        shell = '---\nname: x\npermissions:\n  - action: shell\n    resource: "*"\n    effect: allow\n---\nOUTCOME: done\n'
        self.write("kit/agents/x.md", shell)
        self.assertTrue(any("no deny for" in f for f in self.findings()))
        denies = "".join(
            f'  - action: shell\n    resource: "{r}"\n    effect: deny\n' for r in check_kit.PUSH_DENIES
        )
        self.write("kit/agents/x.md", shell.replace("---\nOUTCOME", denies + "---\nOUTCOME"))
        self.assertFalse(any("no deny for" in f for f in self.findings()))

    def test_force_push_short_flag(self):
        self.write("kit/agents/x.md", AGENT + "\nRun `git push -f origin main`.\n")
        self.assertTrue(any("force" in f for f in self.findings()))

    def test_force_with_lease_is_a_finding(self):
        self.write("kit/agents/x.md", AGENT + "\nRun `git push --force-with-lease origin main`.\n")
        self.assertTrue(any("--force-with-lease" in f for f in self.findings()))

    def test_never_force_prohibition_is_allowed(self):
        self.write("kit/agents/x.md", AGENT + "\nNever `git push --force`.\n")
        self.assertEqual([], self.findings())

    def test_never_elsewhere_does_not_excuse_a_force_instruction(self):
        self.write("kit/agents/x.md", AGENT + "\nRun `git push --force origin main`; never skip this step.\n")
        self.assertTrue(any("force" in f for f in self.findings()))

    def test_skill_outcome_without_handling(self):
        self.write("kit/skills/s/SKILL.md", "# s\n\nOUTCOME: staged|paused\n")
        self.assertTrue(any("'paused'" in f and "never handled" in f for f in self.findings()))

    def test_next_mode_without_a_handler(self):
        self.write("kit/skills/story/SKILL.md", "# story\n\n| `review <pr>` | reviewer |\n")
        self.write("kit/agents/x.md", AGENT + "\nNEXT: implement <id>\n")
        self.assertTrue(any("NEXT 'implement' is not handled" in f for f in self.findings()))

    def test_next_mode_handled(self):
        self.write("kit/skills/story/SKILL.md", "# story\n\nreviewer `NEXT: implement <id>` → developer\n")
        self.write("kit/agents/x.md", AGENT + "\nNEXT: implement <id>\n")
        self.assertEqual([], self.findings())

    def test_next_free_form_is_allowed(self):
        self.write("kit/skills/story/SKILL.md", "# story\n\n| `review <pr>` | reviewer |\n")
        self.write("kit/agents/x.md", AGENT + "\nNEXT: answer the questions\n")
        self.assertEqual([], self.findings())

    def test_next_entry_mode_is_not_a_target(self):
        self.write("kit/agents/x.md", AGENT + "\nNEXT: ship <id>\n")
        self.assertEqual([], self.findings())

    def test_force_deny_rule_is_allowed(self):
        self.write(
            "kit/agents/x.md",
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
        self.write("kit/project-profile.schema.json", '{"required": ["repository", "verify"]}')
        self.assertTrue(any("required key verify is missing" in f for f in self.findings()))

    def test_nested_required_profile_key_missing(self):
        self.write(
            "kit/project-profile.schema.json",
            '{"required": ["repository"], "properties": {"repository": {"type": "object", "required": ["merge_method"]}}}',
        )
        self.assertTrue(any("repository.merge_method is missing" in f for f in self.findings()))

    def test_unsupported_platform(self):
        self.write(".agents/project-profile.yaml", "platform: gitlab\n" + PROFILE)
        self.assertTrue(any("platform 'gitlab' is not supported" in f for f in self.findings()))


    def test_rule_id_without_a_file(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nreferences:\n  rules: [coding, nope]\n")
        self.assertTrue(any("names 'nope'" in f for f in self.findings()))

    def test_rule_ids_that_exist(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nreferences:\n  rules: [coding]\n")
        self.assertEqual([], self.findings())

    def test_kit_older_than_the_profile_requires(self):
        self.write(".agents/project-profile.yaml", PROFILE + '\nkit:\n  min_version: "0.3.0"\n')
        self.assertTrue(any("requires bir 0.3.0" in f for f in self.findings()))

    def test_kit_new_enough(self):
        self.write(".agents/project-profile.yaml", PROFILE + '\nkit:\n  min_version: "0.2.0"\n')
        self.assertEqual([], self.findings())

    def test_project_copy_of_a_kit_agent_shadows_it(self):
        self.write(".claude/agents/x.md", "---\nname: x\n---\n")
        self.assertTrue(any(".claude/agents/x.md: a project copy" in f for f in self.findings()))

    def test_project_copy_of_a_kit_skill_shadows_it(self):
        self.write(".agents/skills/s/SKILL.md", SKILL)
        self.assertTrue(any(".agents/skills/s: a project copy" in f for f in self.findings()))

    def test_project_agent_of_its_own_is_allowed(self):
        self.write(".claude/agents/mine.md", "---\nname: mine\n---\n")
        self.assertEqual([], self.findings())

    def test_source_with_a_harness_key(self):
        self.write("kit/agents/x.md", AGENT.replace("\n---\n#", "\nmode: all\n---\n#", 1))
        self.assertTrue(any("frontmatter key 'mode'" in f for f in self.findings()))

    def test_kit_alone_is_clean(self):
        self.assertEqual([], check_kit.main(None, self.bir))

    def test_analyst_must_write_both_plan_lines(self):
        self.write("kit/agents/analyst.md", "**Plan:** <url>\n")
        self.assertIn("kit/agents/analyst.md: never writes the story's **QA:** line", check_kit.main(None, self.bir))

    def test_a_plan_reader_must_name_the_plan_line(self):
        self.write("kit/agents/analyst.md", "**Plan:** <url>\n**QA:** <url>#qa\n")
        self.write("kit/agents/tester.md", "read the plan the story links\n")
        self.assertIn("kit/agents/tester.md: reads the plan without naming the story's **Plan:** line",
                      check_kit.main(None, self.bir))

    def test_plan_link_files_absent_from_the_kit_are_not_findings(self):
        self.assertFalse(any("**Plan:**" in f for f in check_kit.main(None, self.bir)))

    def test_a_qa_file_must_name_the_covered_type(self):
        self.write("kit/agents/tester.md", "**Plan:** each script's type is a runner or manual\n")
        self.assertIn("kit/agents/tester.md: never names the `covered` QA type", check_kit.main(None, self.bir))

    def test_a_qa_file_naming_the_covered_type_is_clean(self):
        self.write("kit/references/qa/README.md", "| `type` | a runner, `manual` or `covered` |\n")
        self.assertFalse(any("covered" in f for f in check_kit.main(None, self.bir)))

    def test_qa_files_absent_from_the_kit_are_not_findings(self):
        self.assertFalse(any("covered" in f for f in check_kit.main(None, self.bir)))

    def test_a_profile_variable_that_is_not_set(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nqa:\n  ui:\n    base_url: ${BIR_TEST_UNSET}\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIn(".agents/project-profile.yaml: ${BIR_TEST_UNSET} is not set in the environment",
                          self.findings())

    def test_a_profile_variable_that_is_set(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nqa:\n  ui:\n    base_url: ${BIR_TEST_URL}/app\n")
        with mock.patch.dict(os.environ, {"BIR_TEST_URL": "https://test.example.com"}):
            self.assertEqual([], self.findings())

    def test_lower_case_placeholders_and_comments_are_not_profile_variables(self):
        self.write(".agents/project-profile.yaml",
                   PROFILE + "\n# e.g. ${BIR_IN_A_COMMENT}\nqa:\n  ui:\n    login:\n      steps:\n        - Type ${user} in \"Email\"\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual([], self.findings())

    def test_a_profile_reader_must_name_the_environment_rule(self):
        self.write("kit/agents/x.md", AGENT + "\nRead the project profile (`.agents/project-profile.yaml`).\n")
        self.assertIn("kit/agents/x.md: reads the profile without resolving its ${NAME} values",
                      check_kit.main(None, self.bir))

    def test_a_profile_reader_naming_the_environment_rule_is_clean(self):
        self.write("kit/agents/x.md", AGENT + "\nRead `.agents/project-profile.yaml`, its `${NAME}` values from the environment.\n")
        self.assertFalse(any("${NAME}" in f for f in check_kit.main(None, self.bir)))

    def test_a_checklist_writer_must_name_the_item(self):
        self.write("kit/agents/analyst.md", "**Plan:** **QA:** `covered`\n- [ ] <title>\n")
        self.assertIn("kit/agents/analyst.md: never names the QA checklist item `- [ ] AC<n> — <title>`",
                      check_kit.main(None, self.bir))

    def test_checklist_files_naming_the_item_are_clean(self):
        self.write("kit/agents/tester.md", "**Plan:** `covered`: items read `- [ ] AC<n> — <title>`\n")
        self.assertFalse(any("checklist" in f for f in check_kit.main(None, self.bir)))

    def test_real_kit_is_clean(self):
        self.assertEqual([], check_kit.main(None, BIR))

    def test_real_kit_with_the_template_profile_is_clean(self):
        self.write(".agents/project-profile.yaml", (BIR / "templates/project-profile.yaml").read_text())
        self.assertEqual([], check_kit.main(self.root, BIR))


if __name__ == "__main__":
    unittest.main()
