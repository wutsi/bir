# Presenter: personas and their sessions

The presenter opens every entry's browser session as this playbook says (*2. Personas* of `presenter.md`).

An entry's `as` is a key of `demo.personas`; text that is not a key (an older plan) is matched against each persona's
`description`; no match, or several, is a stop and ask. A persona is a **role**, and its credentials are the demo's own
accounts: never the account the person uses for their QA, and never one you make up.

Each entry, in each viewport, gets its own browser session, named `<ac>-<viewport>` in lower case (`ac2-mobile`), with
`--device`, or `--size <width>x<height>`, from the viewport, and `--origin` for every other URL in `demo.urls`, every URL in
`demo.origins` (the app's API, CDN or identity provider), and the persona's login origin. The persona's `auth` decides
the rest:

| `auth.type` | Open with | Then |
|---|---|---|
| `none` | nothing more | — |
| `link` | `--origin <the link's origin>` | open `url` in the session before `start`, and go on once it has redirected: the demo backend signed the persona in |
| `form` | `--secret <username variable> --secret <password variable>` (the *names* `username` and `password` give, without `${}`) | open `login` on its `component`, fill each field with the **variable name** (`playwright-cli fill <ref> DEMO_ADMIN_PASSWORD`): `playwright-cli` types its value and hides it in every output; submit, and go on once the login page is gone |
| `token` | `--cookie <name>=<variable>` or `--header <name>=<variable>` (the variable's *name*, without `${}`) | — |
| `command` | `--state <run>/.private/<session>/state.json` after running `auth.run` with `{state}` set to that path | — |

`fresh`, when the persona has it, runs first, with `{state}` set the same way, and makes a new user for that session: a
script whose precondition is a new user replays only with it. Both run in the head's worktree through `demo.py`, the
state path absolute and its folder created first, so the file is outside the worktree and `close` deletes it:

```bash
mkdir -p <run>/.private/ac2-mobile
python3 ~/.bir/kit/scripts/demo.py exec --run <run> --name auth-ac2-mobile --cwd <worktree> -- <auth.run, {state} filled>
```
 A persona command that exits non-zero, or leaves no state
file, stops that entry in that viewport: report it as *couldn't replay* with the command's last lines of output.

```bash
python3 ~/.bir/kit/scripts/demo.py open --run <run> --session ac2-mobile --url <demo.urls.<component>><path> \
  --device "iPhone 13" --origin <other origins> --secret DEMO_ADMIN_USER --secret DEMO_ADMIN_PASSWORD
```
