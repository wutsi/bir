"""Tests for demo.py: sessions, the local set-up and tear-down, the comment and the contact sheet."""

import base64
import importlib.util
import json
import os
import signal
import socket
import stat
import subprocess
import sys
import time
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("demo", BIR / "kit/scripts/demo.py")
demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo)

def manifest(**overrides):
    value = {
        "story": 123, "title": "Saved searches", "target": "local", "run": "20261218T101500Z",
        "url": "http://localhost:8081", "commit": "abc1234def", "pr": 45, "mocked": True,
        "viewports": [{"name": "mobile", "width": 390}, {"name": "desktop", "width": 1440}],
        "entries": [{
            "ac": "AC2", "title": "Save button appears on results", "as": "admin",
            "steps": [{"text": 'Click "Save search"', "shots": {"mobile": "AC2-1-mobile.webp",
                                                                 "desktop": "AC2-1-desktop.webp"}}],
            "expect": ['A toast reads "Search saved"'],
            "final": {"mobile": "AC2-end-mobile.webp", "desktop": "AC2-end-desktop.webp"},
            "prototype": {"mobile": "AC2-prototype-mobile.webp"},
        }],
        "footer": "<sub>presenter · model · harness</sub>",
    }
    value.update(overrides)
    return value


class SessionTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.private = Path(self._tmp.name) / ".private/s"

    def tearDown(self):
        self._tmp.cleanup()

    def test_origins_are_the_url_and_the_extra_ones_only(self):
        config = demo.session_config("https://test.example.com/orders/new", ["https://api.example.com/v1",
                                     "https://id.example.com"], None, None, [], [], self.private)
        self.assertEqual(["https://api.example.com", "https://id.example.com", "https://test.example.com"],
                         config["network"]["allowedOrigins"])
        self.assertTrue(config["browser"]["isolated"])

    def test_size_sets_the_viewport(self):
        config = demo.session_config("https://a.example", [], "1440x900", None, [], [], self.private)
        self.assertEqual({"width": 1440, "height": 900}, config["browser"]["contextOptions"]["viewport"])
        with self.assertRaises(demo.DemoError):
            demo.session_config("https://a.example", [], "wide", None, [], [], self.private)

    def test_a_relative_url_is_refused(self):
        with self.assertRaises(demo.DemoError):
            demo.session_config("/orders", [], None, None, [], [], self.private)

    def test_headers_and_cookies_come_from_the_environment(self):
        with mock.patch.dict(os.environ, {"DEMO_TOKEN": "tok", "DEMO_SID": "sid"}):
            config = demo.session_config("https://a.example", [], None, None, [("sid", "DEMO_SID")],
                                         [("Authorization", "DEMO_TOKEN")], self.private)
        context = config["browser"]["contextOptions"]
        self.assertEqual({"Authorization": "tok"}, context["extraHTTPHeaders"])
        state = Path(context["storageState"])
        self.assertEqual("sid", json.loads(state.read_text())["cookies"][0]["value"])
        self.assertEqual(0o600, stat.S_IMODE(state.stat().st_mode))

    def test_an_unset_variable_is_named_never_guessed(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(demo.DemoError, r"\$\{DEMO_TOKEN\} is not set"):
                demo.session_config("https://a.example", [], None, None, [], [("X", "DEMO_TOKEN")], self.private)

    def test_secrets_file_holds_name_value_lines(self):
        with mock.patch.dict(os.environ, {"DEMO_USER": "u", "DEMO_PASSWORD": "p"}):
            self.assertEqual("DEMO_USER=u\nDEMO_PASSWORD=p\n", demo.secrets_file(["DEMO_USER", "DEMO_PASSWORD"]))
        with mock.patch.dict(os.environ, {"DEMO_X": "a\nb"}):
            with self.assertRaises(demo.DemoError):
                demo.secrets_file(["DEMO_X"])

    def test_pairs_need_name_and_variable(self):
        self.assertEqual([("sid", "DEMO_SID")], demo._pairs(["sid=DEMO_SID"], "--cookie"))
        with self.assertRaises(demo.DemoError):
            demo._pairs(["sid"], "--cookie")


class ShotTest(unittest.TestCase):
    def test_code_names_the_format_masks_and_scale(self):
        code = demo.shot_code("webp", 75, 2, ["[data-sensitive]"])
        self.assertIn('"image/webp"', code)
        self.assertIn('["[data-sensitive]"]', code)
        self.assertIn("Math.min(1, 2 / ratio)", code)
        with self.assertRaises(demo.DemoError):
            demo.shot_code("png", 75, 2, [])

    def test_decode_accepts_the_raw_json_string(self):
        data = base64.b64encode(b"RIFF....WEBP").decode()
        self.assertEqual(b"RIFF....WEBP", demo.decode_data_url(json.dumps(f"data:image/webp;base64,{data}"), "webp"))

    def test_decode_refuses_a_png_fallback(self):
        with self.assertRaisesRegex(demo.DemoError, "did not encode webp"):
            demo.decode_data_url('"data:image/png;base64,AAAA"', "webp")


class RenderTest(unittest.TestCase):
    def test_header_says_it_is_not_a_verification(self):
        text = demo.render_comment(manifest(), None)
        self.assertIn("## Demo — #123 Saved searches", text)
        self.assertIn("local · http://localhost:8081 · PR #45 @ `abc1234` · mock backend · mobile, desktop", text)
        self.assertIn("A walkthrough, not a verification", text)
        self.assertNotIn("kept", text)
        self.assertIn("<!-- bir-demo story=123 target=local run=20261218T101500Z head=abc1234def -->", text)
        self.assertTrue(text.rstrip().endswith("<sub>presenter · model · harness</sub>"))

    def test_a_live_backend_says_nothing_of_a_mock(self):
        self.assertIn("· PR #45 @ `abc1234` · mobile, desktop", demo.render_comment(manifest(mocked=False), None))

    def test_primary_viewport_is_the_first_column(self):
        text = demo.render_comment(manifest(), None)
        self.assertIn("| Step | mobile | desktop |", text)
        self.assertIn('<img src="images/AC2-1-mobile.webp" width="220"> | <img src="images/AC2-1-desktop.webp" '
                      'width="360">', text)

    def test_published_images_use_raw_links_to_the_run_on_the_bir_branch(self):
        text = demo.render_comment(manifest(), demo.published_base("o/r"))
        self.assertIn("https://github.com/o/r/blob/bir/.bir/demos/123/local/20261218T101500Z/images/AC2-1-mobile.webp"
                      "?raw=true", text)

    def test_a_replay_failure_and_a_missing_shot(self):
        entry = manifest()["entries"][0]
        entry["replay_failures"] = {"desktop": 'step 1 ("Click \\"Save search\\""): no such button'}
        entry["steps"][0]["shots"].pop("desktop")
        text = demo.render_comment(manifest(entries=[entry]), None)
        self.assertIn("**Couldn't replay on desktop** at step 1", text)
        self.assertIn('width="220"> | — |', text)

    def test_pipes_in_steps_are_escaped(self):
        entry = manifest()["entries"][0]
        entry["steps"][0]["text"] = "Pick a | b"
        self.assertIn("Pick a \\| b", demo.render_comment(manifest(entries=[entry]), None))

    def test_skipped_entries_are_listed(self):
        text = demo.render_comment(manifest(skipped=["AC5 starts on api"]), None)
        self.assertIn("Not replayed: AC5 starts on api.", text)

    def test_index_is_a_contact_sheet_with_relative_images(self):
        page = demo.render_index(manifest())
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn('src="images/AC2-1-mobile.webp"', page)
        self.assertIn("not a verification", page)

    def test_render_refuses_a_manifest_naming_missing_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / "manifest.json").write_text(json.dumps(manifest()))
            (run / "images").mkdir()
            (run / "images/AC2-1-mobile.webp").write_bytes(b"x")
            with self.assertRaisesRegex(demo.DemoError, "AC2-1-desktop.webp"):
                demo.render(mock.Mock(run=str(run), repo=None))


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    # A zombie (exited, not yet reaped by its parent) counts as gone.
    try:
        with open(f"/proc/{pid}/stat") as handle:
            return handle.read().split()[2] != "Z"
    except OSError:
        state = os.popen(f"ps -o stat= -p {pid}").read().strip()
        return bool(state) and not state.startswith("Z")


class LifecycleTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self._tmp.name) / "run"
        self.run_dir.mkdir()
        self.cwd = Path(self._tmp.name) / "worktree"
        self.cwd.mkdir()
        self._out = mock.patch("builtins.print")
        self._out.start()

    def tearDown(self):
        demo.down(types.SimpleNamespace(run=str(self.run_dir)))
        self._out.stop()
        self._tmp.cleanup()

    def up(self, command, ready=None, timeout=20, name="app"):
        return demo.up(types.SimpleNamespace(run=str(self.run_dir), name=name, cwd=str(self.cwd), ready=ready, timeout=timeout,
                                 step=[command]))

    def steps(self):
        return json.loads((self.run_dir / ".private/steps.json").read_text())

    def test_up_starts_a_background_step_and_waits_until_its_url_answers(self):
        port = free_port()
        self.assertEqual(0, self.up(f"{sys.executable} -m http.server {port} --bind 127.0.0.1",
                                    ready=f"http://127.0.0.1:{port}/"))
        (step,) = self.steps()
        self.assertTrue(alive(step["pid"]))
        self.assertEqual("app", step["name"])

    def test_up_waits_for_a_tcp_port(self):
        port = free_port()
        self.assertEqual(0, self.up(f"{sys.executable} -m http.server {port} --bind 127.0.0.1", ready=f"tcp:{port}"))

    def test_up_runs_in_the_worktree_and_logs_privately(self):
        self.up("pwd; sleep 30", ready=None)
        time.sleep(0.5)
        log = (self.run_dir / ".private/logs/app.log").read_text()
        self.assertEqual(str(self.cwd.resolve()), Path(log.strip()).resolve().as_posix())

    def test_a_step_that_exits_before_it_is_ready_fails_with_its_last_lines(self):
        with self.assertRaisesRegex(demo.DemoError, r"(?s)app exited \(3\) before it was ready.*boom"):
            self.up("echo boom; exit 3", ready=f"tcp:{free_port()}")

    def test_a_step_never_ready_times_out_and_is_stopped(self):
        with self.assertRaisesRegex(demo.DemoError, "app was not ready"):
            self.up("sleep 30", ready=f"tcp:{free_port()}", timeout=1)
        (step,) = self.steps()
        self.assertFalse(alive(step["pid"]))

    def test_down_stops_every_step_and_its_children(self):
        self.up("sleep 300 & echo $! > child.pid; wait", name="a")
        self.up("sleep 300", name="b")
        time.sleep(0.5)
        child = int((self.cwd / "child.pid").read_text())
        pids = [step["pid"] for step in self.steps()] + [child]
        self.assertEqual(0, demo.down(types.SimpleNamespace(run=str(self.run_dir))))
        self.assertFalse(any(alive(pid) for pid in pids))
        self.assertEqual([], self.steps())

    def test_the_command_line_takes_the_command_after_two_dashes(self):
        port = free_port()
        script = str(BIR / "kit/scripts/demo.py")
        base = ["--run", str(self.run_dir), "--cwd", str(self.cwd)]
        started = subprocess.run([sys.executable, script, "up", *base, "--name", "web", "--ready", f"tcp:{port}", "--",
                                  sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                                 capture_output=True, text=True)
        self.assertEqual(0, started.returncode, started.stderr)
        failed = subprocess.run([sys.executable, script, "exec", *base, "--name", "bad", "--", 'echo "it broke"; exit 4'],
                                capture_output=True, text=True)
        self.assertEqual(1, failed.returncode)
        self.assertIn("it broke", failed.stderr)
        stopped = subprocess.run([sys.executable, script, "down", "--run", str(self.run_dir)], capture_output=True, text=True)
        self.assertIn("stopped 1 step(s)", stopped.stdout)

    def test_down_with_nothing_started_is_fine(self):
        self.assertEqual(0, demo.down(types.SimpleNamespace(run=str(self.run_dir))))

    def test_exec_runs_a_one_shot_step(self):
        args = types.SimpleNamespace(run=str(self.run_dir), name="seed", cwd=str(self.cwd), timeout=10, step=["echo ok > seeded"])
        self.assertEqual(0, demo.exec_step(args))
        self.assertTrue((self.cwd / "seeded").exists())

    def test_a_failed_one_shot_step_names_its_last_lines(self):
        args = types.SimpleNamespace(run=str(self.run_dir), name="seed", cwd=str(self.cwd), timeout=10, step=["echo nope; exit 2"])
        with self.assertRaisesRegex(demo.DemoError, r"(?s)seed exited \(2\).*nope"):
            demo.exec_step(args)


if __name__ == "__main__":
    unittest.main()
