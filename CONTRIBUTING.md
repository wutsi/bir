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

A release bumps `kit/VERSION` and renames `## Unreleased` in `CHANGELOG.md` to `## vX.Y.Z`; it is published as an
annotated tag and a GitHub release with that section as its notes. Never tag by hand. `python3 tools/release.py check`
runs on every pull request and fails when the two disagree or the version is not newer than the newest tag.

The `release` workflow does it: Actions tab → release → Run workflow, choosing `patch`, `minor` or `major` (it fails
when `## Unreleased` is empty). It runs the tests, tags the bump commit and publishes the GitHub release, then opens a
pull request with that commit so `main` gets the new version and changelog. Merge it (it needs Settings → Actions →
General → "Allow GitHub Actions to create and approve pull requests"); skip it and the next release lists the same
entries again. Pull requests opened by the workflow do not start the `pr` checks. A bump pull request merged by hand
still releases: `main` tags and publishes any `kit/VERSION` that is not tagged yet.

## Layout

| Path | What |
| --- | --- |
| [`kit/`](kit) | what every repository on the machine shares: agents, skills, rule sets, scripts, the profile schema |
| [`templates/`](templates) | the starter profile |
| [`install.sh`](install.sh) | the one-line install and update |
| [`tools/bir.py`](tools/bir.py) | `install`, `update`, `uninstall`, `doctor`, `init` — the `bir` command |
| [`tools/release.py`](tools/release.py) | the release checks and notes CI runs |
| [`tests/`](tests) | the checks and the installer, end to end |

## CI

In CI, check a repository against the kit it requires:

```bash
git clone --depth 1 --branch v0.2.0 https://github.com/wutsi/bir.git ~/.bir
python3 ~/.bir/kit/scripts/check_kit.py .
```
