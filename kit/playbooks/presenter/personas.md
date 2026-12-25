# Presenter: personas and their sessions

The presenter opens every entry's browser session as this playbook says (*2.
Personas* of `presenter.md`).

## The persona

An entry's `as` is a key of `environment.sandbox.personas`.

- Text that is not a key, from an older plan, is matched against each persona's
  `description`.
- No match, or several, is a stop and ask.

A persona is a **role**.
Its credentials are the demo's own accounts.
They are never the account the person uses for their QA, and never one you make
up.

## The session

Each entry, in each viewport, gets its own browser session, named
`<ac>-<viewport>` in lower case (`ac2-mobile`).
Open it with:

- `--device`, or `--size <width>x<height>`, from the viewport;
- `--origin` for every other URL in `environment.sandbox.urls`;
- `--origin` for every URL in `environment.sandbox.origins`: the app's API,
  CDN or identity provider;
- `--origin` for the persona's login origin.

The persona's `auth` decides the rest:

| `auth.type` | Open with | Then |
|---|---|---|
| `none` | nothing more | — |
| `link` | `--origin <the link's origin>` | open `url` in the session before `start`, and go on once it has redirected: the demo backend signed the persona in |
| `form` | `--secret <username variable> --secret <password variable>` (the *names* `username` and `password` give, without `${}`) | open `login` on its `component`, fill each field with the **variable name** (`playwright-cli fill <ref> DEMO_ADMIN_PASSWORD`): `playwright-cli` types its value and hides it in every output; submit, and go on once the login page is gone |
| `token` | `--cookie <name>=<variable>` or `--header <name>=<variable>` (the variable's *name*, without `${}`) | — |
| `command` | `--state <run>/.private/<session>/state.json` after running `auth.run` with `{state}` set to that path | — |

## The persona commands

Run them before `open`.
`fresh`, when the persona has it, runs first, with `{state}` set the same way.
It makes a new user for that session.
A script whose precondition is a new user replays only with it.

Both `fresh` and `auth.run` run in the head's worktree, through `demo.py`:

- Make the state path absolute.
- Create its folder first.
- The file is then outside the worktree, and `close` deletes it.

```bash
mkdir -p <run>/.private/ac2-mobile
python3 ~/.bir/kit/scripts/demo.py exec --run <run> --name auth-ac2-mobile --cwd <worktree> -- <auth.run, {state} filled>
```

A persona command that exits non-zero, or leaves no state file, stops that entry
in that viewport.
Report it as *couldn't replay*, with the command's last lines of output.

Then open the session:

```bash
python3 ~/.bir/kit/scripts/demo.py open --run <run> --session ac2-mobile --url <environment.sandbox.urls.<component>><path> \
  --device "iPhone 13" --origin <other origins> --secret DEMO_ADMIN_USER --secret DEMO_ADMIN_PASSWORD
```
