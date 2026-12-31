"""Tests for check_kit: one failing fixture per rule, with a scratch bir checkout and a scratch project."""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import importlib.util

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_kit", BIR / "kit/scripts/check_kit.py")
check_kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_kit)

AGENT = "---\nname: x\ndescription: Dispatched by the story skill\nmode: subagent\n---\n# a\n\nOUTCOME: done\n"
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
        self.bir = Path(self._tmp.name) / "bir"
        self.root = Path(self._tmp.name) / "project"
        self.write("kit/agents/x.md", AGENT)
        self.write("kit/skills/s/SKILL.md", SKILL)
        self.write("kit/VERSION", "0.2.0\n")
        self.write("kit/project-profile.schema.json", '{"required": ["repository"]}')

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

    def write_principles(self, rule="DEC-1", agent="\n## Decisions\n\nYour mode is Decide.\n"):
        self.write("kit/references/principles/README.md",
                   "| Principle | Rules | Governs |\n|---|---|---|\n| [`decision.md`](decision.md) | `DEC-*` | x |\n")
        self.write("kit/references/principles/decision.md", f"# Decision\n\n- **{rule} (MUST).** Decide.\n")
        self.write("kit/agents/x.md", AGENT + agent)

    def test_principles_clean(self):
        self.write_principles()
        self.assertEqual([], self.findings())

    def test_principle_rule_cited_but_not_defined(self):
        self.write_principles()
        self.write("kit/skills/s/SKILL.md", SKILL + "\nFollow `DEC-9`.\n")
        self.assertTrue(any("cites DEC-9" in f for f in self.findings()))

    def test_principle_rule_with_another_prefix(self):
        self.write_principles(rule="FOO-1")
        self.assertTrue(any("does not use the prefix DEC" in f for f in self.findings()))

    def test_principle_without_a_row(self):
        self.write_principles()
        self.write("kit/references/principles/other.md", "# Other\n")
        self.assertTrue(any("other.md: has no row" in f for f in self.findings()))

    def test_principle_row_without_a_file(self):
        self.write_principles()
        (self.bir / "kit/references/principles/decision.md").unlink()
        self.assertTrue(any("lists decision.md, which does not exist" in f for f in self.findings()))

    def test_principle_rule_defined_twice(self):
        self.write_principles()
        self.write("kit/references/principles/decision.md", "- **DEC-1 (MUST).** A.\n- **DEC-1 (MUST).** B.\n")
        self.assertTrue(any("DEC-1 is defined twice" in f for f in self.findings()))

    def test_agent_that_names_no_mode(self):
        self.write_principles(agent="")
        self.assertTrue(any("names no mode" in f for f in self.findings()))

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
        self.write("kit/skills/bir-story/SKILL.md", "# story\n\n`NEXT: revise <id>` → the `revise` mode\n")
        self.assertEqual([], [f for f in self.findings() if "revise" in f])

    def test_retired_key_in_the_kit(self):
        self.write("kit/agents/x.md", AGENT + "\nThe PRDs are under `<prd.dir>`.\n")
        self.assertTrue(any("retired profile key" in f for f in self.findings()))

    def test_retired_key_in_a_project_profile(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nprd:\n  dir: docs/prd\n")
        self.assertTrue(any("`prd` is no longer a setting" in f for f in self.findings()))
        self.write(".agents/project-profile.yaml", PROFILE + "\ncomponents:\n  - name: web\n    prototype: x\n")
        self.assertTrue(any("`prototype` is no longer a setting" in f for f in self.findings()))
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

    def test_an_agents_procedure_is_scanned_like_the_agent(self):
        self.write("kit/skills/bir-deploy/conflict.md", "Conflict-Pass: 1/3\nOUTCOME: staged\n")
        found = self.findings()
        self.assertTrue(any(f.startswith("kit/skills/bir-deploy/conflict.md:1: unexpected Conflict-Pass") for f in found))
        self.assertTrue(any("kit/skills/bir-deploy/conflict.md:2: unknown OUTCOME 'staged'" in f for f in found))

    def test_a_file_beside_a_skill_is_scanned_like_the_skill(self):
        self.write("kit/skills/s/steps.md", "OUTCOME: staged\nOUTCOME: shipped\n")
        found = self.findings()
        self.assertIn("kit/skills/s/steps.md:2: unknown OUTCOME 'shipped' (allowed: blocked, done, gate, handoff, staged)",
                      found)
        self.assertFalse(any("steps.md:1:" in f for f in found))

    def test_the_deployer_playbook_keeps_the_pass_counter(self):
        self.write("kit/skills/bir-deploy/conflict.md", "Conflict-Pass: <n>/<max>\n")
        self.assertIn("kit/skills/bir-deploy/conflict.md: missing the Conflict-Pass counter regex", self.findings())

    def test_the_contract_resolves_profile_variables(self):
        self.write("kit/references/agent-contract.md", "Read `.agents/project-profile.yaml`.\n")
        self.assertIn("kit/references/agent-contract.md: reads the profile without resolving its ${NAME} values",
                      self.findings())

    def test_conflict_pass_denominator(self):
        self.write("kit/agents/x.md", AGENT + "\nConflict-Pass: 1/3\n")
        self.assertTrue(any("Conflict-Pass" in f for f in self.findings()))

    def test_undefined_profile_key(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\nUse `tracker.statuses.nope`.\n")
        self.assertTrue(any("tracker.statuses.nope" in f for f in self.findings()))

    def test_project_documents_are_not_profile_keys(self):
        self.write("kit/skills/s/SKILL.md", SKILL + "\nRead `PRODUCT.md`, `DESIGN.md` and `GLOSSARY.md` when they exist.\n")
        self.assertEqual([], [f for f in self.findings() if "references." in f])

    def test_a_profile_still_naming_project_documents_is_told_to_drop_them(self):
        self.write(".agents/project-profile.yaml",
                   PROFILE + "references:\n  product_doc: PRODUCT.md\n  glossary: GLOSSARY.md\n")
        found = self.findings()
        self.assertIn(".agents/project-profile.yaml: `references.product_doc` is no longer a setting: PRODUCT.md at "
                      "the repository root replaces it; delete it", found)
        self.assertIn(".agents/project-profile.yaml: `references.glossary` is no longer a setting: GLOSSARY.md at the "
                      "repository root replaces it; delete it", found)

    def test_the_kit_never_names_a_retired_reference_key(self):
        self.write("kit/skills/x/SKILL.md", "---\nname: x\ndescription: x\n---\nRead `references.glossary` first.\n")
        self.assertTrue(any("retired profile key (references.glossary)" in f for f in self.findings()))

    def test_schema_optional_keys_are_optional_profile_keys(self):
        optional = ["deployment.workflows", "components[].rollback", "conflicts.generated", "conflicts.ordered", "verify.tool",
                    "verify.maven", "verify.maven.reactor", "verify.maven.formatter", "verify.full",
                    "verify.fast",
                    "verify.compile",
                    "verify.format", "verify.notes", "verify.coverage_gate", "tracker.story_title.separator",
                    "kit.min_version"]
        self.write("kit/skills/s/SKILL.md", SKILL + "\n" + "".join(f"Read `{key}`.\n" for key in optional)
                   + "Read `tracker.project`.\n")
        undefined = [f for f in self.findings() if "is not defined" in f]
        self.assertEqual([], [f for f in undefined if any(key + " " in f for key in optional)])
        self.assertTrue(any("tracker.project is not defined" in f for f in undefined))

    def test_model_in_agent_frontmatter(self):
        self.write("kit/agents/x.md", "---\nname: x\nmodel: m/1\n---\n\nOUTCOME: done\n")
        self.assertTrue(any("model:" in f for f in self.findings()))

    def test_force_push_instruction(self):
        self.write("kit/agents/x.md", AGENT + "\nRun `git push --force origin main`.\n")
        self.assertTrue(any("force" in f for f in self.findings()))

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
        self.write("kit/skills/bir-story/SKILL.md", "# story\n\n| `review <pr>` | reviewer |\n")
        self.write("kit/agents/x.md", AGENT + "\nNEXT: implement <id>\n")
        self.assertTrue(any("NEXT 'implement' is not handled" in f for f in self.findings()))

    def test_next_mode_handled(self):
        self.write("kit/skills/bir-story/SKILL.md", "# story\n\nreviewer `NEXT: implement <id>` → developer\n")
        self.write("kit/agents/x.md", AGENT + "\nNEXT: implement <id>\n")
        self.assertEqual([], self.findings())

    def test_next_free_form_is_allowed(self):
        self.write("kit/skills/bir-story/SKILL.md", "# story\n\n| `review <pr>` | reviewer |\n")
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


    def test_a_profile_still_setting_references_rules_is_told_to_drop_it(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nreferences:\n  rules: [coding]\n")
        self.assertIn(".agents/project-profile.yaml: `references.rules` is no longer a setting: the rule sets are "
                      "fixed per agent (references/README.md); delete it", self.findings())

    def test_the_kit_never_names_references_rules(self):
        self.write("kit/skills/x/SKILL.md", "---\nname: x\ndescription: x\n---\nRead `references.rules` first.\n")
        self.assertTrue(any("retired profile key (references.rules)" in f for f in self.findings()))

    def write_rule_set(self, index_lines, principle_lines):
        self.write("kit/references/engineering/demo/README.md",
                   "# Demo\n\n### Simplicity: [`simple.md`](simple.md)\n\n" + "\n".join(index_lines) + "\n")
        self.write("kit/references/engineering/demo/simple.md", "# Simple\n\n" + "\n".join(principle_lines) + "\n")

    def test_a_rule_set_whose_index_matches_its_files_is_clean(self):
        self.write_rule_set(["- **KISS-1** (MUST): Simple.", "- **KISS-2** (SHOULD): Clear."],
                            ["- **KISS-1 (MUST).** Do the simple thing.", "- **KISS-2 (SHOULD).** Be clear."])
        self.assertEqual([], self.findings())

    def test_a_rule_missing_from_the_index_or_at_another_level(self):
        self.write_rule_set(["- **KISS-1** (SHOULD): Simple.", "- **KISS-9** (MUST): Ghost."],
                            ["- **KISS-1 (MUST).** Do the simple thing.", "- **KISS-2 (SHOULD).** Be clear."])
        findings = self.findings()
        self.assertTrue(any("KISS-2 (simple.md) has no line in the index" in f for f in findings), findings)
        self.assertTrue(any("KISS-1 is indexed as SHOULD under simple.md, but simple.md defines it as MUST" in f
                            for f in findings), findings)
        self.assertTrue(any("KISS-9 is indexed but no principle file defines it" in f for f in findings), findings)

    def test_a_rule_set_file_copying_the_shared_text(self):
        self.write_rule_set(["- **KISS-1** (MUST): Simple."],
                            ["- **KISS-1 (MUST).** Do it.", "", "You may break a MUST. You may not break it silently."])
        self.assertTrue(any("copies" in f and "simple.md" in f for f in self.findings()))

    def test_a_tight_file_with_a_long_sentence_or_a_dash_clause(self):
        long = " ".join(["word"] * 31) + "."
        self.write("kit/skills/bir-groom/qa.md", f"# QA\n\n{long}\n\nA rule — and its aside.\n")
        found = check_kit.check_tight_style(self.bir)
        self.assertTrue(any("a sentence of 31 words" in f for f in found), found)
        self.assertTrue(any("a clause joined by ' — '" in f for f in found), found)

    def test_a_tight_file_skips_code_tables_and_counts_list_items_apart(self):
        twenty = " ".join(["w"] * 20)
        self.write("kit/skills/bir-groom/qa.md",
                   f"# QA\n\n- {twenty}\n- {twenty}\n\n| a — b | {twenty} {twenty} |\n\n```\n{twenty} {twenty}\n```\n\n"
                   "Use `- [ ] AC<n> — <title>` items.\n")
        self.assertEqual([], check_kit.check_tight_style(self.bir))

    def long_lines(self, text: str) -> list[int]:
        self.write("kit/skills/bir-groom/qa.md", text)
        return [int(f.split(":")[1]) for f in check_kit.check_tight_style(self.bir) if "a line of" in f]

    def test_a_tight_file_with_a_long_line(self):
        fits, long = "x" * 39 + " " + "y" * 40, "x" * 40 + " " + "y" * 40
        self.assertEqual([], self.long_lines(f"{fits}\n"))
        self.assertEqual([1, 3, 5], self.long_lines(f"{long}\n\n- {long}\n\n> {long}\n"))

    def test_a_long_line_that_is_not_prose_is_not_a_finding(self):
        long = "word " * 18 + "end"
        self.assertEqual([], self.long_lines(
            f"---\ndescription: {long}\n---\n# {long}\n\n| {long} |\n\n```\n{long}\n```\n\n<!-- {long}\n{long} -->\n"))

    def test_a_long_line_with_nowhere_to_break_is_not_a_finding(self):
        words = "word " * 18 + "end"
        for piece in (f"`{words}`", f"[{words}](x.md)", "https://example.com/" + "x" * 80):
            self.assertEqual([], self.long_lines(f"- {piece}\n"), piece)
            self.assertEqual([1], self.long_lines(f"- See {piece}\n"), piece)

    def test_a_long_line_is_not_broken_before_a_block_marker(self):
        self.assertEqual([], self.long_lines("x" * 79 + " - \n"))
        self.assertEqual(["a -", "b", "c"], check_kit._wrap_pieces("a - b c"))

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
        self.write("kit/agents/x.md", AGENT.replace("\n---\n#", "\ntools: Read\n---\n#", 1))
        self.assertTrue(any("frontmatter key 'tools'" in f for f in self.findings()))

    def test_an_agent_names_one_of_the_two_modes(self):
        for mode in ("", "mode: all\n"):
            self.write("kit/agents/x.md", AGENT.replace("mode: subagent\n", mode, 1))
            self.assertTrue(any("is not `primary` or `subagent`" in f for f in self.findings()), mode)

    def test_kit_alone_is_clean(self):
        self.assertEqual([], check_kit.main(None, self.bir))

    def test_analyst_must_write_both_plan_lines(self):
        self.write("kit/skills/bir-groom/SKILL.md", "**Plan:** <url>\n")
        self.assertIn("kit/skills/bir-groom/SKILL.md: never writes the story's **QA:** line", check_kit.main(None, self.bir))

    def test_a_plan_reader_must_name_the_plan_line(self):
        self.write("kit/skills/bir-groom/SKILL.md", "**Plan:** <url>\n**QA:** <url>#qa\n")
        self.write("kit/skills/bir-implement/SKILL.md", "read the plan the story links\n")
        self.assertIn("kit/skills/bir-implement/SKILL.md: reads the plan without naming the story's **Plan:** line",
                      check_kit.main(None, self.bir))

    def test_plan_link_files_absent_from_the_kit_are_not_findings(self):
        self.assertFalse(any("**Plan:**" in f for f in check_kit.main(None, self.bir)))

    def test_a_qa_file_must_name_the_covered_type(self):
        self.write("kit/skills/bir-groom/SKILL.md", "**Plan:** **QA:** each entry's type is manual\n")
        self.assertIn("kit/skills/bir-groom/SKILL.md: never names the `covered` QA type", check_kit.main(None, self.bir))

    def test_a_qa_file_naming_the_covered_type_is_clean(self):
        self.write("kit/skills/bir-groom/SKILL.md", "**Plan:** **QA:** `manual` or `covered`\n")
        self.assertFalse(any("`covered` QA type" in f for f in check_kit.main(None, self.bir)))

    def test_qa_files_absent_from_the_kit_are_not_findings(self):
        self.assertFalse(any("covered" in f for f in check_kit.main(None, self.bir)))

    def test_a_profile_variable_that_is_not_set(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nverify:\n  full: ${BIR_TEST_UNSET}\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIn(".agents/project-profile.yaml: ${BIR_TEST_UNSET} is not set in the environment",
                          self.findings())

    def test_a_profile_variable_that_is_set(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nverify:\n  full: make ${BIR_TEST_URL}/app\n")
        with mock.patch.dict(os.environ, {"BIR_TEST_URL": "https://test.example.com"}):
            self.assertEqual([], self.findings())

    def test_lower_case_placeholders_and_comments_are_not_profile_variables(self):
        self.write(".agents/project-profile.yaml",
                   PROFILE + "\n# e.g. ${BIR_IN_A_COMMENT}\nverify:\n  notes: \"Type ${user} in Email\"\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual([], self.findings())

    def test_environment_requires_reports_each_missing_variable_once(self):
        self.write(".agents/project-profile.yaml", PROFILE + """
environment:
  test:
    urls:
      app: "${BIR_TEST_URL}"
    requires:
      env: [QA_SECRET, INBOX_URL, INBOX_URL]
""")
        with mock.patch.dict(os.environ, {"BIR_TEST_URL": "https://test.example.com", "QA_SECRET": ""}, clear=True):
            found = self.findings()
        expected = (".agents/project-profile.yaml: test: not ready, 2 variables missing (QA_SECRET, INBOX_URL): "
                    "stories cannot be verified there")
        self.assertIn(expected, found)
        self.assertEqual(1, sum("QA_SECRET" in f for f in found))
        self.assertNotIn("https://test.example.com", "\n".join(found))

    def test_environment_requires_combines_the_environment_variables(self):
        self.write(".agents/project-profile.yaml", PROFILE + """
environment:
  test:
    requires:
      env: [QA_SECRET]
    urls:
      app: "${BIR_TEST_URL}"
""")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIn(
                ".agents/project-profile.yaml: test: not ready, 2 variables missing (QA_SECRET, BIR_TEST_URL): "
                "stories cannot be verified there",
                self.findings(),
            )

    def test_environment_requires_rejects_a_lowercase_name(self):
        self.write(".agents/project-profile.yaml", PROFILE + """
environment:
  test:
    requires:
      env: [qa_secret]
""")
        self.assertTrue(any("environment.test.requires.env" in f and "not an upper-case variable name" in f
                            for f in self.findings()))

    def test_an_environment_without_requires_keeps_today_s_findings(self):
        self.write(".agents/project-profile.yaml", PROFILE + """
environment:
  test:
    urls:
      app: "${BIR_TEST_URL}"
""")
        with mock.patch.dict(os.environ, {}, clear=True):
            found = self.findings()
        self.assertIn(".agents/project-profile.yaml: ${BIR_TEST_URL} is not set in the environment", found)
        self.assertFalse(any("not ready" in f for f in found))

    def test_a_ready_environment_has_no_readiness_finding(self):
        self.write(".agents/project-profile.yaml", PROFILE + """
environment:
  test:
    requires:
      env: [QA_SECRET, INBOX_URL]
""")
        with mock.patch.dict(os.environ, {"QA_SECRET": "a", "INBOX_URL": "b"}, clear=True):
            self.assertEqual([], check_kit.check_environment_readiness(None, self.root))

    def test_a_profile_reader_must_name_the_environment_rule(self):
        self.write("kit/agents/x.md", AGENT + "\nRead the project profile (`.agents/project-profile.yaml`).\n")
        self.assertIn("kit/agents/x.md: reads the profile without resolving its ${NAME} values",
                      check_kit.main(None, self.bir))

    def test_a_profile_reader_naming_the_environment_rule_is_clean(self):
        self.write("kit/agents/x.md", AGENT + "\nRead `.agents/project-profile.yaml`, its `${NAME}` values from the environment.\n")
        self.assertFalse(any("${NAME}" in f for f in check_kit.main(None, self.bir)))

    def test_a_checklist_writer_must_name_the_item(self):
        self.write("kit/skills/bir-groom/SKILL.md", "**Plan:** **QA:** `covered`\n- [ ] <title>\n")
        self.assertIn("kit/skills/bir-groom/SKILL.md: never names the QA checklist item `- [ ] AC<n> — <title>`",
                      check_kit.main(None, self.bir))

    def test_the_deployer_must_name_the_item(self):
        self.write("kit/skills/bir-deploy/SKILL.md", SKILL + "\nTick the covered items.\n")
        self.assertIn("kit/skills/bir-deploy/SKILL.md: never names the QA checklist item `- [ ] AC<n> — <title>`",
                      check_kit.main(None, self.bir))

    def test_the_checklist_script_must_name_the_item(self):
        self.write("kit/scripts/qa-checklist.py", "# ticks covered items\n")
        self.assertIn("kit/scripts/qa-checklist.py: never names the covered checklist suffix ` (covered by tests)`",
                      check_kit.main(None, self.bir))

    def test_checklist_files_naming_the_item_are_clean(self):
        self.write("kit/skills/bir-deploy/SKILL.md", SKILL + "\nTick `- [ ] AC<n> — <title>` items ending ` (covered by tests)`.\n")
        self.assertFalse(any("checklist" in f for f in check_kit.main(None, self.bir)))

    def test_an_obsolete_qa_block_is_one_finding(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\nqa:\n  branch: qa\n  ui:\n    base_url: ${BIR_OLD_QA_URL}\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            found = [f for f in self.findings() if "qa" in f.lower()]
        self.assertEqual(1, len(found), found)
        self.assertIn(".agents/project-profile.yaml: the qa block is no longer used", found[0])

    def test_no_qa_block_is_clean(self):
        self.write(".agents/project-profile.yaml", PROFILE)
        self.assertFalse(any("qa block" in f for f in self.findings()))

    def test_qa_left_counts_every_unticked_item(self):
        # A checklist from before manual QA has `ui`/`api` items with no suffix: they are still the user's to check.
        for name in ("kit/skills/bir-story/SKILL.md", "kit/agents/bir.md", "kit/playbooks/ship-sprint/steps.md"):
            text = (BIR / name).read_text()
            self.assertNotIn("`(manual)` items\nleft", text, name)
            self.assertNotIn("`(manual)` QA items left", text, name)
            self.assertIn("unticked", text, name)

    def test_story_skill_answers_the_retired_qa_mode(self):
        text = (BIR / "kit/skills/bir-story/SKILL.md").read_text()
        self.assertIn("`qa <story-id>`", text)

    def test_the_tester_is_an_agent_again(self):
        self.write(".claude/agents/tester.md", "---\nname: tester\n---\n")
        self.write(".agents/project-profile.yaml", PROFILE + "    tester: sonnet\n")
        self.assertEqual([], [f for f in self.findings() if "tester agent" in f])

    def test_the_tester_names_the_checklist_item(self):
        self.write("kit/agents/tester.md", AGENT)
        self.assertIn("kit/agents/tester.md: never names the QA checklist item `- [ ] AC<n> — <title>`",
                      check_kit.main(None, self.bir))

    def test_verify_names_its_one_agent(self):
        _, head, body = (BIR / "kit/skills/bir-verify/SKILL.md").read_text().split("---", 2)
        self.assertIn("`tester`", head)
        self.assertIn("`tester`", body)

    def test_ship_ends_at_the_tester(self):
        steps = self.ship_steps()
        self.assertIn("| the `deployer`'s `OUTCOME: done` | dispatch the `tester` for `<story-id>` |", steps)
        self.assertIn("| the `tester`'s `OUTCOME: done` | go to step 3.", steps)
        rows = [line for line in (BIR / "kit/skills/bir-story/SKILL.md").read_text().splitlines() if line.startswith("| `ship ")]
        self.assertTrue(any("`deployer` → `tester`" in row for row in rows), rows)
        self.assertFalse(any("tester" in row for row in rows if "--to-review" in row), rows)

    def ship_steps(self):
        text = (BIR / "kit/agents/bir.md").read_text()
        return text[text.index("## Ship a story"):text.index("## Ship a sprint")]

    def test_the_ship_steps_live_in_bir_alone(self):
        for name in ("bir-ship", "bir-story"):
            self.assertIn("`~/.bir/kit/agents/bir.md` from its *Ship a story* to its end", self.flat(f"kit/skills/{name}/SKILL.md"), name)
        self.assertFalse((BIR / "kit/skills/bir-story/ship.md").exists())

    def test_bir_routes_every_next_a_build_agent_reports(self):
        steps = self.ship_steps()
        routed = set(re.findall(r"`NEXT: (\w+) <", steps))
        for name in ("agents/developer", "agents/reviewer", "agents/deployer", "skills/bir-implement/SKILL", "skills/bir-review/SKILL",
                     "skills/bir-deploy/SKILL", "skills/bir-deploy/conflict"):
            reported = set(check_kit.NEXT_TARGET.findall((BIR / f"kit/{name}.md").read_text())) - {"revise"}
            self.assertLessEqual(reported, routed, name)
        self.assertIn("| `GATE: plan` | *A plan gate* |", steps)
        self.assertIn("under `--to-review`, stop", steps)

    def test_shipping_waits_for_the_users_yes(self):
        self.assertIn("Never start it without a yes: it merges and deploys.", self.flat("kit/agents/bir.md"))

    def test_bir_revises_a_plan_on_request(self):
        text = (BIR / "kit/agents/bir.md").read_text()
        row = next(line for line in text.splitlines() if "do not handle it yet" in line)
        self.assertNotIn("plan revised", row)
        self.assertIn("| a story's plan revised | *Revise a plan* |", text)
        section = self.agent_section("bir", "Revise a plan")
        self.assertIn("Dispatch the `analyst` for `revise <story-id>`", section)
        self.assertIn("`GATE: question`", section)
        self.assertIn("`OUTCOME: handoff`", section)
        self.assertIn("`NEXT: plan unchanged`", section)
        self.assertIn("`OUTCOME: blocked`", section)

    def test_bir_routes_a_demo_to_the_presenter(self):
        text = (BIR / "kit/agents/bir.md").read_text()
        self.assertIn("| a demo video of a story or PRD | *Demo a story* |", text)
        self.assertNotIn("- `bir-prototype`, `bir-verify`, `bir-demo`;", text)
        section = self.agent_section("bir", "Demo a story")
        self.assertIn("Dispatch the `presenter` for `demo <id>`", section)
        self.assertIn("`GATE: question`", section)
        self.assertIn("`GATE: approval`", section)
        self.assertIn("`OUTCOME: blocked`", section)
        self.assertIn("`.bir/demos/<id>/`", section)

    def test_the_presenter_checks_existing_demos_before_recording(self):
        skill = self.flat("kit/skills/bir-demo/SKILL.md")
        self.assertIn("The `presenter` agent follows it", skill)
        self.assertIn("**An existing demo.**", skill)
        self.assertIn("whether to rebuild", skill)
        self.assertIn("never overwriting an old one", skill)
        agent = self.flat("kit/agents/presenter.md")
        self.assertIn("~/.bir/kit/skills/bir-demo/SKILL.md", agent)
        self.assertIn("existing demo kept", agent)
        self.assertIn("`GATE: approval`", agent)
        self.assertIn("`GATE: question`", agent)

    def test_every_agent_is_in_the_rules_and_decisions_tables(self):
        agents = {p.stem for p in (BIR / "kit/agents").glob("*.md")} - {"README"}
        rules = (BIR / "kit/references/README.md").read_text()
        rules = rules[rules.index("## Rules per agent"):]
        rules = rules[:rules.index("\n## ", 1)]
        for agent in sorted(agents):
            self.assertIn(f"| `{agent}` |", rules, agent)
        workflow = (BIR / "kit/WORKFLOW.md").read_text()
        decisions = workflow[workflow.index("## Decisions"):]
        decisions = decisions[:decisions.index("\n## ", 1)]
        for agent in sorted(agents):
            self.assertIn(f"`{agent}`", decisions, agent)

    def test_every_agent_prompt_is_in_tight_files(self):
        agents = [p for p in sorted((BIR / "kit/agents").glob("*.md")) if p.name != "README.md"]
        self.assertTrue(agents)
        for path in agents:
            self.assertIn(f"kit/agents/{path.name}", check_kit.TIGHT_FILES, path.name)

    def test_the_presenter_comments_only_to_publish_an_approved_video(self):
        agent = self.flat("kit/agents/presenter.md")
        self.assertIn("comment on an issue only to publish an approved video", agent)
        workflow = self.flat("kit/WORKFLOW.md")
        self.assertIn("comments only to publish an approved video", workflow)

    def test_the_developer_finds_the_start_point_with_the_script(self):
        skill = (BIR / "kit/skills/bir-implement/SKILL.md").read_text()
        section = skill[skill.index("## The start point"):skill.index("## Where to start")]
        script = (BIR / "kit/scripts/ship-state.py").read_text()
        for step in sorted(set(re.findall(r'(?:return|else) "(\w+)", "', script)) | {"unknown"}):
            self.assertIn(f"`{step}`", section, step)
        self.assertIn("ship.decide(facts)", (BIR / "kit/scripts/sprint.py").read_text())  # a sprint reads the same steps
        self.assertIn("ship-state.py", section)

    def test_a_sprints_developer_does_not_check_the_drift_again(self):
        for name in ("kit/playbooks/ship-sprint/steps.md", "kit/skills/bir-implement/SKILL.md"):
            self.assertIn("`Drift: checked`", self.flat(name), name)

    def agent_section(self, agent, title):
        """One `## ` section of an agent's file, on one line."""
        text = (BIR / f"kit/agents/{agent}.md").read_text()
        self.assertIn(f"\n## {title}\n", text)
        return " ".join(text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0].split())

    def test_the_developer_reads_a_sprints_plans_and_changes_nothing(self):
        agent = self.flat("kit/agents/developer.md")
        for prompt in ("`components <id> …`", "`drift <id>`"):
            self.assertIn(prompt, agent.split("## Decisions")[0], prompt)
        section = self.agent_section("developer", "A sprint's reads")
        for limit in ("Create no worktree", "Move no story", "Post nothing"):
            self.assertIn(limit, section)
        for path in ("~/.bir/kit/skills/bir-implement/plan-drift.md", "components.md"):
            self.assertIn(path, section)
        self.assertIn("`OUTCOME: done`", section)
        self.assertRegex(section, r"`OUTCOME: blocked`[^#]* the stories you could read")

    def test_the_developers_reads_report_what_the_sprint_script_takes(self):
        section = self.agent_section("developer", "A sprint's reads")
        for shape in ("`<id>=<name>,<name>`", "`<id>=all`", "`<id>=none`"):
            self.assertIn(shape, section)
        self.assertIn("`Events: <absolute path>`", section)
        self.assertIn("none|expected|revise base: <sha> commits: <n> expected: <n> paths: <path> <path> <the defect", section)
        self.assertIn("Never report `GATE: plan`", section)

    def test_a_sprints_developer_runs_the_drift_check_and_its_implement_run_does_not(self):
        drift = self.flat("kit/skills/bir-implement/plan-drift.md")
        self.assertRegex(drift, r"In a sprint, the `developer` follows it for `drift <id>`")
        self.assertIn("`Events:`", drift)
        self.assertIn("`Drift: checked`", drift.split("## Once per story")[1])
        self.assertIn("The `developer` follows this file for `components <id> …`",
                      self.flat("kit/playbooks/ship-sprint/components.md"))

    def test_the_investigator_writes_a_sprints_retro_and_publishes_only_its_two_files(self):
        agent = self.flat("kit/agents/investigator.md")
        self.assertIn("`retro <sprint-id>`", agent.split("**First**")[0])
        self.assertIn("~/.bir/kit/skills/bir-retro/SKILL.md", agent)
        never = agent[agent.index("**Never:**"):agent.index("## Decisions")]
        self.assertIn("commit or push", never)
        self.assertRegex(never, r"`record.py` publishes [^-]*`retro.md` and `metrics.json`")
        section = self.agent_section("investigator", "A sprint's retro")
        self.assertIn("`OUTCOME: gate`, `GATE: question`", section)
        self.assertIn("*Report*", section)

    def test_the_retro_skill_serves_the_user_and_the_investigator(self):
        skill = self.flat("kit/skills/bir-retro/SKILL.md")
        self.assertIn("`retro <sprint-id>`", skill)
        self.assertIn("`OUTCOME: gate`, `GATE: question`", skill)
        self.assertIn("`bir-retro 2026-12-19-checkout`", skill)

    @staticmethod
    def flat(name):
        """A kit file's text on one line: a phrase may be wrapped anywhere."""
        return " ".join((BIR / name).read_text().split())

    def test_the_sprint_steps_know_every_line_and_every_command_of_its_script(self):
        script, steps = (BIR / "kit/scripts/sprint.py").read_text(), self.flat("kit/playbooks/ship-sprint/steps.md")
        for line in re.findall(r"^- `(\w+)", script[:script.index("from __future__")], re.M):
            self.assertRegex(steps, rf"\| `{line}\b", line)
        steps += self.flat("kit/playbooks/ship-sprint/run-file.md")
        commands = re.search(r'for name in \((\"start\".*?)\):', script, re.S).group(1)
        for command in re.findall(r'"(\w+)"', commands):
            self.assertRegex(steps, rf"sprint\.py {command}\b", command)

    def test_the_tester_does_not_run_the_covered_tests_again(self):
        self.assertIn("Never run its tests again", self.flat("kit/agents/tester.md"))
        for name in ("kit/agents/tester.md", "kit/LIFECYCLE.md", "kit/skills/bir-groom/qa.md", "kit/skills/bir-story/SKILL.md"):
            self.assertNotRegex(self.flat(name), r"unticks (one|it|a `)", name)

    def test_the_set_up_on_test_runs_once_per_story_and_never_fails_it(self):
        app, verify = self.flat("kit/playbooks/environment/app.md"), self.flat("kit/skills/bir-verify/SKILL.md")
        self.assertIn("Run `environment.<name>.before` in order", app)
        self.assertIn("Never run it again for a criterion or a viewport", app)
        self.assertIn("Run them after a failed set-up too", app)
        self.assertIn("| `production` | never run them |", app)
        self.assertIn("Run them once for the story", verify)
        self.assertIn("`NOT VERIFIED`, never `FAIL`", verify)
        self.assertNotIn("Run the `after` steps only for a sandbox", verify)
        self.assertIn("Never go to the sandbox because the set-up failed on test", self.flat("kit/agents/tester.md"))

    def test_a_qa_that_names_the_sandbox_comes_before_a_usable_test(self):
        for name in ("kit/skills/bir-groom/qa.md", "kit/skills/bir-verify/SKILL.md"):
            self.assertIn("**Environment:** sandbox", self.flat(name), name)
        tester = self.flat("kit/agents/tester.md")
        self.assertLess(tester.index("names the `sandbox`, and it is usable"), tester.index("| `test` is usable |"))
        verify = self.flat("kit/skills/bir-verify/SKILL.md")
        self.assertLess(verify.index("| the user gave `--env` |"), verify.index("| the `## QA` names the `sandbox` |"))
        self.assertLess(verify.index("| the `## QA` names the `sandbox` |"), verify.index("| a bug names where"))

    def test_a_failure_stays_visible_after_the_tester(self):
        self.assertIn("the verdict of the tester's last comment", self.flat("kit/skills/bir-story/SKILL.md"))
        self.assertIn("already in `tracker.statuses.done`", self.flat("kit/agents/tester.md"))
        self.assertIn("Its **Next:** line", self.flat("kit/agents/tester.md"))

    def test_the_covered_suffix_is_shared_by_the_analyst_and_the_deployer(self):
        self.write("kit/skills/bir-deploy/SKILL.md", SKILL + "\nTick `- [ ] AC<n> — <title>` items marked covered.\n")
        self.assertIn("kit/skills/bir-deploy/SKILL.md: never names the covered checklist suffix ` (covered by tests)`",
                      check_kit.main(None, self.bir))

    @staticmethod
    def analyst(name):
        """The file's text on one line: a phrase may be wrapped anywhere."""
        path = BIR / f"kit/skills/bir-groom/{'SKILL' if name == 'hub' else name}.md"
        return " ".join(path.read_text().split())

    def test_revise_keeps_the_bug_links_the_user_added(self):
        for name in ("hub", "revise"):
            self.assertIn("never remove a link to an open bug", self.analyst(name), "both §5 and Revise must say it")

    def test_a_rebuilt_checklist_item_takes_its_suffix_from_the_type(self):
        for name in ("qa", "revise"):
            self.assertIn("its suffix rebuilt from the entry's `type`", self.analyst(name), "the checklist and Revise")

    def test_a_bug_reuses_the_script_under_its_own_label(self):
        self.assertIn("under the bug's own `AC<n>`", self.analyst("qa"))
        self.assertIn("## Failing QA", (BIR / "kit/LIFECYCLE.md").read_text())

    def test_every_kit_skill_has_the_bir_prefix_and_is_named_after_its_folder(self):
        skills = sorted((BIR / "kit/skills").glob("*/SKILL.md"))
        self.assertTrue(skills)
        for path in skills:
            with self.subTest(skill=path.parent.name):
                self.assertTrue(path.parent.name.startswith("bir-"))
                self.assertEqual(f"name: {path.parent.name}", path.read_text().splitlines()[1])

    def test_the_prototype_instructions_live_in_the_skill_alone(self):
        skill = "~/.bir/kit/skills/bir-prototype/"
        self.assertIn(skill + "SKILL.md", self.flat("kit/agents/designer.md"))
        self.assertIn(skill + "story.md", self.flat("kit/skills/bir-groom/SKILL.md"))
        self.assertNotIn("ux-journey-architect", self.flat("kit/agents/designer.md"))
        self.assertFalse((BIR / "kit/playbooks/analyst").exists())

    def test_a_missing_designer_falls_back_to_the_same_instructions(self):
        phrase = "You are the designer: follow ~/.bir/kit/agents/designer.md."
        self.assertIn(phrase, self.flat("kit/agents/bir.md"))
        for path in sorted((BIR / "kit/skills").glob("*/*.md")):
            self.assertNotIn(phrase, path.read_text(), "the dispatch rule has one home")

    def test_the_analyst_dispatches_no_agent(self):
        head = (BIR / "kit/agents/analyst.md").read_text().split("\n---\n", 1)[0]
        self.assertIn('- action: subagent\n    resource: "*"\n    effect: deny', head)
        self.assertEqual(1, head.count("action: subagent"))
        self.assertIn("you never dispatch it", self.flat("kit/agents/analyst.md"))

    def test_bir_and_the_analyst_agree_on_the_handoff(self):
        main, skill = self.flat("kit/agents/bir.md"), self.flat("kit/skills/bir-groom/SKILL.md")
        for phrase in ("The prototype is approved: plan.", "The prototype changes the story: <the answer>. Update the story."):
            for text in (main, skill):
                self.assertIn(phrase, text)
        self.assertIn("`OUTCOME: handoff`", self.flat("kit/agents/analyst.md"))
        for name in ("kit/skills/bir-story/SKILL.md", "kit/playbooks/ship-sprint/steps.md"):
            text = self.flat(name)
            self.assertIn("`OUTCOME: handoff`, `NEXT: build the prototype`", text, name)
            self.assertIn("*The prototype of a story* in `~/.bir/kit/agents/bir.md`", text, name)

    def test_only_the_users_answer_approves_a_storys_prototype(self):
        self.assertIn("Silence and a timer never approve a prototype", self.flat("kit/agents/bir.md"))
        self.assertIn("an `Unattended:` resume included | it approves nothing", self.flat("kit/skills/bir-groom/SKILL.md"))

    def test_the_grooming_steps_live_in_bir_alone(self):
        self.assertIn("## Groom a story", (BIR / "kit/agents/bir.md").read_text())
        for name in ("bir-groom", "bir-story"):
            self.assertIn("`~/.bir/kit/agents/bir.md` from its *Groom a story* to its end", self.flat(f"kit/skills/{name}/SKILL.md"))

    def test_the_grooming_procedure_lives_in_the_skill_alone(self):
        self.assertIn("~/.bir/kit/skills/bir-groom/SKILL.md", self.flat("kit/agents/analyst.md"))
        self.assertNotIn("record.py", self.flat("kit/agents/analyst.md"))

    def test_each_build_phase_has_its_procedure_in_its_skill_alone(self):
        for agent, skill, step in (("developer", "bir-implement", "## 2. Implement"),
                                   ("reviewer", "bir-review", "## 2. Review"),
                                   ("deployer", "bir-deploy", "## 2. Merge"),
                                   ("investigator", "bir-investigate", "## 1. Find the root cause")):
            with self.subTest(agent=agent):
                source, text = (BIR / f"kit/agents/{agent}.md").read_text(), (BIR / f"kit/skills/{skill}/SKILL.md").read_text()
                self.assertIn(f"~/.bir/kit/skills/{skill}/SKILL.md", source)
                self.assertIn(step, text)
                self.assertNotIn(step, source)
                self.assertIn(f"When you are **not** the `{agent}` agent, you are the entry point.", text)
        self.assertEqual(["environment", "ship-sprint"], sorted(p.name for p in (BIR / "kit/playbooks").iterdir()))

    def test_every_kit_path_an_instruction_names_exists(self):
        named = re.compile(r"~/\.bir/(kit/[\w./-]+\.(?:md|py|sh))")
        for path in sorted((BIR / "kit").glob("**/*.md")):
            for name in named.findall(path.read_text()):
                self.assertTrue((BIR / name).exists(), f"{path.relative_to(BIR)} names {name}")

    def test_the_product_dispatches_no_agent(self):
        head = (BIR / "kit/agents/product.md").read_text().split("\n---\n", 1)[0]
        self.assertIn('- action: subagent\n    resource: "*"\n    effect: deny', head)
        self.assertEqual(1, head.count("action: subagent"))
        self.assertIn("you never dispatch it", self.flat("kit/agents/product.md"))

    def test_bir_and_the_product_agree_on_the_handoff(self):
        main, product = self.flat("kit/agents/bir.md"), self.flat("kit/agents/product.md")
        for text in (main, product):
            self.assertIn("`OUTCOME: handoff`", text)
        self.assertIn("The prototype is approved: publish.", main)
        self.assertIn("The prototype changes the product:", main)
        self.assertIn("| the prototype is approved | *4. Publish* |", product)

    def test_bir_dispatches_every_other_agent_and_no_helper(self):
        head = (BIR / "kit/agents/bir.md").read_text().split("\n---\n", 1)[0]
        allowed = re.findall(r"- action: subagent\n    resource: (\S+)\n    effect: allow", head)
        agents = {p.stem for p in (BIR / "kit/agents").glob("*.md")} - {"README", "bir"}
        self.assertEqual(agents, set(allowed))
        for action in ("edit", "shell", "skill"):
            self.assertIn(f'- action: {action}\n    resource: "*"\n    effect: deny', head)

    SHELL = ["python3 ~/.bir/kit/scripts/sprint.py *", "python3 ~/.bir/kit/scripts/sprint-record.py *",
             "python3 ~/.bir/kit/scripts/preflight.py *",
             "python3 ~/.bir/kit/scripts/contradictions.py list*", "bash ~/.bir/kit/scripts/gh-board.sh rate", "sleep *"]
    SPRINT = ("kit/playbooks/ship-sprint/steps.md", "kit/playbooks/ship-sprint/run-file.md")

    def test_bir_runs_a_sprints_commands_and_no_other(self):
        head = (BIR / "kit/agents/bir.md").read_text().split("\n---\n", 1)[0]
        rules = re.findall(r'- action: (\w+)\n    resource: (?:"([^"]*)"|(\S+))\n    effect: (\w+)', head)
        shell = [(quoted or bare, effect) for action, quoted, bare, effect in rules if action == "shell"]
        self.assertEqual([("*", "deny"), *((rule, "allow") for rule in self.SHELL)], shell)  # the last match wins
        for action in ("edit", "skill"):
            self.assertEqual([("*", "deny")], [(quoted or bare, effect) for a, quoted, bare, effect in rules if a == action])

    def allowed(self, command):
        """The rules match the command's text. A comment is not part of it, and `~` is not expanded."""
        return any(re.fullmatch(re.escape(rule).replace(r"\*", ".*"), command, re.S) for rule in self.SHELL)

    @staticmethod
    def filled(command):
        return re.sub(r"<[a-z][^<>]*>", "x", command)

    def test_every_command_of_a_sprint_is_one_bir_may_run(self):
        for name in self.SPRINT:
            blocks = re.findall(r"^ *```bash\n(.*?)^ *```", (BIR / name).read_text(), re.S | re.M)
            self.assertTrue(blocks, name)
            for block in blocks:
                lines = iter(block.splitlines())
                for line in lines:
                    command = self.filled(line.strip())
                    self.assertTrue(self.allowed(command), f"{name}: {line}")
                    for token in (";", "&&", "|", "$(", ">", "`", "\\\n"):
                        self.assertNotIn(token, command, f"{name}: {line}")
                    self.assertFalse(command.endswith("\\"), f"{name}: {line}")
                    self.assertNotRegex(command, r"\$\w|\$\{", f"{name}: {line}")
                    if "<<" in command:
                        end = re.search(r"<<'(\w+)'$", command)
                        self.assertTrue(end, f"{name}: a report goes in by a quoted heredoc: {line}")
                        self.assertIn(end[1], [body.strip() for body in lines])  # reads to the end of the heredoc

    def test_every_command_named_in_a_sprints_prose_is_in_full(self):
        script = (BIR / "kit/scripts/sprint.py").read_text()
        commands = "|".join(re.findall(r'"(\w+)"', re.search(r'for name in \((\"start\".*?)\):', script, re.S).group(1)))
        for name in self.SPRINT:
            text = " ".join(re.sub(r"^ *```.*?^ *```", "", (BIR / name).read_text(), flags=re.S | re.M).split())
            self.assertNotRegex(text, rf"`(?:{commands}) <sprint-id>", name)
            for span in re.findall(r"`((?:python3|bash|sleep) [^`]*)`", text):
                self.assertTrue(self.allowed(self.filled(span)), f"{name}: {span}")
            for token in ("S=~", "$S", "jq ", "git fetch", "git show", "record.py list --path"):
                self.assertNotIn(token, text, name)

    def test_bir_ships_a_sprint_from_the_playbook(self):
        section = self.agent_section("bir", "Ship a sprint")
        self.assertIn("`~/.bir/kit/playbooks/ship-sprint/steps.md`", section)
        self.assertIn("a sprint needs OpenCode 2", section)
        self.assertIn("on an older OpenCode", section)
        self.assertRegex(section, r"do not know its version, ask")
        self.assertIn("Start one only on the user's request or yes", section)
        self.assertIn("`investigator` for `retro <sprint-id>`", section)
        main = self.flat("kit/agents/bir.md")
        self.assertIn("Run a command, except a sprint's own (*Ship a sprint*)", main)
        row = next(line for line in (BIR / "kit/agents/bir.md").read_text().splitlines() if "do not handle it yet" in line)
        self.assertNotIn("sprint", row)
        self.assertNotIn("retro", row)

    def test_a_sprints_steps_send_the_reading_to_other_agents(self):
        steps = self.flat("kit/playbooks/ship-sprint/steps.md")
        for prompt in ("`components <id> …`", "`drift <id>`", "`Events: <absolute path of the sprint's events.log>`"):
            self.assertIn(prompt, steps)
        self.assertIn("*The retro of a sprint*", steps)
        self.assertNotIn("`retro <sprint-id>`", steps, "the retro's dispatch has one home, bir.md")
        self.assertIn("## A blocked reader", steps)
        self.assertIn("Never redirect", steps)
        self.assertIn("Never run `approved` without it", steps)

    def steps_section(self, title):
        text = (BIR / "kit/playbooks/ship-sprint/steps.md").read_text()
        self.assertIn(f"\n## {title}\n", text)
        return " ".join(text.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0].split())

    def test_a_blocked_reader_is_not_dispatched_again_while_the_user_decides(self):
        self.assertIn("Never dispatch a reader again while it runs, or while its block waits for the user",
                      self.steps_section("The script"))

    def test_a_lost_reader_is_found_by_its_own_timer(self):
        readers = self.steps_section("The readers")
        self.assertRegex(readers, r"`sleep \d+ # reader <session>` in the background")
        self.assertIn("If its report came, do nothing", readers)
        self.assertIn("resume its session and ask for its report", readers)
        self.assertIn("If the harness cannot resume it, dispatch the reader again", readers)
        self.assertRegex(self.steps_section("Wake-up"), r"No alarm finds a reader")

    def test_a_drop_or_a_stop_before_the_run_begins_stops_the_old_sprint(self):
        rows = [line for line in (BIR / "kit/playbooks/ship-sprint/steps.md").read_text().splitlines() if line.startswith("|")]
        row = next(line for line in rows if "sprint.py drop <sprint-id> 793`" in line)
        self.assertIn("once the run began", row)
        for request in ('"drop #793"', "stop the sprint"):
            row = next(line for line in rows if f"{request}, before the run began" in line)
            self.assertIn('`python3 ~/.bir/kit/scripts/sprint.py stop <sprint-id> \'<reason>\'`', row)
            self.assertIn("*To start again*" if "drop" in request else "Start nothing more", row)
        self.assertIn("never resume it", self.steps_section("The readers"))
        self.assertIn("First stop the old sprint", self.steps_section("A blocked reader"))

    def test_a_drop_never_waits_for_the_session(self):
        changes = self.steps_section("The user changes the run")
        self.assertNotIn("once its session is stopped", changes)
        self.assertRegex(changes, r"drop <sprint-id> 793` at once\. Then ask the user to stop [^|]*session")
        self.assertRegex(changes, r"refuses [^.]*late report[^.]*\. [^|]*do nothing")
        stuck = self.steps_section("Wake-up")
        self.assertNotIn("When the user stops that session", stuck)
        self.assertLess(stuck.index("--reason stuck"), stuck.index("ask the user to stop that session"))
        self.assertIn("late report", self.steps_section("The script"), "the exception to: correct the command")

    def test_a_text_never_closes_its_own_heredoc(self):
        script = self.steps_section("The script")
        self.assertIn("no line of the text is exactly the closing word", script)
        self.assertRegex(script, r"another word that the text does not hold, still in single quotes")

    def test_free_text_on_a_command_line_is_in_single_quotes(self):
        script = self.steps_section("The script")
        self.assertRegex(script, r"free text on a command line in single quotes: [^.]*`--paths`[^.]*`stop`")
        self.assertRegex(script, r"Leave a single quote out of a reason")
        self.assertRegex(script, r"path holds a single quote, show it to the user and ask")
        for name in self.SPRINT:
            text = (BIR / name).read_text()
            self.assertNotIn('"<reason>"', text, name)
            self.assertNotRegex(text, r"--paths (?!'<paths>')<|--paths \"", name)
            self.assertNotRegex(text, r"sprint\.py stop <sprint-id> (?!'<reason>')", name)

    def test_the_run_file_warns_of_a_merge_after_a_drop(self):
        text = self.flat("kit/playbooks/ship-sprint/run-file.md")
        self.assertRegex(text, r"dropped while its deployer ran may already be merged")
        self.assertRegex(text, r"[Tt]ell the user to check its pull request")

    def test_a_sprint_checks_the_harness_before_a_start_and_a_resume(self):
        checks = self.steps_section("Preconditions")
        self.assertIn("before `start` and before `resume`", checks)
        self.assertIn("*Nesting*", checks)
        self.assertIn("A sprint needs OpenCode 2", checks)
        self.assertRegex(checks, r"At 2 or more, go on")
        self.assertRegex(checks, r"Below 2, [^.]*name the setting")
        self.assertIn("restart", checks)
        self.assertRegex(checks, r"ask the user whether to start")
        self.assertIn("in one question", checks)
        self.assertNotIn("subagent_depth", checks, "the harness's values live in harnesses.md")
        self.assertIn("*Preconditions* of `steps.md`", self.flat("kit/playbooks/ship-sprint/run-file.md"))

    def test_the_harnesses_say_where_the_nesting_depth_is_read(self):
        text = (BIR / "kit/references/harnesses.md").read_text().split("\n## Nesting\n", 1)[1].split("\n## ", 1)[0]
        for value in ("`experimental.subagent_depth`", "`opencode.jsonc`", "`opencode.json`", "`~/.config/opencode/`"):
            self.assertIn(value, text)
        self.assertLess(text.index("the project's"), text.index("`~/.config/opencode/`"), "the project's file comes first")
        self.assertRegex(text, r"\| absent \| older than 2\.6, or unknown \| 1 \|")
        self.assertRegex(text, r"\| absent \| 2\.6 or later \| 2 \|")
        reads = self.agent_section("bir", "What you read")
        self.assertIn("`opencode.jsonc`", reads)
        self.assertIn("`opencode.json`", reads)
        self.assertIn("the user's", reads)

    def test_a_sprint_dropped_or_stopped_before_it_began_gets_no_result(self):
        readers = self.steps_section("The readers")
        rule = "If the user drops a story or stops the sprint before the run begins, give no result to that sprint"
        self.assertIn(rule, readers)
        self.assertLess(readers.index(rule), readers.index("sprint.py components <sprint-id>"), "before the command")
        self.assertRegex(readers, r"\| dropped a story \| keep the lines for the new sprint[^|]*\|")
        self.assertRegex(readers, r"\| stopped the sprint \| do nothing with them[^|]*\|")
        blocked = self.steps_section("A blocked reader")
        self.assertIn("Never give a line to the old sprint", blocked)
        self.assertNotIn("Then give all of them in one command", blocked)
        rows = [line for line in (BIR / "kit/playbooks/ship-sprint/steps.md").read_text().splitlines() if line.startswith("|")]
        for request in ('"drop #793", before the run began', "stop the sprint, before the run began"):
            row = next(line for line in rows if request in line)
            self.assertIn("*The readers*", row, request)

    def test_a_reader_silent_twice_goes_to_the_user(self):
        self.assertIn("If the second timer ends without a report, show the reader to the user",
                      self.steps_section("The readers"))

    def test_a_blocked_components_reader_runs_again_once_its_cause_is_fixed(self):
        section = self.steps_section("A blocked reader")
        self.assertEqual(2, section.count("| fixed the cause | dispatch the reader again"))

    def test_a_resume_asks_when_the_published_log_is_longer(self):
        text = self.flat("kit/playbooks/ship-sprint/run-file.md")
        self.assertRegex(text, r"\| `published` \| [^|]*stop and ask[^|]* \|")

    def test_the_sprint_skill_is_gone(self):
        self.assertFalse((BIR / "kit/skills/bir-ship-sprint").exists())
        found = []
        for path in [*sorted((BIR / "kit").rglob("*")), BIR / "templates/project-profile.yaml"]:
            if not path.is_file() or "__pycache__" in path.parts or path.name == "CHANGELOG.md":
                continue
            name = str(path.relative_to(BIR))
            for line in path.read_text(errors="replace").splitlines():
                if "bir-ship-sprint" in line or "bir-ship sprint" in line and name != "kit/skills/bir-ship/SKILL.md":
                    found.append(f"{name}: {line[:80]}")
        self.assertEqual([], found)

    def test_bir_ship_ships_one_story_and_names_bir_for_a_sprint(self):
        rows = [line for line in (BIR / "kit/skills/bir-ship/SKILL.md").read_text().splitlines() if "`bir-ship sprint`" in line]
        self.assertEqual(1, len(rows), rows)
        self.assertIn("several story ids", rows[0])
        self.assertIn("ask the `bir` agent", rows[0])

    def test_the_investigation_steps_live_in_bir_alone(self):
        self.assertIn("## Investigate a bug", (BIR / "kit/agents/bir.md").read_text())
        self.assertIn("`~/.bir/kit/agents/bir.md` from its *Investigate a bug* to its end",
                      self.flat("kit/skills/bir-investigate/SKILL.md"))

    def test_a_bug_is_groomed_only_once_the_user_agrees_with_its_cause(self):
        steps = self.flat("kit/agents/bir.md")
        self.assertIn("Never groom the bug without a yes to its root cause.", steps)
        self.assertIn("The user disagrees with the root cause:", steps)
        self.assertIn("The user disagrees with the root cause:", self.flat("kit/skills/bir-investigate/SKILL.md"))

    def test_the_investigator_cannot_ship_a_fix(self):
        head = (BIR / "kit/agents/investigator.md").read_text().split("\n---\n", 1)[0]
        for command in ("git push*", "git commit*", "gh pr create*", "gh pr merge*", "gh pr review*", "gh issue close*"):
            self.assertIn(f'resource: "{command}"\n    effect: deny', head, command)
        self.assertIn('- action: subagent\n    resource: "*"\n    effect: deny', head)

    def test_an_investigation_is_published_beside_the_storys_other_records(self):
        skill = self.flat("kit/skills/bir-investigate/SKILL.md")
        self.assertIn("--path .bir/stories/<id>/investigation.md [--path .bir/stories/<id>/evidences]", skill)
        self.assertIn("Never publish the whole `.bir/stories/<id>/`.", skill)
        self.assertIn("**Clean the evidence first.**", skill)
        self.assertNotIn("--attach", skill)
        self.assertIn("`**Investigation:**`", self.flat("kit/skills/bir-groom/bug.md"))

    def test_the_alignment_steps_live_in_bir_alone(self):
        self.assertIn("## Align the documents", (BIR / "kit/agents/bir.md").read_text())
        self.assertIn("`~/.bir/kit/agents/bir.md` from its *Align the documents* to its end",
                      self.flat("kit/skills/bir-align/SKILL.md"))

    def test_bir_and_the_alignment_skill_agree_on_each_files_owner(self):
        for name in ("kit/agents/bir.md", "kit/skills/bir-align/SKILL.md"):
            rows = [line for line in (BIR / name).read_text().splitlines() if line.lstrip().startswith("|")]
            for owner, files in (("product", "`PRODUCT.md`, `GLOSSARY.md`"), ("designer", "`DESIGN.md`"),
                                 ("developer", "`ARCHITECTURE.md`")):
                cells = [{cell.strip() for cell in row.strip().strip("|").split("|")} for row in rows]
                self.assertIn({f"`{owner}`", files}, cells, name)
        for owner in ("product", "designer", "developer"):
            self.assertIn("~/.bir/kit/skills/bir-align/SKILL.md", self.flat(f"kit/agents/{owner}.md"))

    def test_an_alignment_changes_only_what_the_user_approves(self):
        skill = self.flat("kit/skills/bir-align/SKILL.md")
        self.assertIn("Write nothing before the answer.", skill)
        self.assertIn("An `Unattended:` resume approves nothing", skill)
        self.assertIn("Never create one.", skill)
        self.assertIn("Never approve a row for the user", self.flat("kit/agents/bir.md"))

    def test_only_an_alignment_changes_the_project_documents(self):
        for path in sorted((BIR / "kit").glob("**/*.md")):
            text = path.read_text()
            for retired in ("glossary <story-id>", "The glossary's pull request", "The glossary of a story"):
                self.assertNotIn(retired, text, path.relative_to(BIR))
        documents = "`PRODUCT.md`, `DESIGN.md`, `GLOSSARY.md` or `ARCHITECTURE.md`"
        for name, rule in (("bir-groom/plan.md", f"No step edits {documents}."),
                           ("bir-implement/SKILL.md", f"It never touches {documents}"),
                           ("bir-review/checks.md", f"A diff that touches {documents}")):
            self.assertIn(rule, self.flat(f"kit/skills/{name}"))

    def test_who_finds_a_contradiction_logs_it_and_bir_reads_the_log(self):
        for name in ("bir-groom/SKILL.md", "bir-groom/plan.md", "bir-implement/SKILL.md", "bir-review/checks.md",
                     "bir-investigate/SKILL.md", "bir-align/SKILL.md"):
            self.assertIn("*The contradictions log*", self.flat(f"kit/skills/{name}"), name)
        self.assertIn("## The contradictions log", (BIR / "kit/references/README.md").read_text())
        for name in ("kit/agents/bir.md", "kit/references/README.md"):
            self.assertIn("`.bir/contradictions.jsonl`", self.flat(name), name)
        for field in ("`status`", "`open`", "`says`", "`missing`", "`what`", "`code`"):
            self.assertIn(field, self.flat("kit/agents/bir.md"))
        self.assertIn("contradictions.py merged <id>", self.flat("kit/skills/bir-deploy/SKILL.md"))

    def test_the_designer_can_neither_merge_nor_force_push(self):
        head = (BIR / "kit/agents/designer.md").read_text().split("\n---\n", 1)[0]
        for command in ("gh pr merge*", "git push*--force", "git push* -f"):
            self.assertIn(f'resource: "{command}"\n    effect: deny', head, command)

    def test_a_failed_verification_starts_no_investigation(self):
        self.assertNotIn("investigator", self.ship_steps())
        self.assertNotIn("investigator", (BIR / "kit/agents/tester.md").read_text())

    def test_bir_gives_the_designer_paths_and_no_content(self):
        main, designer = self.flat("kit/agents/bir.md"), self.flat("kit/agents/designer.md")
        self.assertIn("Give paths, never content.", main)
        self.assertIn("Open the PRD, the prototype or the code", main)
        self.assertIn("For a PRD, the brief holds paths only", designer)

    def test_the_product_slices_a_prd_through_the_skill(self):
        main, product = self.flat("kit/agents/bir.md"), self.flat("kit/agents/product.md")
        for text in (main, product):
            self.assertIn("`slice PRD-NNN`", text)
        self.assertIn("Run the `bir-slice` skill in full", product)
        self.assertIn("File nothing before the owner approves the split.", product)
        self.assertIn("in a **new session**", main)
        self.assertIn("The `product` ends with `GATE: approval`.", self.flat("kit/skills/bir-slice/SKILL.md"))

    def test_the_prd_steps_live_in_bir_alone(self):
        skill = self.flat("kit/skills/bir-prd/SKILL.md")
        self.assertIn("~/.bir/kit/agents/bir.md", skill)
        self.assertIn("## Create a PRD", (BIR / "kit/agents/bir.md").read_text())
        self.assertNotIn("The prototype is approved: publish.", skill)

    def test_the_main_agent_says_it_is_never_dispatched(self):
        main = AGENT.replace("description: Dispatched by the story skill\nmode: subagent", "description: The main agent\nmode: primary")
        self.write("kit/agents/x.md", main)
        self.assertIn("kit/agents/x.md: the main agent's description must say it is `never dispatched`", self.findings())
        self.write("kit/agents/x.md", main.replace("The main agent", "The main agent, never dispatched"))
        self.assertFalse(any("description must" in f for f in self.findings()))

    def test_an_approved_prototype_is_changed_only_after_asking(self):
        skill = self.flat("kit/skills/bir-prototype/SKILL.md")
        self.assertIn("### Change an approved prototype", skill)
        self.assertIn("Ask the user to confirm the change. Without a yes, build nothing.", skill)

    def test_a_story_never_publishes_its_prds_prototype(self):
        self.assertNotIn("--path .bir/prd/<NNN>-<slug>/prototype", self.flat("kit/skills/bir-groom/SKILL.md"))
        self.assertIn("in its own `.bir/stories/<id>/prototype/`, with or without a PRD",
                      self.flat("kit/skills/bir-prototype/story.md"))

    def test_every_story_keeps_its_plan_in_its_own_folder(self):
        skill = self.flat("kit/skills/bir-groom/SKILL.md")
        self.assertIn("Write the plan to `.bir/stories/<id>/plan.md`, for every story, with or without a PRD.", skill)
        self.assertIn("blob/bir/.bir/stories/<id>/plan.md#qa", skill)
        self.assertNotIn("<plan-dir>", skill)

    def test_the_retired_qa_mode_is_in_the_story_skill_description(self):
        head = (BIR / "kit/skills/bir-story/SKILL.md").read_text().split("---")[1]
        self.assertIn("qa <story-id>", head)

    def test_a_leftover_product_manager_agent_is_flagged_as_renamed(self):
        self.write(".opencode/agents/product-manager.md", "---\nname: product-manager\n---\n")
        self.assertIn(".opencode/agents/product-manager.md: the product-manager agent is now `product`: delete it",
                      self.findings())

    def test_a_product_manager_model_in_the_profile_is_flagged_as_renamed(self):
        self.write(".agents/project-profile.yaml", PROFILE + "    product-manager: opus\n")
        self.assertIn(".agents/project-profile.yaml: agent_models.claude.product-manager names the product-manager agent, "
                      "now `product`: rename the key", self.findings())

    def _git_project(self, *config):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "remote", "add", "origin", "https://example.com/o/r.git"], check=True)
        for value in config:
            subprocess.run(["git", "-C", str(self.root), "config", "--add", "remote.origin.fetch", value], check=True)

    def test_a_top_level_demo_block_is_told_to_move(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\ndemo:\n  origins: []\n")
        found = self.findings()
        self.assertIn(".agents/project-profile.yaml: `demo` is no longer a setting: move its settings under "
                      "`environment.sandbox`", found)

    def test_a_demo_block_with_today_s_keys_is_clean(self):
        template = (BIR / "templates/project-profile.yaml").read_text()
        for block in ("  publish:\n    type: github\n", "  publish: { type: github }\n", "  viewport: desktop\n",
                      "  viewport: mobile\n  publish:\n    type: local\n"):
            with self.subTest(block=block):
                self.write(".agents/project-profile.yaml", template + "\ndemo:\n" + block)
                self.assertEqual([], check_kit.main(self.root, BIR))

    def test_an_old_demo_key_beside_publish_is_still_told_to_move(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\ndemo:\n  publish:\n    type: github\n  origins: []\n")
        self.assertTrue(any("`demo` is no longer a setting" in f for f in self.findings()))

    def test_the_real_kit_is_clean_for_a_profile_with_one_environment(self):
        template = (BIR / "templates/project-profile.yaml").read_text()
        for name in ("sandbox", "test", "production"):
            with self.subTest(environment=name):
                self.write(".agents/project-profile.yaml",
                           template + f"\nenvironment:\n  {name}:\n    urls:\n      app: http://localhost:3000\n")
                self.assertEqual([], check_kit.main(self.root, BIR))

    def test_the_kit_never_names_a_demo_profile_key(self):
        self.write("kit/skills/x/SKILL.md",
                   "---\nname: x\ndescription: x\n---\nRead `demo.mocked` first.\n")
        self.assertIn("kit/skills/x/SKILL.md:5: names the retired profile key `demo.mocked`; it moved to "
                      "`environment.sandbox.mocked`", self.findings())

    def test_a_demo_retention_is_told_to_go(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\ndemo:\n  retention: { after_done_days: 30 }\n")
        self.assertIn(".agents/project-profile.yaml: `demo.retention` is no longer a setting: the demo was removed; "
                      "delete it", self.findings())

    def test_the_test_target_s_keys_are_told_to_go(self):
        self.write(".agents/project-profile.yaml", PROFILE.replace("components:\n", "components:\n", 1)
                   + "\ndemo:\n  default_target: test\n  personas:\n    admin:\n      auth: { type: none }\n"
                     "      targets:\n        local: { type: none }\n"
                     "\nextra:\n  - name: web\n    test_url: https://test.example.com\n    version_url: /version\n")
        found = self.findings()
        for key in ("demo.default_target", "demo.personas.admin.targets", "test_url", "version_url"):
            with self.subTest(key=key):
                self.assertIn(f".agents/project-profile.yaml: `{key}` is no longer a setting: the demo was "
                              "removed (an environment's URLs are in environment.<name>.urls); delete it", found)

    def test_the_demo_s_environment_keys_are_told_to_go(self):
        self.write(".agents/project-profile.yaml",
                   PROFILE + "\nenvironment:\n  sandbox:\n    auto: true\n    image: { format: webp }\n    mask: []\n")
        found = [f for f in self.findings() if "the demo was removed" in f]
        self.assertEqual([f".agents/project-profile.yaml: `environment.sandbox.{key}` is no longer a setting: the demo "
                          "was removed; delete it" for key in ("auto", "image")], found)

    def test_a_project_that_ignores_its_records_is_clean(self):
        self.write(".gitignore", ".bir/\n")
        self._git_project()
        self.assertEqual([], self.findings())

    def test_a_project_that_does_not_ignore_its_sprint_folders_is_flagged(self):
        self._git_project()
        self.assertIn(".gitignore: .bir/ is not ignored, so a record (a sprint, a plan, a PRD) could be committed "
                      "with the code; run `bir init`", self.findings())

    def test_real_kit_is_clean(self):
        self.assertEqual([], check_kit.main(None, BIR))

    def test_a_profile_still_placing_the_plans_is_told_to_drop_it(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\ndesign:\n  branch: design\nplans:\n  naming:\n    pattern: x\n")
        found = self.findings()
        for key in ("design.branch", "plans.naming"):
            self.assertIn(f".agents/project-profile.yaml: `{key}` is no longer a setting: a story's plan lives on the bir "
                          "branch, at .bir/stories/<id>/plan.md; delete it", found)

    def test_a_profile_still_setting_docs_publish_is_told_to_drop_it(self):
        self.write(".agents/project-profile.yaml", PROFILE + "\ndocs:\n  publish: pr\n")
        self.assertIn(".agents/project-profile.yaml: `docs.publish` is no longer a setting: grooming publishes a "
                      "story's prototype to the bir branch, under .bir/stories/<id>/prototype/, never to the default "
                      "branch; delete it", self.findings())

    def test_the_kit_never_names_docs_publish(self):
        self.write("kit/skills/x/SKILL.md", "---\nname: x\ndescription: x\n---\nRead `docs.publish` first.\n")
        self.assertTrue(any("retired profile key (docs.publish)" in f for f in self.findings()))

    def test_the_kit_never_names_a_retired_plan_key(self):
        self.write("kit/skills/x/SKILL.md", "---\nname: x\ndescription: x\n---\nRead `plans.dir` on `design.branch`.\n")
        self.assertTrue(any("retired profile key (plans.dir)" in f for f in self.findings()))

    def test_a_file_named_after_a_profile_root_is_not_a_key(self):
        self.write(".agents/project-profile.yaml", PROFILE)
        self.write("kit/skills/x/SKILL.md", "---\nname: x\ndescription: x\n---\nRun `kit/scripts/sprint.py` and sprint.py.\n")
        self.assertFalse(any("sprint.py" in f for f in self.findings()))

    def test_real_kit_with_the_template_profile_is_clean(self):
        self.write(".agents/project-profile.yaml", (BIR / "templates/project-profile.yaml").read_text())
        self.assertEqual([], check_kit.main(self.root, BIR))

    def test_changed_environment_prose_is_tight(self):
        for name, marker in (
            ("kit/LIFECYCLE.md", "**Evidence on request, with `bir-verify`:**"),
            ("kit/agents/README.md", "The ten agent definitions"),
        ):
            with self.subTest(file=name):
                path = BIR / name
                lines = path.read_text().splitlines()
                start = next(i for i, line in enumerate(lines, 1) if marker in line)
                end = next((i for i in range(start, len(lines) + 1) if not lines[i - 1].strip()), len(lines) + 1)
                for number in range(start, end):
                    self.assertLessEqual(len(lines[number - 1]), 80, f"{name}:{number}: line too long")
                for sentence in (s for n, s in check_kit._prose_sentences(path.read_text()) if n == start):
                    self.assertLessEqual(len(sentence.split()), 30, f"{name}:{start}: sentence too long: {sentence}")
                    self.assertNotIn(" — ", sentence, f"{name}:{start}: dash clause: {sentence}")


if __name__ == "__main__":
    unittest.main()
