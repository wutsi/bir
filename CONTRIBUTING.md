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

Every merge to `main` is a release. Describe your change under `## Unreleased` in `CHANGELOG.md`; once the tests pass
on `main`, CI bumps the patch in `kit/VERSION`, renames that heading to `## vX.Y.Z`, commits it to `main`, tags
`vX.Y.Z` and publishes a GitHub release with that section as its notes. A merge that adds nothing under
`## Unreleased` releases nothing. Never tag by hand.

For a minor or major release, bump `kit/VERSION` to `X.Y.Z` yourself in the pull request and rename the heading: CI
then tags that version as it stands. `python3 tools/release.py check` runs on every pull request and fails when the
two disagree or the version is not newer than the newest tag.

The release commit is pushed by GitHub Actions, so the repository ruleset on `main` must let GitHub Actions bypass its
pull-request rule.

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
