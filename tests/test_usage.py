"""Tests for usage.py: what a session used, read from Claude Code's transcripts and from OpenCode's command line."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BIR / "kit/scripts"))
import usage  # noqa: E402

M = 1_000_000


def line(message, model="claude-opus-5-6", at="2026-12-28T10:00:00.000Z", **used):
    return json.dumps({"type": "assistant", "timestamp": at, "message": {"id": message, "model": model, "usage": used}}) + "\n"


class Claude(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / "projects/-shop"
        self.agents = self.project / "main-1/subagents"
        self.agents.mkdir(parents=True)
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": folder.name})
        env.start()
        self.addCleanup(env.stop)

    def agent(self, name, *lines, parent=None):
        (self.agents / f"agent-{name}.jsonl").write_text("".join(lines))
        (self.agents / f"agent-{name}.meta.json").write_text(json.dumps({"parentAgentId": parent} if parent else {}))

    def test_a_response_on_several_lines_counts_once(self):
        self.agent("a1", *[line("m1", input_tokens=10, output_tokens=5)] * 3, line("m2", input_tokens=1, output_tokens=2))
        owner, totals = usage.session("a1")
        self.assertEqual("main-1", owner)
        self.assertEqual((11, 7), (totals["claude-opus-5-6"]["in"], totals["claude-opus-5-6"]["out"]))

    def test_the_helpers_count_and_the_other_agents_do_not(self):
        self.agent("a1", line("m1", output_tokens=1))
        self.agent("h1", line("m2", output_tokens=10), parent="a1")
        self.agent("h2", line("m3", model="claude-haiku-5-5", output_tokens=100), parent="h1")
        self.agent("b1", line("m4", output_tokens=1000))
        totals = usage.session("a1")[1]
        self.assertEqual({"claude-opus-5-6": 11, "claude-haiku-5-5": 100}, {m: row["out"] for m, row in totals.items()})

    def test_the_price_of_each_kind_of_token(self):
        self.agent("a1", line("m1", input_tokens=M, output_tokens=M, cache_read_input_tokens=M, cache_creation_input_tokens=2 * M,
                              cache_creation={"ephemeral_5m_input_tokens": M, "ephemeral_1h_input_tokens": M}))
        row = usage.session("a1")[1]["claude-opus-5-6"]
        self.assertAlmostEqual(4 + 20 + 0.20 + 5 + 8, row["cost"])
        self.assertEqual("estimated", row["source"])

    def test_the_price_modifiers(self):
        self.assertAlmostEqual(40, usage.estimate("claude-opus-5-6", {"output_tokens": M, "speed": "fast"}))
        self.assertAlmostEqual(22, usage.estimate("claude-opus-5-6", {"output_tokens": M, "inference_geo": "us"}))
        self.assertAlmostEqual(0.03, usage.estimate("claude-opus-5-6", {"server_tool_use": {"web_search_requests": 3}}))
        self.assertAlmostEqual(0.01, usage.estimate("claude-haiku-5-5", {"input_tokens": 100_000}))
        self.assertAlmostEqual(0.0500005, usage.estimate("claude-haiku-5-5", {"input_tokens": 100_001}))

    def test_a_model_without_a_price_keeps_its_tokens(self):
        self.agent("a1", line("m1", model="claude-next-9", output_tokens=7))
        row = usage.session("a1")[1]["claude-next-9"]
        self.assertEqual((7, None), (row["out"], row["cost"]))

    def test_a_dated_model_a_synthetic_message_and_a_cut_line(self):
        self.agent("a1", line("m1", model="claude-haiku-4-5-20251001", output_tokens=M), line("m2", model="<synthetic>", output_tokens=9),
                   '{"type": "assistant", "message": {"usage"')
        self.assertEqual({"claude-haiku-4-5": 5.0}, {m: row["cost"] for m, row in usage.session("a1")[1].items()})

    def test_the_main_session_counts_from_a_time_on(self):
        (self.project / "main-1.jsonl").write_text(line("m1", at="2026-12-28T09:59:59.000Z", output_tokens=1)
                                                   + line("m2", at="2026-12-28T10:00:01.000Z", output_tokens=2))
        self.assertEqual(2, usage.own("main-1", 1798452000)["claude-opus-5-6"]["out"])

    def test_what_cannot_be_read_is_none(self):
        for name in ("missing", "../a1", "*"):
            self.assertIsNone(usage.session(name), name)
            self.assertIsNone(usage.own(name, 0), name)


def info(name, parent=None, cost=0.5, model="gpt-6", size=1):
    return {"id": name, **({"parentID": parent} if parent else {}), "model": {"id": model, "providerID": "x"}, "cost": cost,
            "tokens": {"input": size, "output": 2 * size, "reasoning": 3 * size, "cache": {"read": 4 * size, "write": 5 * size}}}


class OpenCode(unittest.TestCase):
    """The answers have the shape OpenCode 2.5.1 gives."""

    def setUp(self):
        self.answers = {}
        run = mock.patch.object(usage.subprocess, "run", side_effect=self.run_command)
        run.start()
        self.addCleanup(run.stop)

    def run_command(self, command, **_):
        answer = self.answers.get(command[-1])
        if isinstance(answer, Exception):
            raise answer
        return subprocess.CompletedProcess(command, answer is None, json.dumps(answer), "HTTP 404 Not Found")

    def have(self, session, *children):
        self.answers[f"/api/session/{session['id']}"] = {"data": session}
        self.answers[f"/api/session?parentID={session['id']}&limit=100"] = {"data": list(children), "cursor": {"next": "c1"}}

    def test_the_session_and_its_helpers(self):
        helper, deep = info("ses_2", "ses_1", size=10), info("ses_3", "ses_2", cost=0.25, model="glm", size=100)
        self.have(info("ses_1", "ses_main"), helper)
        self.have(helper, deep)
        self.have(deep)
        owner, totals = usage.session("ses_1")
        self.assertEqual("ses_main", owner)
        self.assertEqual({"in": 11, "out": 55, "cache_write": 55, "cache_read": 44, "cost": 1.0, "source": "harness"}, totals["gpt-6"])
        self.assertEqual((500, 0.25), (totals["glm"]["out"], totals["glm"]["cost"]))

    def test_the_next_page_of_helpers(self):
        self.have(info("ses_1"), *[info(f"ses_h{n}", "ses_1") for n in range(100)])
        for n in range(101):
            self.have(info(f"ses_h{n}", "ses_1"))
        self.answers["/api/session?cursor=c1&limit=100"] = {"data": [info("ses_h100", "ses_1")], "cursor": {}}
        self.assertEqual(102, usage.session("ses_1")[1]["gpt-6"]["in"])

    def test_the_main_session_counts_from_a_time_on(self):
        self.answers["ses_main"] = {"info": info("ses_main"), "messages": [
            {"type": "assistant", "time": {"created": 999_000}, **info("m1")},
            {"type": "user", "time": {"created": 1_000_000}},
            {"type": "assistant", "time": {"created": 1_000_000}, **info("m2", size=7)}]}
        self.assertEqual(7, usage.own("ses_main", 1000)["gpt-6"]["in"])

    def test_what_cannot_be_read_is_none(self):
        self.assertIsNone(usage.session("ses_gone"))
        for error in (FileNotFoundError("opencode"), subprocess.TimeoutExpired("opencode", 15)):
            self.answers["/api/session/ses_1"] = error
            self.assertIsNone(usage.session("ses_1"))
        self.answers["/api/session/ses_1"] = {"data": {"id": "ses_1"}}
        self.assertIsNone(usage.session("ses_1"))


class SinceLast(unittest.TestCase):
    def row(self, size, cost):
        return {"m": {**dict.fromkeys(usage.TOKENS, size), "cost": cost, "source": "harness"}}

    def test_only_what_was_added(self):
        self.assertEqual(self.row(3, 0.5), usage.since_last(self.row(5, 1.5), self.row(2, 1.0)))
        self.assertEqual({}, usage.since_last(self.row(5, 1.5), self.row(5, 1.5)))
        self.assertIsNone(usage.since_last(self.row(5, None), {})["m"]["cost"])


if __name__ == "__main__":
    unittest.main()
