# Demo on the local target, before testing

**Status:** approved 2026-12-19 · **Builds on:** [`2026-12-18-demo-recording-design.md`](2026-12-18-demo-recording-design.md)

## Intent

A story reaches testing with screenshots of its manual UI scripts already on it. The presenter replays each `manual`
UI entry of the plan on the story's approved pull request head, run on this machine — typically against a demo or
mock backend the project provides — and posts the screenshots on the story. The human tester reads them and
decides whether each acceptance criterion passes. The presenter still only shows: no verdict, no tick, no bug.

## Decisions (2026-12-19)

- **Local only.** The `test` target is removed: no `test_url`, `version_url` or deployed-commit check for a demo,
  no `--target`, no `demo.default_target`. The run is always the PR head, on this machine.
- **Only `manual` UI entries.** An entry `covered` by tests is listed as *covered by tests*, never replayed; an entry
  that starts on a component that is not `kind: web` is listed as *not replayed*.
- **Before testing, automatically, opt-in.** With `demo.auto: true`, `ship` and `ship-sprint` dispatch the presenter
  on the approved head, right before the deployer merges it. Without it, nothing changes: `demo <id>` stays on demand.
- **Never blocks.** Whatever the presenter reports, the deployer runs next. A failed set-up or a *couldn't replay* is
  in the comment and the report, for the tester.
- **A new head is a new demo.** The comment's marker names the head (`head=<sha>`). When the head moves (a conflict
  resolved, a new review round) and is approved again, the chain runs the presenter again; its new comment supersedes
  the earlier one.
- **The run path keeps its target:** `.bir/demos/<story>/local/<run>/`, so `record.py` and the published runs are
  unchanged.

## The profile

Everything project-specific lives in the profile: the kit names no repository, command, port or account. An example:

```yaml
demo:
  auto: true                     # ship and ship-sprint run the demo on the approved head, before the merge
  mocked: true                   # the header says "mock backend"
  urls:                          # each web component's URL on this machine
    web: http://localhost:3000
  before:                        # run in the PR head's worktree, in order
    - run: "make demo-backend"   # e.g. a mock of the API
      background: true
      ready: tcp:4000            # or an http(s) URL; polled until it answers
      timeout: 120
    - run: "make web-dev"
      background: true
      ready: http://localhost:3000/
      timeout: 300
    - run: "make demo-seed RUN={run}"   # one-shot: must exit 0
  after:                         # one-shot steps after the replay, always run
    - run: "make demo-reset"
  origins: [http://localhost:4000]
  personas:
    admin:
      description: an admin of the demo tenant
      auth: { type: link, url: "http://localhost:4000/demo/sign-in?persona=admin" }   # a sign-in link, no secret
    member:
      description: a member signed in with the demo's own account
      auth: { type: form, component: web, login: /login, username: ${DEMO_USER}, password: ${DEMO_PASSWORD} }
  viewports: …                   # unchanged
```

- `auth.type: link` (new) opens a sign-in URL that holds no secret, before `start`, for a demo backend that signs a
  persona in by link. Its origin is allowed. `none`, `form`, `token` and `command` are unchanged.
- The commands come from the profile read on the default branch, never from the PR. They run in the PR head's
  worktree, so the scripts they call are the PR's own: the automatic run happens only on a head a review approved.
- Placeholders: `{story}`, `{run}` (the run folder), `{worktree}`.

## `demo.py`

- `up --run R --name N --cwd W [--ready URL|tcp:PORT] [--timeout S] -- <command>`: starts a background step in its own
  process group, logs to `.private/logs/<N>.log`, waits until `ready` answers; a step that exits first or times out
  fails with its last log lines.
- `exec --run R --name N --cwd W [--timeout S] -- <command>`: a one-shot step; non-zero fails with its last lines.
- `down --run R`: stops every background step of the run (SIGTERM to its group, then SIGKILL). Always run, also after
  a failure.
- `render`: the header reads `local · <url> · PR #<n> @ <head> · <viewports>`, and `mock backend` when `mocked`.

## The presenter

`demo <story-id> [--viewport <name>…] [--dry-run | --publish]`: the story's open pull request (none: stop); a worktree
of its head; set up (`before`), replay, tear down (`down`, then `after`); write and publish the run; post the comment;
remove the worktree. `--publish` posts the last dry run only while the PR head is still the run's.

## `ship` and `ship-sprint`

- `ship`: where the routing would dispatch the deployer and `demo.auto` is set, dispatch `presenter demo <id>` first
  unless the story already has a presenter comment for this head; then the deployer, whatever it reported.
- `ship-sprint`: the merge slot runs the presenter, then the deployer, for each pull request at the head of the merge
  queue. The slot is one at a time, so two demos never share the ports. Logged as a `phase.start`/`phase.end` with
  `agent=presenter`, `phase=demo`.

## Not now

The `test` target, a demo on the PR as a comment, a verdict of any kind, pruning.
