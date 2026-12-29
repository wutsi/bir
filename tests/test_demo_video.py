"""Tests for demo-video.py: the storyboard's rules, the take, the conversion and the upload."""

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("demo_video", BIR / "kit/scripts/demo-video.py")
demo_video = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_video)

# A `playwright-cli` that keeps the code it was given, writes a video when asked to film, and answers $OUTCOME.
CLI_STUB = """#!/bin/sh
for a; do case "$a" in --filename=*) cp "${a#--filename=}" taken.js ;; esac; done
grep -q '"film": true' taken.js && echo webm > video/demo.webm
echo "$OUTCOME"
"""


def board(**changes):
    return {"title": "Saved travellers", "subtitle": "Customers retype their details.",
            "scenes": [{"title": "Save", "steps": [{"do": "click", "role": "button", "name": "Save"}]}],
            "closing": {"title": "On test", "lines": ["Next: edit"]}, **changes}


class Scratch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = Path(tmp.name).resolve() / "run"
        self.bin = Path(tmp.name).resolve() / "bin"
        self.run_dir.mkdir()
        self.bin.mkdir()
        self.file = self.run_dir / "storyboard.json"

    def write(self, value):
        self.file.write_text(json.dumps(value))

    def main(self, *args, **env):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"PATH": f"{self.bin}:/usr/bin:/bin", **env}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = demo_video.main(list(args))
        return code, out.getvalue(), err.getvalue()


class StoryboardTest(Scratch):
    def refused(self, value):
        self.write(value)
        code, _, err = self.main("check", "--storyboard", str(self.file))
        self.assertEqual(1, code)
        return err

    def step(self, **step):
        return self.refused(board(scenes=[{"title": "S", "steps": [step]}]))

    def test_a_good_storyboard_gives_its_length(self):
        self.write(board())
        code, out, _ = self.main("check", "--storyboard", str(self.file))
        self.assertEqual((0, "1 scene(s), about 0 min 12 s\n"), (code, out))

    def test_a_step_is_data_with_known_actions_only(self):
        self.assertIn("scene 1, step 1: unknown action 'run'", self.step(do="run", code="process.exit()"))
        self.assertIn("does not take code", self.step(do="click", text="Save", code="x"))

    def test_a_step_names_one_element(self):
        self.assertIn("exactly one of", self.step(do="click"))
        self.assertIn("exactly one of", self.step(do="click", text="Save", css="#save"))

    def test_a_demo_never_leaves_the_session_s_site(self):
        for path in ("https://evil.example.com/", "//evil.example.com/", "/\\evil.example.com", "orders"):
            with self.subTest(path=path):
                self.assertIn("starts with one `/`", self.step(do="goto", path=path))

    def test_a_wait_is_short(self):
        self.assertIn("10 at most", self.step(do="wait", seconds=60))
        self.assertIn("is a number", self.step(do="wait", seconds="5"))

    def test_the_slides_are_required(self):
        self.assertIn("`title` is a required text", self.refused(board(title="")))
        self.assertIn("`closing` is an object", self.refused(board(closing=None)))
        self.assertIn("one scene or more", self.refused(board(scenes=[])))

    def test_a_longer_text_stays_longer_within_limits(self):
        self.assertEqual(3000, demo_video.reading_ms("Save"))
        self.assertEqual(5000, demo_video.reading_ms("one two three four five", "six seven eight nine ten"))
        self.assertEqual(10000, demo_video.reading_ms("word " * 80))


class TakeTest(Scratch):
    def setUp(self):
        super().setUp()
        (self.bin / "playwright-cli").write_text(CLI_STUB)
        (self.bin / "playwright-cli").chmod(0o755)
        self.write(board())

    def play(self, command, outcome='{"ok": true}', *more):
        return self.main(command, "--run", str(self.run_dir), "--session", "demo", "--storyboard", str(self.file), *more,
                         OUTCOME=outcome)

    def test_a_record_writes_the_video_and_leaves_no_code(self):
        code, out, err = self.play("record", '{"ok": true}', "--mask", ".email")
        self.assertEqual(0, code, err)
        self.assertIn(str(self.run_dir / "video/demo.webm"), out)
        self.assertIn('.email', (self.run_dir / "taken.js").read_text())
        self.assertFalse((self.run_dir / ".private/take.js").exists())

    def test_a_failed_step_is_named_and_leaves_no_half_video(self):
        code, _, err = self.play("record", '{"ok": false, "at": "scene 1, step 1 (click)", "error": "Timeout"}')
        self.assertEqual(1, code)
        self.assertIn("stopped at scene 1, step 1 (click): Timeout", err)
        self.assertFalse((self.run_dir / "video/demo.webm").exists())

    def test_a_failed_rehearsal_keeps_the_last_take(self):
        self.play("record")
        self.assertEqual(1, self.play("rehearse", '{"ok": false, "at": "scene 1", "error": "x"}')[0])
        self.assertTrue((self.run_dir / "video/demo.webm").exists())

    def test_no_answer_from_the_browser_is_an_error(self):
        self.assertEqual(1, self.play("record", "Error: session not open")[0])


class FilesTest(Scratch):
    def setUp(self):
        super().setUp()
        self.video = self.run_dir / "my demo.mp4"
        self.video.write_text("mp4")

    def upload(self, command, *args):
        return self.main("publish", "--file", str(self.video), "--id", "PRD-001", *args, "--", command)

    def test_the_upload_gets_the_file_and_the_id_and_gives_its_url(self):
        code, out, err = self.upload("test -f {file} && echo uploading && echo https://cdn.example.com/{id}.mp4")
        self.assertEqual((0, "https://cdn.example.com/PRD-001.mp4\n"), (code, out), err)

    def test_a_failed_upload_says_where_the_video_is(self):
        code, _, err = self.upload("echo denied {file} >&2; exit 3")
        self.assertEqual(1, code)
        self.assertIn(f"exited (3); the video is still at {self.video}", err)

    def test_an_upload_without_a_url_is_not_a_success(self):
        code, _, err = self.upload("echo done {file}")
        self.assertEqual(1, code)
        self.assertIn("check before a retry", err)

    def test_a_command_without_the_file_is_refused(self):
        self.assertIn("names no {file}", self.upload("echo https://x")[2])

    def test_no_ffmpeg_keeps_the_webm(self):
        (self.run_dir / "video").mkdir()
        (self.run_dir / "video/demo.webm").write_text("webm")
        with mock.patch.object(demo_video.shutil, "which", return_value=None):
            code, _, err = self.main("convert", "--run", str(self.run_dir))
        self.assertEqual(1, code)
        self.assertIn("the video stays a WebM", err)


if __name__ == "__main__":
    unittest.main()
