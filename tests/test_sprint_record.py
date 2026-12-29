"""Tests for sprint-record.py: the Ready stories, and a sprint's records here and on the bir branch."""

import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_gh  # noqa: E402
from fake_gh import reply  # noqa: E402

BIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BIR / "kit/scripts"))
sprint_record = importlib.import_module("sprint-record")
record = sprint_record.record

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}
SID = "2026-12-28-x"
OTHER = "2026-12-01-search"
FOLDER = f".bir/sprints/{SID}"
TRAILER = "AI-Agent: bir"
END = '2026-12-28T11:00:00Z event="run.end" shipped="1"\n'
START = '2026-12-28T10:00:00Z event="run.start"\n'
PROFILE = """repository:
  story_ref: "Refs #<id>"
tracker:
  project: shop
  statuses:
    backlog: Backlog
    triaged: Triaged
    ready: Ready to build
    in_progress: In progress
    review: In review
    deploying: Deploying
    in_testing: In Testing
    done: Done
"""


def item(number, status, title, kind="Issue"):
    return {"id": f"I{number}", "status": status, "title": title, "content": {"number": number, "type": kind}}


ITEMS = [item(7, "Ready to build", "Add a cart"), item(8, "Done", "Old"),
         item(9, "Ready to build", "A pull", "PullRequest"), item(10, "Ready to build", "Pay by card")]
RULES = [
    ["repo view --json nameWithOwner", [reply("o/r\n")]],
    ["repo view --json owner", [reply("o\n")]],
    ["project list", [reply(json.dumps({"projects": [{"id": "P", "number": 1, "title": "shop",
                                                      "owner": {"login": "o"}}]}))]],
    ["project field-list", [reply(json.dumps({"fields": [{"id": "F", "name": "Status", "options": []}]}))]],
    ["project item-list", [reply(json.dumps({"items": ITEMS}))]],
]


class SprintRecordTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.local = self.tmp / "local"
        self.remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "--quiet", "--bare", str(self.remote)], check=True)
        subprocess.run(["git", "init", "--quiet", str(self.local)], check=True)
        self.write(".agents/project-profile.yaml", PROFILE)
        env = fake_gh.install(self.tmp / "gh", RULES)
        self._env = mock.patch.dict(os.environ, {**GIT_ENV, "PATH": env["PATH"]})
        self._env.start()
        self.cwd = os.getcwd()
        os.chdir(self.local)

    def tearDown(self):
        os.chdir(self.cwd)
        self._env.stop()
        self._tmp.cleanup()

    def write(self, path, text):
        file = self.local / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def log(self, text, sprint=SID):
        self.write(f".bir/sprints/{sprint}/events.log", text)

    def run_script(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sprint_record.main(list(argv), remote=str(self.remote))
        return code, out.getvalue(), err.getvalue()

    def ok(self, *argv):
        code, out, err = self.run_script(*argv)
        self.assertEqual((0, ""), (code, err))
        return out

    def publish(self, sprint=SID):
        return self.ok("publish", sprint, "--trailer", TRAILER)

    def forget(self, sprint=SID):
        folder = self.local / f".bir/sprints/{sprint}"
        for file in folder.iterdir():
            file.unlink()
        folder.rmdir()

    def git(self, *args):
        return subprocess.run(["git", "--git-dir", str(self.remote), *args], capture_output=True, text=True,
                              check=True).stdout

    def test_ready_lists_the_ready_issues_with_their_titles(self):
        self.assertEqual("7\tAdd a cart\n10\tPay by card\n", self.ok("ready"))

    def test_publish_writes_the_sprint_folder_and_prints_its_url(self):
        self.log(START)
        self.assertEqual(f"https://github.com/o/r/tree/bir/{FOLDER}\n", self.publish())
        self.assertEqual(f"{FOLDER}/events.log\n", self.git("ls-tree", "-r", "--name-only", "bir"))
        message = self.git("log", "-1", "--format=%B", "bir")
        self.assertTrue(message.startswith(f"sprint: {SID}\n"))
        self.assertIn(TRAILER, message)

    def test_publish_leaves_every_other_path_on_the_branch_untouched(self):
        self.write(".bir/plans/12-a.md", "plan\n")
        with redirect_stdout(io.StringIO()):
            record.main(["publish", "--path", ".bir/plans/12-a.md", "--repo", "o/r", "--remote", str(self.remote)])
        self.log(START)
        self.publish()
        self.assertEqual("plan\n", self.git("show", "bir:.bir/plans/12-a.md"))

    def test_fetch_restores_the_sprint_folder_and_prints_it(self):
        self.log(START)
        self.publish()
        self.forget()
        self.assertEqual(f"{self.local / FOLDER}\n", self.ok("fetch", SID))
        self.assertEqual(START, (self.local / FOLDER / "events.log").read_text())

    def test_fetch_never_overwrites_a_local_sprint(self):
        self.log(START)
        self.publish()
        code, _, err = self.run_script("fetch", SID)
        self.assertEqual(1, code)
        self.assertRegex(err, "^sprint-record: .*never overwritten")

    def test_list_says_where_each_sprint_is_and_whether_it_finished(self):
        self.log(START + END, OTHER)
        self.publish(OTHER)
        self.forget(OTHER)
        self.log(START)
        self.publish()
        self.log(START, "2026-12-29-here")
        self.write(".bir/sprints/2026-12-30-empty/run.md", "# Sprint\n")
        self.write(".bir/sprints/not-a-sprint/events.log", END)
        self.assertEqual(f"{OTHER}\tpublished\tfinished\n"
                         f"{SID}\tboth\tunfinished\n"
                         "2026-12-29-here\there\tunfinished\n"
                         "2026-12-30-empty\there\tno log\n", self.ok("list"))

    def test_list_finds_the_end_in_either_log_and_not_in_a_value(self):
        self.log(START)
        self.publish()
        self.log(START + END)
        self.log('2026-12-28T10:00:00Z event="run.stop" reason="event=\\"run.end\\""\n', OTHER)
        self.assertEqual(f"{OTHER}\there\tunfinished\n{SID}\tboth\tfinished\n", self.ok("list"))

    def test_a_missing_bir_branch_is_an_empty_published_list(self):
        self.assertEqual("", self.ok("list"))
        self.log(START)
        self.assertEqual(f"{SID}\there\tunfinished\n", self.ok("list"))
        self.assertEqual("here\n", self.ok("compare", SID))

    def test_compare_names_the_side_with_the_longer_log(self):
        self.log(START + END)
        self.publish()
        self.assertEqual("same\n", self.ok("compare", SID))
        self.log(START)
        self.assertEqual("published\n", self.ok("compare", SID))
        self.log(START + END + END)
        self.assertEqual("here\n", self.ok("compare", SID))
        self.forget()
        self.assertEqual("published\n", self.ok("compare", SID))

    def test_a_bad_sprint_id_is_refused(self):
        self.write(".bir/prd/x.md", "x\n")
        for command in (["compare"], ["fetch"], ["publish", "--trailer", TRAILER]):
            for sprint in ("../prd", "x/y", f"{SID}/..", f"{SID}\n"):
                with self.subTest(command=command[0], sprint=sprint):
                    code, out, err = self.run_script(*command, sprint)
                    self.assertEqual((1, ""), (code, out))
                    self.assertTrue(err.startswith("sprint-record: "), err)
        self.assertEqual("", self.git("branch", "--list", "bir"))

    def test_a_record_refusal_exits_1(self):
        code, _, err = self.run_script("publish", SID, "--trailer", TRAILER)
        self.assertEqual(1, code)
        self.assertRegex(err, "^sprint-record: no such file or folder")

    def test_an_unreadable_profile_is_refused(self):
        (self.local / ".agents/project-profile.yaml").unlink()
        code, out, err = self.run_script("ready")
        self.assertEqual((1, ""), (code, out))
        self.assertRegex(err, "^sprint-record: .*missing")

    def test_publish_refuses_a_symlink_in_the_sprints_path_or_folder(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        (outside / "secret").write_text("secret\n")
        self.log(START)
        for path in (".bir", ".bir/sprints", FOLDER):
            with self.subTest(path=path):
                link, real = self.local / path, self.tmp / "real"
                link.rename(real)
                link.symlink_to(real)
                self.refuses_the_link(link)
                link.unlink()
                real.rename(link)
        (self.local / FOLDER / "sub").mkdir()
        for name, target in (("run.md", outside / "secret"), ("notes", outside), ("sub/.hidden", outside / "secret"),
                             ("gone", self.tmp / "missing")):
            with self.subTest(entry=name):
                link = self.local / FOLDER / name
                link.symlink_to(target)
                self.refuses_the_link(link)
                link.unlink()
        self.publish()

    def refuses_the_link(self, link):
        code, out, err = self.run_script("publish", SID, "--trailer", TRAILER)
        self.assertEqual((1, ""), (code, out))
        self.assertEqual(f"sprint-record: {link} is a symlink: nothing is published through one\n", err)
        self.assertEqual("", self.git("branch", "--list", "bir"))

    def test_an_unreadable_published_file_exits_1(self):
        self.log(START)
        self.publish()
        self.forget()
        git = self.tmp / "gh/git"
        git.write_text('#!/bin/sh\nif [ "$1" = cat-file ]; then echo "fatal: bad file" >&2; exit 128; fi\n'
                       f'exec "{shutil.which("git")}" "$@"\n')
        git.chmod(0o755)
        for command in (["list"], ["compare", SID], ["fetch", SID]):
            with self.subTest(command=command[0]):
                code, out, err = self.run_script(*command)
                self.assertEqual((1, ""), (code, out))
                self.assertRegex(err, r"\Asprint-record: .*cat-file.*\n\Z")

    def test_compare_with_an_unreachable_remote_exits_1(self):
        self.log(START)
        self.remote.rename(self.tmp / "moved.git")
        code, out, err = self.run_script("compare", SID)
        self.assertEqual((1, ""), (code, out))
        self.assertTrue(err.startswith("sprint-record: git ls-remote"), err)

    def test_no_command_takes_a_path_a_remote_a_root_or_a_repository(self):
        for command in (["ready"], ["list"], ["compare", SID], ["fetch", SID], ["publish", SID, "--trailer", TRAILER]):
            for option in ("--path", "--remote", "--root", "--repo"):
                err = io.StringIO()
                with self.subTest(command=command[0], option=option), redirect_stderr(err):
                    with self.assertRaises(SystemExit) as refused:
                        sprint_record.main([*command, option, "x"])
                    self.assertEqual(2, refused.exception.code)
                    self.assertIn(f"unrecognized arguments: {option}", err.getvalue())


if __name__ == "__main__":
    unittest.main()
