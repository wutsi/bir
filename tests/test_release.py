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


    def test_bump_releases_the_unreleased_entries_as_the_next_patch(self):
        self.assertEqual("0.2.2", release.bump(self.root, released=["v0.2.1", "v0.2.0"]))
        self.assertEqual("0.2.2\n", (self.root / "kit/VERSION").read_text())
        changelog = (self.root / "CHANGELOG.md").read_text()
        self.assertIn("## Unreleased\n\n## v0.2.2\n\n- next", changelog)
        self.assertIsNone(release.bump(self.root, released=["v0.2.2", "v0.2.1", "v0.2.0"]))
        self.assertEqual([], release.check(self.root, released=["v0.2.1", "v0.2.0"]))

    def test_bump_goes_past_a_tag_newer_than_the_version(self):
        self.assertEqual("0.2.4", release.bump(self.root, released=["v0.2.3", "v0.2.1"]))

    def test_bump_a_minor_or_a_major(self):
        self.assertEqual("0.3.0", release.bump(self.root, released=["v0.2.1"], part="minor"))
        self.write("0.2.1", CHANGELOG)
        self.assertEqual("1.0.0", release.bump(self.root, released=["v0.2.1"], part="major"))

    def test_bump_with_an_empty_unreleased_section_does_nothing(self):
        empty = CHANGELOG.replace("- next\n\n", "")
        self.write("0.2.1", empty)
        self.assertIsNone(release.bump(self.root, released=["v0.2.1"]))
        self.assertEqual(empty, (self.root / "CHANGELOG.md").read_text())
        self.assertEqual("0.2.1\n", (self.root / "kit/VERSION").read_text())

    def test_the_part_is_a_patch_without_a_breaking_entry(self):
        self.assertEqual("patch", release.next_part(self.root, released=["v0.2.1"]))

    def test_a_breaking_entry_is_a_minor_before_1_0_0(self):
        self.write("0.2.1", CHANGELOG.replace("- next", "- **Breaking:** next"))
        self.assertEqual("minor", release.next_part(self.root, released=["v0.2.1"]))

    def test_a_breaking_entry_is_a_major_from_1_0_0(self):
        self.write("1.2.0", CHANGELOG.replace("- next", "- **Breaking: next.** more"))
        self.assertEqual("major", release.next_part(self.root, released=["v1.2.0"]))

    def test_breaking_outside_unreleased_is_not_counted(self):
        self.write("0.2.1", CHANGELOG.replace("- one", "- **Breaking:** one"))
        self.assertEqual("patch", release.next_part(self.root, released=["v0.2.1"]))

    def test_bump_raises_the_part_the_entries_name_by_default(self):
        self.write("0.2.1", CHANGELOG.replace("- next", "- **Breaking:** next"))
        self.assertEqual("0.3.0", release.bump(self.root, released=["v0.2.1"]))

    def test_bump_without_an_unreleased_section_does_nothing(self):
        self.write("0.2.1", CHANGELOG.replace("## Unreleased", "## v0.2.2"))
        self.assertIsNone(release.bump(self.root, released=["v0.2.1"]))


if __name__ == "__main__":
    unittest.main()
