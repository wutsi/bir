"""Tests for tools/release.py: kit/VERSION and the changelog move together, and a version is never reused."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("release", BIR / "tools/release.py")
release = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release)

CHANGELOG = "# Changelog\n\n## Unreleased\n\n- next\n\n## v0.2.1\n\n- one\n- two\n\n## v0.2.0\n\n- zero\n"


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "kit").mkdir()
        self.write("0.2.1", CHANGELOG)

    def write(self, version, changelog):
        (self.root / "kit/VERSION").write_text(version + "\n")
        (self.root / "CHANGELOG.md").write_text(changelog)

    def test_the_repository_itself_passes(self):
        self.assertEqual([], release.check(BIR))

    def test_unreleased_work_on_top_of_a_tagged_version_passes(self):
        self.assertEqual([], release.check(self.root, ["v0.2.0", "v0.2.1"]))

    def test_a_release_bumps_both(self):
        self.write("0.2.2", CHANGELOG.replace("## Unreleased", "## v0.2.2"))
        self.assertEqual([], release.check(self.root, ["v0.2.0", "v0.2.1"]))

    def test_a_version_bump_without_its_changelog_heading_fails(self):
        self.write("0.2.2", CHANGELOG)
        self.assertIn("first version heading is `## v0.2.1`", release.check(self.root, ["v0.2.1"])[0])

    def test_a_changelog_heading_without_the_version_bump_fails(self):
        self.write("0.2.1", CHANGELOG.replace("## Unreleased", "## v0.2.2"))
        self.assertIn("kit/VERSION says v0.2.1", release.check(self.root, ["v0.2.1"])[0])

    def test_an_older_untagged_version_fails(self):
        self.write("0.1.9", CHANGELOG.replace("## Unreleased", "## v0.1.9"))
        self.assertIn("not newer than the newest release, v0.2.1", release.check(self.root, ["v0.2.0", "v0.2.1"])[0])

    def test_a_version_that_is_not_semver_fails(self):
        self.write("0.2", CHANGELOG)
        self.assertIn("not X.Y.Z", release.check(self.root, [])[0])

    def test_notes_are_the_version_section(self):
        self.assertEqual("- one\n- two\n", release.notes(self.root))

    def test_notes_of_the_last_section(self):
        self.write("0.2.0", "## v0.2.0\n\n- zero\n")
        self.assertEqual("- zero\n", release.notes(self.root))


if __name__ == "__main__":
    unittest.main()
