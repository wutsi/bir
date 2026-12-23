# Contributing

Run the tests:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

Every change to `kit/` keeps the kit, and a project made from the template, clean under `check_kit.py`; the tests
prove it.

Develop in a checkout of your own, never in `~/.bir`: the install stays a separate clone that only `update` moves, so
your work in progress never reaches the other repositories. To try a pushed, unreleased change in a real repository,
run `bir update --channel main`; `bir update` alone goes back to the newest release.

## Releasing

A release is a pull request that bumps `kit/VERSION` and renames `## Unreleased` in `CHANGELOG.md` to
`## vX.Y.Z`. Once it is merged and the tests pass on `main`, CI tags `vX.Y.Z` and publishes a GitHub release with that
section as its notes; never tag by hand. `python3 tools/release.py check` runs on every pull request and fails when the
two disagree or the version is not newer than the newest tag.

A release that changes the profile or the records layout raises the template's `kit.min_version`
(`templates/project-profile.yaml`) to its own version.

The `release` workflow opens that pull request for you: Actions tab → release → Run workflow, choosing `patch`,
`minor` or `major` (it fails when `## Unreleased` is empty). It needs Settings → Actions → General → "Allow GitHub
Actions to create and approve pull requests". Review the pull request and merge it. Pull requests opened by the
workflow do not start the `pr` checks, but `main` runs the same tests on the merge before it tags.

## Layout

| Path | What |
| --- | --- |
| [`kit/`](kit) | what every repository on the machine shares: agents, skills, rule sets, scripts, the profile schema |
| [`templates/`](templates) | the starter profile |
| [`install.sh`](install.sh) | the one-line install and update |
| [`tools/bir.py`](tools/bir.py) | `install`, `update`, `uninstall`, `doctor`, `init`, `skills` — the `bir` command |
| [`tools/release.py`](tools/release.py) | the release checks and notes CI runs |
| [`tests/`](tests) | the checks and the installer, end to end |
| [`.agents/skills/`](.agents/skills) | the skills for work on bir itself, never installed elsewhere; `.claude/skills` is a symlink to it |

## CI

In CI, check a repository against the kit it requires — the tag of its profile's `kit.min_version`, or newer:

```bash
git clone --depth 1 --branch v<kit.min_version> https://github.com/wutsi/bir.git ~/.bir
python3 ~/.bir/kit/scripts/check_kit.py .
```
