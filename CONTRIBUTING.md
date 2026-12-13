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

A release is a pull request of its own, or the last commit of one: bump `kit/VERSION` to `X.Y.Z` and rename
`## Unreleased` in `CHANGELOG.md` to `## vX.Y.Z`. Once it is merged and the tests pass on `main`, CI tags `vX.Y.Z`
and publishes a GitHub release with that section as its notes; never tag by hand. `python3 tools/release.py check`
runs on every pull request and fails when the two disagree or the version is not newer than the newest tag.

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
# replace v<X.Y.Z> with a release tag (the kit's `kit/VERSION`)
git clone --depth 1 --branch v<X.Y.Z> https://github.com/wutsi/bir.git ~/.bir
python3 ~/.bir/kit/scripts/check_kit.py .
```
