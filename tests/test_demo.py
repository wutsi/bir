"""Tests for demo.py: sessions, the comment and contact sheet, and the storage on a scratch remote."""

import base64
import importlib.util
import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("demo", BIR / "kit/scripts/demo.py")
demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo)

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}


def manifest(**overrides):
    value = {
        "story": 123, "title": "Saved searches", "target": "test", "run": "20261218T101500Z",
        "url": "https://test.example.com", "commit": "abc1234def", "kept_days": 30,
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
        self.assertIn("test · https://test.example.com @ `abc1234` · mobile, desktop", text)
        self.assertIn("A walkthrough, not a verification", text)
        self.assertIn("kept 30 days after the story is done", text)
        self.assertIn("<!-- bir-demo story=123 target=test run=20261218T101500Z -->", text)
        self.assertTrue(text.rstrip().endswith("<sub>presenter · model · harness</sub>"))

    def test_no_commit_says_so(self):
        self.assertIn("commit not verified", demo.render_comment(manifest(commit=None), None))

    def test_primary_viewport_is_the_first_column(self):
        text = demo.render_comment(manifest(), None)
        self.assertIn("| Step | mobile | desktop |", text)
        self.assertIn('<img src="images/AC2-1-mobile.webp" width="220"> | <img src="images/AC2-1-desktop.webp" '
                      'width="360">', text)

    def test_published_images_use_raw_links(self):
        text = demo.render_comment(manifest(), "https://github.com/o/r/blob/demo")
        self.assertIn("https://github.com/o/r/blob/demo/123/test/20261218T101500Z/AC2-1-mobile.webp?raw=true", text)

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
                demo.render(mock.Mock(run=str(run), base=None))


class StorageTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "--quiet", "--bare", str(self.remote)], check=True)
        self._env = mock.patch.dict(os.environ, GIT_ENV)
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()

    def run_dir(self, story, run, target="test"):
        folder = self.tmp / f"runs/{story}-{target}-{run}"
        images = folder / "images"
        images.mkdir(parents=True)
        value = manifest(story=story, run=run, target=target)
        for entry in value["entries"]:
            for name in demo._referenced(value):
                (images / name).write_bytes(f"{story}{run}{name}".encode())
        (folder / "manifest.json").write_text(json.dumps(value))
        demo.render(mock.Mock(run=str(folder), base=None))
        return folder

    def args(self, **values):
        return mock.Mock(repo="o/r", branch="demo", remote=str(self.remote), trailer="AI-Agent: presenter", **values)

    def files(self):
        out = subprocess.run(["git", "--git-dir", str(self.remote), "ls-tree", "-r", "--name-only", "demo"],
                             capture_output=True, text=True, check=True).stdout
        return set(out.split())

    def commits(self):
        out = subprocess.run(["git", "--git-dir", str(self.remote), "rev-list", "demo"],
                             capture_output=True, text=True, check=True).stdout
        return out.split()

    def test_first_publish_creates_the_orphan_branch(self):
        self.assertEqual(0, demo.publish(self.args(run=str(self.run_dir(123, "r1")))))
        self.assertIn("123/test/r1/AC2-1-mobile.webp", self.files())
        self.assertIn("123/test/r1/index.html", self.files())
        self.assertEqual(1, len(self.commits()))

    def test_publish_replaces_the_older_run_of_the_same_target_only(self):
        demo.publish(self.args(run=str(self.run_dir(123, "r1"))))
        demo.publish(self.args(run=str(self.run_dir(123, "l1", target="local"))))
        demo.publish(self.args(run=str(self.run_dir(124, "r1"))))
        demo.publish(self.args(run=str(self.run_dir(123, "r2"))))
        names = self.files()
        self.assertFalse(any(n.startswith("123/test/r1/") for n in names))
        self.assertIn("123/test/r2/index.html", names)
        self.assertIn("123/local/l1/index.html", names)
        self.assertIn("124/test/r1/index.html", names)
        self.assertEqual(4, len(self.commits()))

    def test_private_files_are_never_published(self):
        folder = self.run_dir(123, "r1")
        (folder / ".private/s").mkdir(parents=True)
        (folder / ".private/s/secrets.env").write_text("DEMO_PASSWORD=p\n")
        demo.publish(self.args(run=str(folder)))
        self.assertFalse(any(".private" in n or n.endswith("comment.md") for n in self.files()))

    def test_prune_rewrites_the_branch_as_one_commit(self):
        demo.publish(self.args(run=str(self.run_dir(123, "r1"))))
        demo.publish(self.args(run=str(self.run_dir(124, "r1"))))
        self.assertEqual(0, demo.prune(self.args(drop=["#123"])))
        self.assertEqual(1, len(self.commits()))
        self.assertTrue(all(n.startswith("124/") for n in self.files()))

    def test_list_names_each_story_and_its_runs(self):
        demo.publish(self.args(run=str(self.run_dir(123, "r1"))))
        with mock.patch("builtins.print") as printed:
            demo.list_runs(self.args())
        self.assertEqual({"123": ["test/r1"]}, json.loads(printed.call_args[0][0]))

    def test_a_branch_the_presenter_did_not_write_is_never_touched(self):
        work = self.tmp / "someone"
        subprocess.run(["git", "init", "--quiet", str(work)], check=True)
        (work / "x.txt").write_text("theirs\n")
        subprocess.run(["git", "-C", str(work), "add", "x.txt"], check=True)
        subprocess.run(["git", "-C", str(work), "commit", "--quiet", "-m", "theirs"], check=True)
        subprocess.run(["git", "-C", str(work), "push", "--quiet", str(self.remote), "HEAD:refs/heads/demo"], check=True)
        with self.assertRaisesRegex(demo.DemoError, "not written by the presenter"):
            demo.publish(self.args(run=str(self.run_dir(123, "r1"))))
        with self.assertRaisesRegex(demo.DemoError, "not written by the presenter"):
            demo.prune(self.args(drop=["123"]))
        self.assertEqual({"x.txt"}, self.files())

    def test_prune_without_a_branch_does_nothing(self):
        self.assertEqual(0, demo.prune(self.args(drop=["1"])))


if __name__ == "__main__":
    unittest.main()
