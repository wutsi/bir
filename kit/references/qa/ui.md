# UI runner (`type: ui`)

Runs a script against a web page in the TEST environment with Playwright, and brings back a screenshot per
expectation. The shared script fields, the row states and the contract are in [`README.md`](README.md).

## Script fields

| Field | Meaning |
| --- | --- |
| `start` | the path to open, relative to `qa.ui.base_url` (`/search?q=paris`) |
| `as` | the account key in `qa.ui.accounts` the script runs as; omitted means `default`; `anonymous` means logged out |
| `steps` | plain-language actions in order: `Click "Save search"`, `Type "Paris weekend" in the name field and press Enter` |
| `prototype` | optional: a repo-root path to the approved prototype page of the screen this script ends on |

```yaml
- ac: AC1
  type: ui
  title: Save button appears on results
  start: /search?q=paris
  as: default
  steps:
    - Click "Save search"
    - Type "Paris weekend" in the name field and press Enter
  expect:
    - The sidebar lists "Paris weekend" under "Saved searches"
    - A toast reads "Search saved"
  prototype: docs/prd/007-saved-searches/prototype/sidebar.html
```

## Profile block

| Key | Meaning |
| --- | --- |
| `qa.ui.base_url` | the TEST environment's root URL; empty means UI QA is off |
| `qa.ui.viewports` | a list of `{ name, width, height }`; every script runs once per viewport. Default: `desktop`, 1280×800 |
| `qa.ui.accounts` | `<key>: { user_env, password_env }`: the names of the environment variables holding each account's credentials, never the values. `{}` when every script runs `as: anonymous`: only the accounts the scripts use are checked |
| `qa.ui.login` | optional `{ start, steps, expect }`, the same shape as a script; `${user}` and `${password}` are read from the account's variables |

## Prerequisites

Playwright lives in one persistent runner home, `~/.cache/bir/qa`, shared by every run and every project, never in the
project and never in the scratch folder (which each run removes).

1. `npx --no-install --prefix ~/.cache/bir/qa playwright --version` prints a version (`--no-install`: without it, `npx`
   downloads a copy on the fly and the check proves nothing). If not, report:
   `npm install --prefix ~/.cache/bir/qa @playwright/test && npx --prefix ~/.cache/bir/qa playwright install chromium`.
2. Chromium is installed: a one-line `chromium.launch()` script, run as below, starts and closes. If not, report:
   `npx --prefix ~/.cache/bir/qa playwright install chromium`.
3. Every account the scripts use (`as`) has its two variables set and non-empty. If not, report the missing variable
   names, never their values.
4. `qa.ui.base_url` answers an HTTP request (any status below 500).

## How to run

- Work in a scratch folder outside the repository (`/tmp/qa-<owner>-<repo>-<id>/`). Never write a test into the
  project, and never commit the script. Run each script with the runner home's modules:
  `NODE_PATH=~/.cache/bir/qa/node_modules node <script>.js` (or `npx --no-install --prefix ~/.cache/bir/qa playwright
  test <file> --config <scratch config>`).
- **Log in once per account** with `qa.ui.login`. Save the session with `storageState` and reuse it in every script of
  that account. A failed login turns every script of that account into `?`, with the login's screenshot as the evidence.
- For each script and each viewport, write one Playwright script: open `base_url + start`, perform the `steps`, and
  assert each `expect` with a web-first assertion (`toBeVisible`, `toHaveText`, `toHaveURL`, `toHaveCount`).
- **You may adapt how an element is found, never what is expected.** Prefer role and text locators (`getByRole`,
  `getByText`, `getByLabel`). When a locator finds nothing, inspect the page (`page.content()`, an accessibility
  snapshot) and try another locator, up to 3 tries per step. A step still not performed is `?`. An `expect` you
  cannot turn into an assertion without changing its meaning is `?`. Neither one is ever a ✗.
- A failed assertion is retried once: the whole script again, from `start`. If it passes on the retry, it is ✓ marked
  *flaky*. If it fails twice, it is ✗.
- Collect the browser console's errors and failed requests (status 5xx or a network error) for the whole script.

## Evidence

Per script, in the run's evidence folder (`<id>/<UTC yyyymmddThhmmssZ>/`), `<ac>` lower-cased. These are the only
files that go on `qa.branch`. Never the Playwright trace: it records request headers, so the test account's session
cookie with them. Keep a trace in the scratch folder for the run's own diagnosis only.

| File | When |
| --- | --- |
| `<ac>-<viewport>.png` | always: a full-page screenshot at the moment of the last `expect` checked (on a ✗, the failing one) |
| `<ac>-console.txt` | on ✗ or `?`, when there are console errors or failed requests |
| `<ac>-prototype-<viewport>.png` | when `prototype` is set: the prototype page at the merge commit, opened over `file://` at the same viewport. Extract the page's whole folder, so its shared styles, scripts and images come with it: `git -C <repo> archive <merge-sha> <dir of prototype> \| tar -x -C <scratch>/prototype` |

The report row's caption: on ✓, the `title`; on ✗, `expected: <the expect> · got: <what the page showed>`, in one
line; on `?`, `could not check: <the step or expect> · <why>`.
