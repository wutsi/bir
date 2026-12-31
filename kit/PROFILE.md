# The project profile

`.agents/project-profile.yaml`, in your repository, tells the shared bir agents
what they cannot work out for themselves.
That is the board, how to build and test, and what the repository is made of.
This page describes every setting.

- `bir init` creates it from
  [`templates/project-profile.yaml`](../templates/project-profile.yaml). Its
  first line names [`project-profile.schema.json`](project-profile.schema.json),
  so an editor with a YAML language server validates it as you type, and
  `bir doctor <project>` checks it.
- **On day one** you only need `tracker.project`, `verify` and `components`;
  everything else works at the template's values.
  [`GETTING-STARTED.md`](../GETTING-STARTED.md#4--set-up-your-project) walks
  through them.
- **Environment variables:** any value may name one as `${NAME}` (upper case),
  read when an agent runs, for a value that differs per machine. An unset one
  makes the agent stop and ask. Never put a credential in the profile.
- **Which rules win** (your `AGENTS.md` over the profile, the profile over the
  agents' defaults), the minimum kit version and the fixed layout of bir's
  records: [`README.md`](README.md#the-profile), *The profile*.

**Required** below means the schema rejects a profile without it, when its block
is present.
A setting with no default and not required is simply not used when absent.

---

## `platform`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `platform` | `github` | yes | — | The only supported platform. |

## `kit`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `kit` | object | no | — | The shared kit this project needs. |
| `kit.min_version` | `X.Y.Z` | no | — | The oldest kit (`~/.bir/kit/VERSION`) the agents may run on. On an older one they stop and ask you to run `bir update`. Raise it when the project starts relying on a newer kit. |

## `repository`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `repository` | object | yes | — | The code repository. |
| `repository.default_branch` | string | yes | — | The branch pull requests target and the deployer merges into, e.g. `main`. |
| `repository.story_ref` | string, contains `<id>` | yes | — | How a pull request references its story; `<id>` is replaced, e.g. `Refs #<id>`. |
| `repository.merge_method` | `merge` · `squash` · `rebase` | yes | — | How the deployer merges an approved pull request. Must be allowed in the repository's settings. |

## `tracker`

The board every step reads and moves.
See [`WORKFLOW.md`](WORKFLOW.md#the-board) for what each status means.

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `tracker` | object | yes | — | The board. |
| `tracker.provider` | `github-projects` | yes | — | The only supported tracker. |
| `tracker.project` | string | yes | — | The board's title, matched exactly against `gh project list`. The board must belong to the repository's owner or to you. |
| `tracker.statuses` | map | yes | — | The board's *Status* option for each step, spelled exactly as on the board, capitals included. All eight are required. |
| `tracker.statuses.backlog` | string | yes | — | A story is filed. |
| `tracker.statuses.triaged` | string | yes | — | You decided it is worth grooming. |
| `tracker.statuses.ready` | string | yes | — | Groomed: criteria, approved prototype, plan. |
| `tracker.statuses.in_progress` | string | yes | — | The developer is working on it. |
| `tracker.statuses.review` | string | yes | — | Its pull request is open. |
| `tracker.statuses.deploying` | string | yes | — | Merged, waiting for the deployment. |
| `tracker.statuses.in_testing` | string | yes | — | Deployed, waiting for your QA. |
| `tracker.statuses.done` | string | yes | — | The QA passed. The `tester` moves a fully verified story here; you move any other. |
| `tracker.issue_labels` | object | yes | — | The labels bir files issues with. |
| `tracker.issue_labels.epic` | string | yes | — | The label of an epic `bir-slice` files. |
| `tracker.issue_labels.story` | string | yes | — | The label of a story `bir-slice` files. |
| `tracker.issue_labels.bug` | string | no | `bug` | The label of a bug you file when a QA check fails; grooming a bug reuses the failing script in its body. |
| `tracker.story_title` | object | no | — | How `bir-slice` titles stories: `<scope>: <capability>`, the scope being the `components[].title_prefix` of what the story touches. |
| `tracker.story_title.separator` | string | no | — | Joins the prefixes when a story touches several components, e.g. `", "` gives `api, web: …`. |

## `product`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `product` | object | yes | — | The product. |
| `product.ui_language` | BCP 47 tag | yes | — | The language of UI copy, e-mails and contracts, e.g. `en`, `fr-CA`. Code, comments, logs and docs stay in English. |

## `sprint`

Used by a sprint, in which the `bir` agent ships every Ready story in parallel
lanes.

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `sprint` | object | no | — | The sprint runner. |
| `sprint.lanes` | integer ≥ 1 | no | `4` | Stories shipped at once. Each lane is a full agent session, so this also multiplies the spend. `locks` still serialize the stories that share a resource. |
| `sprint.watchdog` | integer ≥ 1, minutes | no | `15` | How long a phase may go without a report or a sign of progress (a commit, a changed file) before the sprint checks it: a finished one is resumed, a live one left alone, one silent twice in a row shown to you as stuck. |
| `sprint.gate_timeout` | integer ≥ 0, minutes | no | `30` | How long a question waits for you before the sprint takes the agent's recommendation as the answer, each listed in the story's QA checklist for you to confirm. `0` waits for you. A prototype always waits for you. |

## `review`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `review` | object | no | — | The review loop ([`WORKFLOW.md`](WORKFLOW.md#the-review-loop)). |
| `review.rounds` | integer ≥ 1 | no | `3` | Review rounds the reviewer may hand back to the developer before its one Final review. Only a blocking finding costs a round; a Final that still finds one stops the story for you. |

## `deployment`

What the deployer waits for after a merge.

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `deployment` | object | no | — | The deployment. |
| `deployment.workflows` | list of paths | no | `[]` | The workflow files to wait for, e.g. `.github/workflows/deploy.yml`. Empty: every run the merge commit starts. |
| `deployment.conflict_passes` | integer ≥ 0 | no | `2` | Mechanical conflict resolutions (`conflicts.generated`) the deployer may make on one pull request before handing the conflict to its author. `0`: every conflict goes to the author. |
| `deployment.restarts` | integer ≥ 0 | no | `2` | Reruns the deployer may start for a failed deployment run before it rolls back the touched components and reports. `0`: roll back on the first failure. |

## `branch`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `branch` | object | yes | — | Story branches. |
| `branch.pattern` | string | yes | — | The developer's branch name, e.g. `<type>/<story-id>-<scope>-<topic>`. |
| `branch.example` | string | no | — | One branch name the pattern gives, e.g. `feat/123-add-csv-export`, so the agents read the pattern the way you mean it. |

## `verify`

The commands the developer and the reviewer run to build and test.
A component's own `components[].verify` overrides them key by key.

Placeholders: `{path}` is the component's path, `{tests}` the tests the
change touches.

`verify.tool` names the build tool. bir supplies the commands, runs them
offline first, falls back online and retries HTTP 429 with backoff.
An explicit command string overrides the tool's command for that mode.
Without `tool`, `full`, `fast` and `compile` are required.

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `verify` | object | yes | — | The default commands, for every component. |
| `verify.tool` | `maven` | no | — | The build tool. bir supplies `compile`, `fast`, `full` and `format` and runs them through `~/.bir/kit/scripts/verify.py`. |
| `verify.maven` | object | no | — | Maven-only options, used with `tool: maven`. A component's own `components[].verify.maven` overrides them key by key. |
| `verify.maven.reactor` | string | no | — | A Maven reactor root, relative to the repository root (`.` for the root). Absent: each component is its own build. |
| `verify.maven.formatter` | `spotless` · `ktlint` | no | `spotless` | The Maven formatter `format` runs. `spotless` runs `spotless:apply`; `ktlint` runs `antrun:run@ktlint-format`. |
| `verify.full` | string | no | — | The whole suite, the formatter check and the coverage gate. CI should run the same on a pull request. The developer runs it locally only for a component no check covers. |
| `verify.fast` | string | no | — | Only the tests a change touches (`{tests}`). Run while working, and must pass before every push. |
| `verify.compile` | string | no | — | Builds without testing. |
| `verify.format` | string | no | — | The formatter's fix. `full` fails on what it leaves. |
| `verify.coverage_gate` | boolean | no | — | `true` when `full` enforces a coverage threshold. |
| `verify.notes` | string | no | — | Anything a run needs that the commands do not say (a service to start, a variable to set). |

With `verify.tool: maven`, bir maps each mode to a Maven command.
`compile` and `fast` add `-Pfast`; `full` and `format` do not.
It uses `./mvnw` from the component, else the repository, else `mvn`.
A component path other than `.` adds `-f <path>/pom.xml`.

With `verify.maven.reactor`, bir runs from the reactor root instead.
A reactor other than `.` adds `-f <reactor>/pom.xml`.
A component below the reactor adds `-pl <module>`, its path relative to the
reactor root, and `-am` for `compile`, `fast` and `full`.
`format` has no `-am`. A component equal to the reactor runs it whole.

| Mode | Maven command |
| --- | --- |
| `compile` | `-B -ntp -Pfast test-compile` |
| `fast` | `-B -ntp -Pfast test -Dtest=<classes> -DfailIfNoTests=false` |
| `full` | `-B -ntp verify` |
| `format` | `-B -ntp spotless:apply`, or `antrun:run@ktlint-format` with `ktlint` |

For `fast`, bir turns each `--tests` file into a Surefire class name.
Reactor `fast` also adds `-Dsurefire.failIfNoSpecifiedTests=false`.
Run the script as
`python3 ~/.bir/kit/scripts/verify.py <mode> <component>`.
It takes `--tests <path>` for each touched test file.
It takes `--online` to skip the offline attempt on a cold cache such as CI.
It runs the Maven command with `-o` first, then online on an offline miss.
An online run retries HTTP 429 up to three attempts with backoff.
The formatter default is `spotless`; set `verify.maven.formatter` to `ktlint`.
Set `verify.format` for another formatter.

```yaml
verify:
  tool: maven
  maven:
    reactor: "."
    formatter: ktlint
  coverage_gate: false
  notes: ""
```

```yaml
verify:
  full: "make -C {path} verify"
  fast: "make -C {path} test TESTS='{tests}'"
  compile: "make -C {path} build"
  format: "make -C {path} format"
  coverage_gate: false
  notes: ""
```

## `components`

Every part of the repository that builds, deploys or is shared on its own.

A file outside every component's `path` counts as touching them all, except in
`docs/`:

- `docs/prototype/<component>/` touches that component;
- any other file in `docs/` touches none.

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `components` | list, at least one | yes | — | The components. |
| `components[].name` | string | yes | — | Its name. A `web` component's standing prototype lives in `docs/prototype/<name>/`. |
| `components[].path` | string | yes | — | Its folder, from the repository root (`.` for the whole repository). |
| `components[].kind` | `library` · `service` · `web` · `cli` | yes | — | What it is. `web` components get prototypes. |
| `components[].title_prefix` | string | yes | — | The scope its stories' titles start with (`tracker.story_title`). |
| `components[].depends_on` | list of names | no | — | The components it builds against: a change to one of them touches this one too. |
| `components[].locks` | list of names | no | — | The `locks` its verification holds. |
| `components[].rollback` | string | no | — | A shell command, run in the repository clone, that restores this component's previous release when a deployment run stays red after its restarts. The deployer runs it for the components the story touches and the components that depend on them. A non-zero exit is recorded and does not stop the revert. |
| `components[].verify` | object | no | — | Its own commands, overriding `verify` key by key. |
| `components[].verify.tool` | `maven` | no | — | As `verify.tool`. |
| `components[].verify.maven` | object | no | — | As `verify.maven`. |
| `components[].verify.maven.reactor` | string | no | — | As `verify.maven.reactor`. |
| `components[].verify.maven.formatter` | `spotless` · `ktlint` | no | `spotless` | As `verify.maven.formatter`. |
| `components[].verify.full` | string | no | — | As `verify.full`. |
| `components[].verify.fast` | string | no | — | As `verify.fast`. |
| `components[].verify.compile` | string | no | — | As `verify.compile`. |
| `components[].verify.format` | string | no | — | As `verify.format`. |
| `components[].verify.coverage_gate` | boolean | no | — | As `verify.coverage_gate`. |
| `components[].verify.notes` | string | no | — | As `verify.notes`. |

```yaml
components:
  - name: api
    path: services/api
    kind: service
    title_prefix: api
    locks: [db]
  - name: web
    path: apps/web
    kind: web
    title_prefix: web
    depends_on: [api]
    verify:
      full: "npm --prefix {path} run verify"
      fast: "npm --prefix {path} test -- {tests}"
      compile: "npm --prefix {path} run build"
```

## `locks`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `locks` | map | no | `{}` | Resources two verifications cannot use at once. A sprint runs only one story at a time per lock, among the stories whose components hold it (`components[].locks`). |
| `locks.<name>` | string | — | — | Why it cannot be shared, e.g. `db: "the endpoint tests share one database schema"`. |

## `conflicts`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `conflicts` | object | no | — | Merge conflicts the deployer may resolve itself, and the versions it checks before a merge. |
| `conflicts.generated` | list of paths or globs | no | `[]` | Files CI regenerates on the default branch (a lock file, generated clients). In a conflict, the deployer takes the default branch's copy. |
| `conflicts.ordered` | list | no | `[]` | Files whose name carries a version two branches must not both take, such as database migrations. Git sees no conflict there, so the deployer checks them before the merge and the developer renumbers its own file. A folder is not necessarily one sequence: the files one entry's `paths` match share one sequence, across folders. Use a separate entry for each separate sequence. |
| `conflicts.ordered[].paths` | list of globs | yes | — | The files, from the repository's root, e.g. `["**/db/migration/V*__*.sql"]`. |
| `conflicts.ordered[].version` | regular expression | yes | — | Searched in the file's name; its first group is the version, e.g. `'^V([0-9._]+)__'`. |
| `conflicts.ordered[].increasing` | boolean | no | `true` | `false`: a version below the default branch's latest is allowed; only a taken one is not. |

## `environment`

Where the product runs: `sandbox`, `test` or `production`.
Each environment has its own URLs, origins, personas and screenshot settings.
`bir-verify`, `bir-investigate` and `bir-demo` read them.

`bir-investigate` reproduces a bug in the environment where it was reported,
when that environment has its `urls`.
It falls back to the sandbox, then to a local worktree.
It only reads on test and production.
Give their personas accounts with few rights.

`bir-verify` checks a bug in the environment where it was found, when the fix is
deployed there.
Otherwise it uses the sandbox, then a local worktree.
On test, it writes only what a story's QA script says, and what the set-up and
clean-up steps do.
On production, it only reads.

The `tester` agent runs `bir-verify` on each story `bir-ship` deploys.
It uses `test`, then the sandbox.
When the story's `## QA` names the sandbox, it uses only the sandbox.
It does not run the tests of a covered criterion again.
A story fully covered by tests needs no environment, unless it is a bug.
With neither `environment.test.urls` nor `environment.sandbox`, `bir-ship` does
not verify any other story.

`environment.sandbox` is opt-in.
With it, `bir-verify` and `bir-investigate` start the app on this machine, as
[`playbooks/environment/app.md`](playbooks/environment/app.md) says.

`environment.test.before` and `environment.test.after` create and remove the
data of a story's checks.

- `bir-verify` and the `tester` run each list once per story, with `{story}`
  filled. No other skill runs them.
- `after` runs whatever the result.
- A failed `before` step leaves the story's scripts `NOT VERIFIED`, never
  `FAIL`.
- Make `before` remove what an earlier run left. Why: an interrupted run may
  never reach `after`.

These steps never run on production.

`environment.<name>.requires.env` lists the variables an environment's own
scripts read directly, by name only.
It is optional, for any environment.
A name is upper case, such as `QA_SECRET`, never a value.
`bir doctor` combines these names with the `${NAME}` variables used in the
same environment.
It reports each missing or empty variable once, and what the gap blocks.
For example:
`test: not ready, 3 variables missing (QA_SECRET, INBOX_URL, INBOX_PASSWORD): stories cannot be verified there`.
It never prints a value.

Before `bir-ship`, `bir-story ship` or the `bir` agent starts the `developer`,
they check the environment the story will be verified in.
When it is not ready, they name the missing variables and ask you whether to
stop or continue.
A story whose every criterion is covered by tests, and that is not a bug,
needs no environment and skips the check.
Grooming, planning and prototyping are not blocked.

The table's `<name>` is one of `sandbox`, `test` or `production`.
The template's commented `environment` block is a complete `sandbox` example.

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `environment` | object | no | — | The environments. |
| `environment.<name>` | object | no | — | One environment: `sandbox`, `test` or `production`. |
| `environment.<name>.mocked` | boolean | no | `false` | `true`: the backend is a mock, so the sandbox proves nothing about the backend. |
| `environment.<name>.urls` | map | no | — | Each `web` component's URL in this environment. Add a `service` component's URL for `bir-verify` to check its API. |
| `environment.<name>.urls.<name>` | URL | — | — | The URL of the component `<name>`, e.g. `app: http://localhost:3000`. |
| `environment.<name>.before` | list | no | — | The set-up steps, in order. In `sandbox`, they start the app (and its test backend). In `test`, they create the story's data. Never run in `production`. Each runs in the worktree of the commit being checked. |
| `environment.<name>.before[].run` | string | yes | — | A shell command. Placeholders: `{story}`, `{run}`, `{worktree}`. |
| `environment.<name>.before[].background` | boolean | no | `false` | `true`: a server, kept running until the tear-down. Otherwise the command must exit 0. |
| `environment.<name>.before[].ready` | string | no | — | For a background step: an `http(s)` URL that answers, or `tcp:PORT`, once it is up. |
| `environment.<name>.before[].timeout` | integer ≥ 1, seconds | no | `120` / `600` | How long to wait for `ready` (120), or for a one-shot step to exit (600). |
| `environment.<name>.after` | list | no | — | Clean-up steps, always run after a set-up, once the background steps are stopped. Never run in `production`. |
| `environment.<name>.after[].run` | string | yes | — | A shell command; same placeholders as `environment.<name>.before[].run`. |
| `environment.<name>.after[].timeout` | integer ≥ 1, seconds | no | `600` | How long it may run. |
| `environment.<name>.requires` | object | no | — | Variables the environment's own scripts read directly. Names only, never a value. |
| `environment.<name>.requires.env` | list of variable names | no | — | Upper-case variable names the environment needs, e.g. `[QA_SECRET, INBOX_URL]`. `bir doctor` reports each missing or empty one. |
| `environment.<name>.origins` | list of origins | no | — | Other origins the app loads from (its API, a CDN, an identity provider). The browser reaches only these and `environment.<name>.urls`. |
| `environment.<name>.personas` | map | no | — | The roles a plan's QA scripts act as. Each uses the environment's own test account, never a person's. |
| `environment.<name>.personas.<name>` | object | — | — | One role, named as the scripts name it (`guest`, `member`, `admin`). |
| `environment.<name>.personas.<name>.description` | string | no | — | Who this is, e.g. `a member signed in by the test backend's sign-in link`. |
| `environment.<name>.personas.<name>.fresh` | string | no | — | A command that creates a new user per script and viewport, writing its Playwright storageState to `{state}`. |
| `environment.<name>.personas.<name>.auth` | object | yes | — | How the role signs in. |
| `environment.<name>.personas.<name>.auth.type` | `none` · `link` · `form` · `token` · `command` | yes | — | `none`: not signed in. `link`: open a sign-in URL. `form`: fill a login page. `token`: set a cookie or header. `command`: run your own script (SSO, OAuth, MFA). |
| `environment.<name>.personas.<name>.auth.url` | URL | for `link` | — | A sign-in URL that holds no secret, opened before the script starts. |
| `environment.<name>.personas.<name>.auth.component` | name | for `form` | — | The component whose login page it is. |
| `environment.<name>.personas.<name>.auth.login` | path | for `form` | — | The login page's path, e.g. `/login`. |
| `environment.<name>.personas.<name>.auth.username` | `${NAME}` | for `form` | — | The variable holding the user name. |
| `environment.<name>.personas.<name>.auth.password` | `${NAME}` | for `form` | — | The variable holding the password. |
| `environment.<name>.personas.<name>.auth.cookie` | `<name>=${NAME}` | for `token` | — | The cookie to set. |
| `environment.<name>.personas.<name>.auth.header` | `<name>=${NAME}` | for `token` | — | The header to send. |
| `environment.<name>.personas.<name>.auth.run` | string | for `command` | — | A command that writes a Playwright storageState to `{state}`. |
| `environment.<name>.personas.<name>.auth.origin` | origin | no | — | The login page's origin when it is not a component's (an identity provider). |
| `environment.<name>.viewports` | map | no | — | The screen sizes screenshots are taken at. |
| `environment.<name>.viewports.<name>` | object | — | — | One viewport: a `device`, or a `width` and `height`. |
| `environment.<name>.viewports.<name>.device` | string | no | — | A Playwright device name, e.g. `iPhone 13`: size, touch, user agent and pixel ratio. |
| `environment.<name>.viewports.<name>.width` | integer ≥ 1 | no | — | Width in pixels. |
| `environment.<name>.viewports.<name>.height` | integer ≥ 1 | no | — | Height in pixels. |
| `environment.<name>.viewports.<name>.scale` | number ≥ 1 | no | `2` | The screenshot's pixel ratio, at most the device's. |
| `environment.<name>.default_viewports` | list of names | no | `[mobile, desktop]` | The viewports used when a script names none. The first is the primary. |
| `environment.<name>.mask` | list of CSS selectors | no | — | Blurred out of every screenshot and demo video (personal data, live prices). |

## `demo`

The screen `bir-demo` records, and where it publishes the video.
`--viewport` and `--publish` change them for one run.

A video shows the app on a phone, unless `demo.viewport` says otherwise.

It publishes only once you approved the video.

With `command`, bir runs your own upload, to S3, Drive or anywhere else.
The command prints the video's URL on its last line, and bir posts it on the
story or the epic.
It uses the login already on your machine: never put a credential in it.
Who can open the video is the destination's own setting.

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `demo` | object | no | — | The videos `bir-demo` records. |
| `demo.viewport` | string | no | `mobile` | The screen a video shows: a key of `environment.<name>.viewports`. Without that key, `mobile` is an iPhone 13 and `desktop` is 1280x720. |
| `demo.publish` | object | no | — | Where a video goes. |
| `demo.publish.type` | `local` · `github` · `command` | no | `local` | `local`: it stays in `.bir/demos/` on this machine. `github`: attached to a comment on the story or the epic. `command`: `demo.publish.run` uploads it. |
| `demo.publish.run` | string | for `command` | — | A shell command, e.g. `./scripts/publish-demo.sh {file} {id}`. Placeholders, quoted for you: `{file}`, the video, and `{id}`, `PRD-NNN` or the story's number. |

## `agent_models`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `agent_models` | object | no | — | The model each agent runs on. Absent: no model is passed, and each agent runs on the session's. |
| `agent_models.claude` | map | no | — | Under Claude Code. OpenCode reads its models from the project's `opencode.jsonc` instead. |
| `agent_models.claude.<name>` | string | — | — | The model of the agent `<name>` (`product`, `analyst`, `designer`, `developer`, `reviewer`, `deployer`, `tester`, `presenter`, `investigator`; not `bir`, which runs on the session's): an alias (`opus`, `sonnet`, `haiku`, `inherit`) or a model ID. |

## `qa`

| Setting | Type | Required | Default | What it does |
| --- | --- | --- | --- | --- |
| `qa` | object | no | — | **Obsolete.** QA is manual and nothing reads this block: delete it. |
