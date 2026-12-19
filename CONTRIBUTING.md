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

Every merge to `main` with entries under `## Unreleased` in `CHANGELOG.md` is a release; never bump `kit/VERSION` or
tag by hand. Once the tests pass on `main`, CI runs `python3 tools/release.py bump`: it raises `kit/VERSION` and
renames `## Unreleased` to `## vX.Y.Z`, then CI commits that to `main` with `[skip ci]`, tags `vX.Y.Z` and publishes a
GitHub release with that section as its notes. A merge with nothing under `## Unreleased`, such as a README fix, is
not released.

The version raises the part `python3 tools/release.py part` prints: `minor` when an entry starts with `**Breaking`
(`major` from 1.0.0), `patch` otherwise. So write a breaking change's entry as `- **Breaking:** …`.

When two merges land close together, the older merge's run finds `main` moved on and leaves the release to the newer
one, which releases both sets of entries. `python3 tools/release.py check` runs on every pull request and fails when
`kit/VERSION` and the changelog's first version heading disagree, or the version is not newer than the newest tag.

The push to `main` goes through a GitHub App, because the `main-protection` ruleset takes changes only by pull
request:

1. Create a GitHub App with the *Contents: read and write* repository permission (no webhook) and install it on
   `wutsi/bir`.
2. Store its client ID (on the app's settings page) as the repository variable `RELEASE_APP_CLIENT_ID` and a private
   key as the secret `RELEASE_APP_KEY`.
3. In Settings → Rules → `main-protection`, add the app as a bypass actor.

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
