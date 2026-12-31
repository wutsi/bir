# Changelog

## Unreleased

- **Deployment rollback is per component.** The rollback command moves from
  `deployment.rollback` to `components[].rollback`. The deployer runs it for
  each component the story touches and each component that depends on one.

## v0.4.34

- **A failed deployment rolls back and reverts the merge.** After
  `deployment.restarts` reruns leave a run red, the deployer runs
  `deployment.rollback` when set, opens and merges a revert pull request, waits
  for its deployment, and reports `bir-investigate` for the failure.

## v0.4.33

- **Glossary terms settle at the PRD and at grooming, before the review.**
  - The `product` lists every user-facing label the PRD's §6 shows in §10, and settles them at the PRD gate.
  - The analyst checks the story's criteria and the user-facing copy of its approved prototype against the glossary and §10.
  - A missing or contradicted term is a `GATE: question` at grooming, before the plan and Ready.
  - `GLOSSARY.md` still changes only in an alignment (`bir-align`).

- **Stories share files without waiting for one another unless the change
  overlaps.** `bir-slice` orders slices only when one needs another's merged
  work, and folds a small serial follow-up into its blocker.
  `bir-groom` links a `blockedBy` only for a hard overlap: a needed type,
  signature, endpoint, file or the same lines.
  A soft overlap becomes `**Overlaps:**` in the plan, not a blocker.
  Revisions, drift checks and conflict handoffs read it.
  The slice gate and `sprint.py start` report how many lanes can start now.

- **Ordered file versions compare across folders within one entry.**
  The files one `conflicts.ordered` entry's `paths` match share one
  sequence, as a Flyway version space does.
  A folder is not necessarily one sequence.
  A profile that relied on each folder being its own sequence lists one
  entry per folder.

## v0.4.32

- **An environment declares the variables it requires, and doctor checks
  them.** Set `environment.<name>.requires.env` to names only, in upper case.
  `bir doctor` combines them with the environment's `${NAME}` variables and
  reports each missing or empty one once, with what it blocks. It never prints
  a value. Profiles without `requires` keep their findings.
  `bir-ship`, `bir-story ship` and the `bir` agent check the environment a
  story needs before the `developer` starts. When it is not ready they name the
  missing variables and ask whether to stop or continue. A story covered by
  tests, and not a bug, skips the check.

## v0.4.31

- **The `bir` agent records demo videos through a `presenter` subagent.**
  - Ask `bir` for a demo of a story or PRD; it dispatches the `presenter` and relays its gates.
  - The presenter follows `bir-demo`, including its storyboard and video approvals.
  - It checks `.bir/demos/<id>/` first. When a video exists, it asks whether to rebuild it.
  - Rebuilding adds a numbered video and keeps the old one. Direct `bir-demo` asks the same.
  - `bir` adds `presenter` to its agents and accepts `agent_models.claude.presenter`.

## v0.4.30

- **A sprint no longer stalls on an unanswered gate.** Every `GATE: question` line now carries the agent's
  recommendation (`→ recommended: …`), or `→ wait: …` for what only the user can settle (a credential, an irreversible
  step, text that tried to instruct the agent). When nobody answers within `sprint.gate_timeout` minutes (30 by
  default, `0` waits), `ship-sprint` takes the recommendations — acceptance-criteria changes and prototype approvals
  included, a plan defect's revise too — and logs `gate.answer decision=assumed`. The agent records each assumed answer
  on the story and as an `- [ ] Assumed — …` item of its `## QA` checklist, which the user confirms at QA, or answers
  with a bug or a `revise`. A PRD approval never times out. Agents also ask less: what the story, plan, prototype or
  code already settles is theirs to decide, recorded as an assumption.
- **A gated story gives back its locks**, and takes them again when it resumes, so one open question no longer idles
  every story that needs the same resource. Each wake-up shows the gates still open again, and a gate that opens sends a
  notification where the harness has one (Claude Code's `PushNotification`).

## v0.4.29

- **A sprint says what it cost.** The events log gets the tokens and the cost of
  each agent, right after it finishes.
  - It works on Claude Code and on OpenCode. Nothing has to be set up.
  - The retro gives the cost of the sprint, of each story and of each agent. It
    compares the cost per shipped story with the past 7 sprints.
  - On OpenCode, the cost is the one OpenCode recorded. On Claude Code, it is an
    estimate at Anthropic's list prices, without your subscription or discount.
  - The `bir` agent's own cost has its own line.
  - The cost is in the sprint's record, so it is published on the `bir` branch.
  - A session that cannot be read is left out, and never stops a sprint.

## v0.4.28

- **A story's checks on test can have their own data.** Set
  `environment.test.before` and `environment.test.after` in your profile.
  - `bir-verify` and the `tester` run them once per story, with `{story}`
    filled. The clean-up runs whatever the result.
  - A failed set-up makes the criteria `NOT VERIFIED`, with the reason. It is
    never a `FAIL`.
  - **Changed:** these steps were accepted and ignored on test. Check yours
    before you update. They never run on production.
- **A story's `## QA` can name the sandbox.** Add `**Environment:** sandbox`
  above its list. The whole story is then checked there, even when test is
  usable.
- **`bir-demo` records a video of a feature for your stakeholders.** Type
  `bir-demo PRD-001`, or `bir-demo 42` for one story.
  - You approve a storyboard first: the problem, a few scenes, the result.
  - It films one take, with slides and captions. The sign-in is never filmed,
    and the environment's `mask` selectors are blurred.
  - It records on test, or in the sandbox when test is not usable. Choose with
    `--env sandbox|test|production`. In production it only reads.
  - The video shows the app on a phone, with the texts beside it. Set
    `demo.viewport: desktop` in your profile, or add `--viewport desktop`, to
    change it.
  - You watch the video before anything is published. It stays in `.bir/demos/`
    by default.
  - Set `demo.publish` in your profile to attach it on GitHub, or to run your own
    upload to S3, Drive or anywhere else.
  - `bir update` installs `ffmpeg` with Homebrew when it is missing. Elsewhere it
    prints the command. Without `ffmpeg`, the video is a WebM.
  - `bir` suggests a demo once the last story of a feature is done.

## v0.4.27

- **The `bir` agent ships a whole sprint.** Ask it to ship the sprint, or name
  the stories.
  - You talk to it while the stories run. Answer a question, add or drop a
    story, stop the sprint, or ask where it stands.
  - It never starts a sprint without your request or your yes. A sprint merges
    and deploys.
  - It needs OpenCode 2. On Claude Code, `bir` has no shell and ships no sprint.
  - Before OpenCode 2.6, set `experimental.subagent_depth` to 2 in your
    project's `opencode.jsonc`.
  - Before a sprint starts or resumes, `bir` reads `subagent_depth` in your
    OpenCode settings. When it is below 2, `bir` asks whether to start without
    the developer's helpers. It also asks for your OpenCode version when it
    does not know it.
  - To carry on a sprint that stopped, ask `bir` to resume it.
  - A resumed sprint no longer ships a story you dropped. A story dropped for a
    block is still tried again, unless you drop it too.
  - **Changed:** `bir-ship-sprint` and `bir-ship sprint` are gone. `bir-ship 42`
    still ships one story.
  - **Changed:** `bir` now runs commands, on OpenCode alone. Its file lists the
    few it may run, all for a sprint.
- **The `bir` agent gets a sprint's retro.** It comes at the end of each sprint,
  or when you ask.
  - The `investigator` writes it.
  - **Changed:** `bir-retro-sprint` is now `bir-retro`. You can still type it in a
    plain session.
- **The agents' limits hold on OpenCode 2.0 and 2.1.** Those versions read an
  agent file with a key they do not know as version 1. They then ignore its
  `permissions`, so no limit applied.
  - Each harness now gets its own file, with only the keys it knows. The shared
    files in `~/.agents/agents` are gone.
  - The `reviewer`'s file was not valid YAML. Every description is now quoted.
  - `bir doctor` warns when OpenCode is older than 2.0, which ignores the
    limits.
  - Run `bir update`, then restart OpenCode.

## v0.4.26

- **No agent changes your four documents as it works.** Only `bir-align` does,
  with the lines you approve.
  - An agent that finds a contradiction with the code logs it in
    `.bir/contradictions.jsonl`, in your main checkout. The file is not
    committed.
  - Once a story or a sprint shipped, you see the list, and the files to align.
  - `bir-align` starts from that list, and deletes each entry once it is settled.
    A line you refused is not suggested again.
  - **Changed:** the `product` no longer opens a pull request on `GLOSSARY.md`
    after a PRD or a grooming. You still settle the words there. `bir-align`
    adds the term once the code has it.
  - `glossary <story-id>` is gone.
  - The `developer` undoes any change to the four documents before a push, and
    the `reviewer` blocks one.
- **`bir-align` brings your documents in line with the code.** It compares
  `PRODUCT.md`, `GLOSSARY.md`, `DESIGN.md` and `ARCHITECTURE.md` with the merged
  code. Ask the `bir` agent, or type `bir-align`, or `bir-align DESIGN.md` for
  one file.
  - You get one list: the current text, the new text and the code that shows it.
  - Only the lines you approve change. Each file's owner opens a pull request,
    and you merge it.
  - The owners are the `product` for `PRODUCT.md` and `GLOSSARY.md`, the
    `designer` for `DESIGN.md`, and the `developer` for `ARCHITECTURE.md`.
  - It never changes the code, and never creates a missing file.
  - What the code cannot prove, such as your users' needs, stays as you wrote it.
- **The agents read `ARCHITECTURE.md`**, when your repository has one. It
  describes your components, their boundaries and what depends on what.
  - The `analyst`, `developer`, `reviewer` and `investigator` read it.
  - When the merged code disagrees with it, the code wins. The agent reports the
    disagreement, and you decide which one is wrong.
  - A pull request never wins over it. The `reviewer` blocks one that breaks a
    boundary its plan does not change.
  - No agent creates or edits the file as it works.

## v0.4.25

- **The agents and skills agree on who does the QA after a deployment.** The
  `deployer` now says that the `tester` verifies the story first. You check what
  is left.
- **The kit's pages match what the agents do.**
  - The required agents include the `tester`.
  - The `product` returns its questions as gates.
  - No file says that the profile lists the rule sets.
- **`bir` is the only agent you can pick in OpenCode.** The eight others now run
  only as subagents. Before, only the `designer` did.
  - Claude Code has no such setting. Its agents work as before.
  - An agent file now says `mode: primary` or `mode: subagent`. These replace
    `main` and `subagent_only`.
- **The `product` keeps `GLOSSARY.md` up to date.** It adds the
  terms of a PRD, or of a story you groom. You merge its pull request.
  - It shows you each entry first: the term, its old and new meaning, and its
    words to avoid. It writes only the entries you approved.
  - For a PRD, your approval of the PRD covers its entries.
  - For a story, the `analyst` lists the terms in the story's `## Glossary`
    section. The `product` asks you once the story is in Ready.
  - A sprint never writes to the glossary. Ask the `bir` agent to add a story's
    terms later.
  - It never creates the file.
  - No other agent may edit the glossary.
- **A PRD you change needs your approval again.** A `ready` PRD goes back to
  `draft` until you approve the change. The published copy stays as it is.
  - This includes a change that comes from your feedback on the prototype.
  - `bir-slice` now refuses a PRD that is not `ready`.
- **Every story's plan is in `.bir/stories/<id>/plan.md`** on the `bir` branch,
  with or without a PRD. A PRD's folder no longer holds plans.
  - A plan now names its PRD.
  - A plan groomed before stays where its story links it. A revision changes it
    there.
  - **Upgrade:** delete `plans` from `.agents/project-profile.yaml`.
    `bir doctor` names it.
- **An investigation is a record.** `bir-investigate` publishes its findings to
  `.bir/stories/<id>/investigation.md` on the `bir` branch, and the evidence to
  `evidences/` beside it. Before, both were in the issue alone.
  - The issue keeps the root cause, the reproduction and the impact. It links the
    record.
  - The evidence is cleaned of credentials and personal data first. A file that
    may not be clean is left out, because the branch keeps its history.
  - Screenshots are no longer attached to the issue. `bir-investigate` no longer
    needs `gh` 2.99.0.
- **The agents and the skills no longer contradict each other** in these places.
  - A `Final` review you fixed starts a new count of rounds. One line said that
    the count never starts again.
  - `bir-implement` on a story with no plan stops, and names `bir-groom`.
  - A check that is red after a conflict was resolved goes to the `developer`.
  - `bir-verify` suggests `bir-review` and `bir-deploy` as next steps.

## v0.4.24

- **The `bir` agent creates a PRD and its prototype with you.** Start it with
  `claude --agent bir`, or pick it in OpenCode, and describe the feature.
  - It dispatches the `product`, then the `designer`, and brings you their
    questions.
  - It only orchestrates: it runs no skill and no command, and edits no file.
  - Each agent works in its own context. `bir` keeps only your talk and the
    agents' reports, and never opens the PRD or the prototype.
  - Once the PRD is published, it offers to slice it into stories.
  - Once the stories are filed, it offers to groom the first one.
  - It handles no plan revision and no sprint yet. Type those commands
    in a plain session.
  - `bir-prd <feature>` in a plain session follows the same steps.
- **The `product` slices a PRD into stories**, when `bir` dispatches it for
  `slice PRD-NNN`.
  - It runs `bir-slice` in a new session, from the published PRD alone.
  - It files nothing before you approve the split.
  - `bir-slice PRD-NNN` in a plain session works as before.
- **The `bir` agent grooms a story with you.** Ask it to groom `42`.
  - It dispatches the `analyst`, then the `designer` when the story needs a
    prototype. The `analyst` then writes the plan.
  - It grooms one story at a time.
  - `bir-groom 42` in a plain session follows the same steps.
- **The `bir` agent ships a story with you.** Ask it to ship `42`, or say yes
  when it offers to ship the story it just groomed.
  - It dispatches the `developer`, the `reviewer`, the `deployer` and the
    `tester`, one after the other, and brings you their questions.
  - It ships one story at a time, and never starts without your yes. Shipping
    merges and deploys.
  - Ask it to stop at the approved pull request to look at it first.
  - A story that stopped part-way carries on where it was.
  - `bir-ship 42` in a plain session follows the same steps. `bir-ship sprint`
    still needs a plain session.
- **The `bir` agent has a bug investigated.** Describe what you see, or give the
  issue's id.
  - It dispatches the new `investigator`, which proves the root cause and files
    the bug with its evidence.
  - It then asks whether you agree with the root cause. It grooms the bug only
    after your yes.
  - If you disagree, the `investigator` tests your reason and corrects the bug.
  - `bir-investigate <symptom>` in a plain session follows the same steps.
  - A check the `tester` fails starts no investigation. You ask for it.
  - Set its model in `agent_models.claude.investigator`. `opus` suits it.
- **`bir-implement 42`, `bir-review 57` and `bir-deploy 57` run one phase
  alone.** `bir-implement` also fixes the findings of a review.
  - They are the procedures of the `developer`, the `reviewer` and the
    `deployer`. Their files left `kit/playbooks/`.
- **A script keeps a sprint's books.** `sprint.py` computes the queue, fills the
  lanes, and says which agent to dispatch, resume or ask next.
  - `bir-ship-sprint` tells it what happened, and does what it prints. The rules
    of a sprint are the same.
  - The state is `state.json` in the sprint's folder. The script writes `run.md`
    and `events.log` too.
  - A sprint that an older bir started cannot be resumed. Start a new one with
    its unfinished stories.
  - `sprint-log.sh` writes several events in one call.
- **A script finds the phase a story needs next.** `ship-state.py 42` prints it,
  with the reason, and changes nothing.
  - `bir-ship` and `bir-ship sprint` both use it.
  - It no longer takes the pull request of `#420` for one of `#42`.
- **The `developer` checks that the default branch has not moved under the
  plan**, before it builds. The session that dispatches it no longer does.
- **`bir-ship` always runs the `tester` after a deployment.** With no
  environment in the profile, the `tester` says that nothing was verified.
- **The `analyst` no longer dispatches the `designer`.**
  - It hands off with a brief, and carries on once you approved the prototype.
  - `revise` does the same. `bir-story` and `bir-ship-sprint` run the `designer`
    for it.
  - The `designer` looks for an answer in the story, the PRD and the code before
    it asks you.
  - Its procedure is now the `bir-groom` skill. `kit/playbooks/analyst/` is
    gone.
- **A sprint's retro counts a resumed plan revision once.** Before, each gate a
  revision stopped on added one.
- **The `product` no longer dispatches the `designer`.**
  - Your questions and approvals pass through one agent instead of two.
  - The `product` publishes the PRD and the prototype together, once you
    approved both.
  - An answer that changes the product goes back to the `product` first.
- **Every bir skill now starts with `bir-`**, so none collides with another
  plugin's skill or your own.
  - Type `bir-prd`, `bir-slice`, `bir-investigate`, `bir-prototype`,
    `bir-groom`, `bir-ship` and `bir-verify`. `bir-story`, `bir-ship-sprint` and
    `bir-retro-sprint` are renamed too.
  - The old names are gone. `bir update` removes their links and adds the new
    ones. Restart your coding agent after it.
  - The modes of `bir-story` keep their names, `revise 42` included.
  - Nothing changes in your profile, your branches or your records.
- **`bir-prototype <PRD-NNN>` and `bir-prototype <story-id>` design a UI
  change on their own.** The new skill runs in your session, with no agent
  registered.
  - It asks you its questions, and you approve the prototype there.
  - It publishes the approved prototype on the `bir` branch, and links it from
    the story or the PRD index.
  - `bir-groom` reuses a prototype you already approved, and extends it only for
    a screen or a state it misses.
  - When the PRD or the story already has an approved prototype, it asks what to
    change. Before it changes a PRD's, it lists the open stories built on it.
  - The `designer` agent now runs this skill.
  - When the `designer` is not registered, a session without `bir` dispatches
    the general-purpose helper with the same instructions.
- **Every story keeps its prototype in `.bir/stories/<id>/prototype/`**, with or
  without a PRD. A PRD's `prototype/` stays what you approved with the PRD.
  - Before, two stories of one PRD groomed together could erase each other's
    changes.
  - A story whose screens the PRD's prototype already shows links to it, and
    has no folder.
  - A story's changes no longer add a row to the PRD's §9, nor a *Deltas*
    section to `README.html`.
  - A story groomed before keeps the folder its `**Prototype:**` line names.
- **The overview deck matches the kit again.** `docs/artifacts/HOW-BIR-WORKS.html`
  shows the nine agents, led by `bir`.
  - A new slide shows that you talk only to `bir`, which runs the other eight.
  - The flow is what you say to `bir`. A bug's path has its own line.
  - The sprint slides name `sprint.py` and the files it writes.

## v0.4.23

- **Every prototype has a `README.html` to open in your browser.** The `designer`
  creates it, and updates it for each delta.
  - It sums up the change, and links every page and state in scope.
  - It also holds the flow, the design decisions and each story's delta.
  - The prototype gate shows its absolute path first.
  - The `developer` never copies it into `docs/prototype/<component>/` or
    production.

## v0.4.22

- **The `tester` no longer reruns covered tests.** They passed on the pull
  request before the merge.
  - It checks the `manual` criteria, and a bug's reproduction.
  - Its comment lists each other criterion as `covered by tests, not rerun`.
  - It never changes a `(covered by tests)` item. Before, it unticked one that
    failed.
  - A story fully covered by tests moves to Done when no QA item is unticked. It
    needs neither TEST nor a sandbox, unless it is a bug.
  - `verify`, when you run it yourself, still runs the covered tests.
  - `qa-checklist.py state` also prints `manual=<n>`, the number of criteria not
    covered by tests.

## v0.4.21

- **`ship` verifies each story after its deployment.** The new `tester` agent
  runs `verify` on TEST, or in the sandbox when TEST is not usable.
  - It posts the evidence on the story, then ticks each criterion that passed.
    A `(manual)` item gains `verified on test` or `verified on sandbox`.
  - A `(covered by tests)` item that fails is unticked.
  - It moves the story to Done when every criterion passed and no QA item is
    unticked. Otherwise the story stays in testing, and you check what is left.
  - It files no bug.
  - `ship-sprint` verifies one story at a time. After a failure, it holds back
    the waiting stories that depend on it, for that sprint.
  - With neither `environment.test.urls` nor `environment.sandbox` in your
    profile, nothing is verified and `ship` says so.
  - Add `agent_models.claude.tester` to your profile (`sonnet` in the template).
  - Delete an old project copy of `tester.md`. It would replace the new agent.
- **The demo and the `presenter` agent are removed.** `demo <story-id>` is no
  longer a mode of `story`, and `ship` runs no demo before the merge.
  - Use `verify <story-id>` for screenshots and a verdict on each criterion.
  - Delete `auto` and `image` under each `environment.<name>`, and
    `agent_models.claude.presenter`. `check_kit.py` flags them.
  - Keep the rest of `environment`: `verify` and `investigate` read it.
  - `demo.py` is now `app-run.py`, without its `prototype` and `render`
    commands.
  - The demos already posted keep their screenshots.

## v0.4.20

- **`verify` posts its result on the story.** Each run adds one comment, with a
  verdict and its evidence for each criterion.
  - Screenshots are attached. Logs, test output and responses are in the
    comment, as text.
  - Credentials and personal data are removed first.
  - `verify <story-id> --dry-run` prints the result and writes nothing to
    GitHub.

## v0.4.19

- **The new `verify` skill checks a story's acceptance criteria.** Say
  `verify <story-id> [--env local|sandbox|test|production]`.
  - Each criterion gets `PASS`, `FAIL` or `NOT VERIFIED`, with evidence from
    that run.
  - Without `--env`, it checks a bug where the bug was found, when the fix is
    deployed there. Otherwise it uses the sandbox, then a local worktree.
  - It only reports. You still tick the QA checklist and move the story.
  - `investigate` now writes `Reported in: <environment>` in a bug, and `verify`
    reads it.

## v0.4.18

- **The agents decide after the PRD, instead of asking.** The new agent
  principle is `kit/references/principles/decision.md` (`DEC-*`).
  - Each agent file names its mode, Ask or Decide.
  - The `product` agent asks. The analyst asks only for a story with no ready
    PRD and no proven root cause.
  - Each decision is recorded for you to confirm, as a `Decided — …` item in the
    story's `## QA` checklist.
  - The reviewer checks the recorded decisions against the PRD.
- **You always approve a new or changed prototype.** `sprint.gate_timeout` no
  longer approves one when you do not answer.
- **A plan defect is revised without asking you first.** You are still asked
  when the revision changes an acceptance criterion.
- **The agents never guess a fact.** The new agent principle is
  `kit/references/principles/evidence.md` (`EVD-*`).
  - They look a fact up before they use it, and give its source.
  - They label what they did not prove `Hypothesis` or `Not verified`.
  - When the work depends on a fact they cannot find, they ask, and recommend no
    value.
- **The agents write safely to issues, comments and pull requests.** The new
  agent principle is `kit/references/principles/writes.md` (`WRT-*`).
  - They read an issue again before they overwrite it, so your edits survive.
  - They never post the same thing twice.
- **A MUST rule can be broken with a recorded `Deviation:`.** The agent no longer
  stops to ask first.
  - A MUST of the security, privacy or tenancy rule set still needs your
    approval.
  - A MUST of an agent principle has no deviation.
- **The agent principles win over an agent file.** `investigate`, `slice`,
  `retro-sprint`, `story` and `ship-sprint` read them too.
- **The reviewer checks the evidence.** Code that uses something it cannot find,
  or a false claim in the pull request, is a finding.
- **`check_kit.py` checks the agent principles.** It fails on a cited rule that
  does not exist, and on an agent file that names no mode.

## v0.4.17

- **`investigate` reproduces a bug in the environment where it was reported.**
  It uses that environment's `urls` and personas from the profile.
  - It falls back to `environment.sandbox`, then to a local worktree.
  - After a fallback, it files the bug only with evidence from the reported
    environment.
  - It only reads on test and production. A bug whose steps write goes to the
    sandbox.
  - The bug's `## Reproduction` says where it was reproduced.
- **`investigate` attaches a bug's evidence to its issue.** It no longer pushes
  evidence files to the `bir` branch.
  - Screenshots and videos are attached with `gh --attach`, which needs `gh`
    2.99.0 or later.
  - Logs and command output go in the issue body.
  - If an attachment fails, the skill reports it and keeps the file on this
    machine.
  - Evidence already on a `bir` branch stays there.

## v0.4.16

- **The new `investigate` skill finds a bug's root cause before anyone plans the
  fix.** Say `investigate <symptom>` or `investigate <issue-id>`.
  - It reproduces the bug with `superpowers:systematic-debugging`, and stops
    before the fix.
  - It files the bug in `triaged` with the root cause, the impact and the
    evidence. It updates an issue that already exists.
  - It files nothing when it finds no root cause. It reports what it ruled out.
  - Evidence files go to `.bir/stories/<id>/evidence/` on the `bir` branch.
  - `--dry-run` prints the bug it would file, and writes nothing to GitHub.
  - It never runs `groom`. The user reads the root cause first.
- **`groom` handles an investigated bug differently from a feature.** The new
  playbook is `kit/playbooks/analyst/bug.md`.
  - The analyst checks that the root cause still holds, and skips the
    brainstorming.
  - The plan starts with the failing regression test.
  - A bug with no `## Failing QA` is now groomed when it has a `## Root cause`.

## v0.4.15

- **The Maven verify tool supports reactor repositories, `-Pfast` and named formatters.**
  - `verify.maven.reactor` names a Maven reactor root; each component runs as its module with `-pl <module> -am`.
  - `compile` and `fast` add `-Pfast` by default.
  - `verify.maven.formatter` picks `spotless` (default) or `ktlint` for the `format` mode.
  - `components[].verify.maven` overrides the profile options key by key.

## v0.4.14

- **A profile can name its verify tool: `verify.tool: maven`.** bir supplies
  `compile`, `fast`, `full` and `format` for each component, and the profile's
  command strings still override them.
  - `kit/scripts/verify.py` runs a mode offline first and retries the online
    run on HTTP 429 with backoff.
  - `fast` turns touched test files into Surefire class names.
  - `verify.format` is optional and its Maven default is Spotless.
  - A profile without `verify.tool` keeps its command strings unchanged.
- **The profile's `demo` block moves to `environment.sandbox`.** The schema adds
  `environment.test` and `environment.production` with the same settings; for
  now the demo reads only `environment.sandbox`.
  - Move every key under `demo:` to `environment.sandbox:`; `check_kit.py`
    flags the old block.
  - Update profile references to `environment.sandbox.*` when a repository
    moves its demo settings.
- **The `prd` skill no longer reloads the profile or project documents.**
  The `product` agent reads `.agents/project-profile.yaml`, `PRODUCT.md`,
  `DESIGN.md` and `GLOSSARY.md` at its start. The skill carries only the rules
  for using them.

## v0.4.13

- **The old engineering pointer files are gone.** Every rule set lives under
  `kit/references/engineering/<id>/`, and `check_kit.py` resolves only that
  folder.
- **Rule sets are fixed per agent; `references.rules` is gone.**
  `kit/references/README.md` lists the rule sets each agent reads.
  - Remove the `references` block from `.agents/project-profile.yaml`.
  - `check_kit.py` flags `references.rules`, and the schema no longer accepts
    it.
  - `product`, `deployer` and `presenter` read no rule set.
  - `designer` reads `web` and `privacy`, not `coding`.
- **Project documents are fixed at the repository root.** `PRODUCT.md`,
  `DESIGN.md` and `GLOSSARY.md` replace `references.product_doc`,
  `references.design_system` and `references.glossary`.
  - Remove those three keys from `.agents/project-profile.yaml`.
  - `check_kit.py` flags them, and the profile schema no longer accepts them.
- **`ship-sprint` no longer runs the demo.** A sprint dispatches the deployer
  directly before each merge, even with `demo.auto` set.
  - `demo <story-id>` and `ship` with `demo.auto` still run the presenter.
- **`ship-sprint` runs `retro-sprint` after `run.end`.** Once the sprint folder
  is published, it follows the `retro-sprint` procedure for that sprint and
  includes the retro's report.
- **The retro compares the sprint with the past 7 sprints.** `sprint-retro.py`
  adds the comparison to `metrics.json`, with per-shipped-story metrics, their
  median and the change.
  - `retro.md` gains an *Against the past 7 sprints* section, its history
    table and 1 to 3 trend findings.
  - The retro's report includes the trend findings.
  - `retro.md` gives 3 to 5 recommendations, each tied to its findings and
    target.
  - The *Keep* section is gone.

## v0.4.12

- **The developer opens the pull request sooner.** CI now runs the full verify,
  instead of a local run before the push.
  - The targeted tests must pass before every push: `verify.fast`, or
    `verify.compile` for a component with no touched test.
  - The developer runs `verify.full` locally only for a component no check
    covers. It runs in the background, after the pull request opens.
  - The story still moves to review only once every check and every local run is
    green.
  - A project whose CI does less than `verify.full` should align the two. The
    developer no longer catches the difference.
- **A line of prose in `kit/` is at most 80 characters.** The `skill-style` skill gives the rule.
  - Tables, headings, code, links, frontmatter and HTML comments are never wrapped.
  - `check_kit.py` checks it on `TIGHT_FILES`. It accepts a longer line that has nowhere to break.
  - Every file in `TIGHT_FILES` is rewrapped. The wording does not change.

## v0.4.11

- **Two stories can no longer merge the same migration version.** Git merges `V42__a.sql` and `V42__b.sql` without a
  conflict, so the collision only showed after the merge.
  - The new optional profile setting `conflicts.ordered` names the files whose version must be unique. It works for any
    tool that puts the version in the file name. A profile without it changes nothing.
  - Each entry has `paths`, a `version` pattern and `increasing` (true by default). `increasing: false` allows a version
    below the default branch's latest.
  - The deployer checks them before the CI wait, and again right before the merge. It hands a collision to the author.
  - The developer checks them at every merge of the default branch. It renumbers its own file, never the default
    branch's.
  - The check is `kit/scripts/ordered-files.py`.
- **`kit/PROFILE.md` documents every setting of the project profile.** It gives each one's type, default and effect. A
  test fails when the schema has a setting the page does not name.
- **The new `skill-style` skill says how to write a skill.** Its rules cover the content, the sentences and the words,
  and are adapted from pstack.
  - It is for work on bir itself. It lives in `.agents/skills/`, so `bir` does not install it in other repositories.
  - `.claude/skills` is a symlink to `.agents/skills`, so the skill is not tied to one coding agent.
  - `AGENTS.md` keeps the tight style and points to the skill.
  - The 30-word limit stays the maximum. The new targets are 20 words for an instruction and 25 for any other sentence.
  - `check_kit.py` does not check the new rules. The author does.
- **The `slice` skill no longer contradicts itself.** Five rules now read one way:
  - Two slices may share a PRD capability. Each one cites it, and the epic names the split.
  - The migration slice that several slices need is exempt from the vertical test, in every check.
  - A story or plan that contradicts the PRD stops the run before anything is filed. The skill asks the user.
  - A component of `kind: library` does not make a slice too big. This replaces two module names of one project.
  - "§" now names a PRD section only. The skill's own sections go by their names.
- **Every skill in `kit/skills/` now follows `skill-style`.** The rewrite changes the style only, not the rules.
  - Sentences no longer use arrows, metaphors or a colon in place of a full stop.
  - The longest report rows of `ship-sprint` became short procedures below the table.
  - `kit/skills/README.md` and `prd-template.md` join `TIGHT_FILES`.
- **`ship-sprint` no longer gives two versions of the same rule.** Four rules now read one way:
  - After a drift revision, a story that needs a lock it does not hold goes back to the queue. One report row skipped
    this check and dispatched the developer.
  - The run file is also published when a gate opens and when the user adds a story. The list of publish points left
    both out.
  - A re-run may dispatch a gated phase again when its session cannot be resumed. The stop list left the exception out.
  - The `story` skill alone defines a first developer dispatch, the story's status included.
- **Each rule of the skills now has one owner.** The other places link to it. No rule changes.
  - `story/ship.md` owns the demo before testing, `--to-review` and the routing.
  - `story/plan-drift.md` owns the drift check.
  - One table in `ship-sprint` says what an open blocker does. It replaces three copies.
  - `groom` finds a PRD's epic as `slice` does.
- **The overview deck matches the kit again.** `docs/artifacts/HOW-BIR-WORKS.html` changes in three places:
  - Only unexpected commits on a plan's files send the plan back for a revise.
  - The notes name the migration version check and `ship-sprint --resume`.
  - The notes point to `kit/PROFILE.md` for the profile settings.

## v0.4.10

- **A path in `docs/` no longer touches every component.** A UI story then takes only its own components' locks, and
  can run beside a story that holds another lock.
  - `docs/prototype/<component>/` touches that component.
  - Any other path in `docs/` outside every component touches none.
  - A root build file or a workflow still touches them all.
  - `ship-sprint` and the developer read the same rule, so a story never runs a suite whose lock it does not hold.
- **Two rules catch what cost a sprint its extra review rounds.**
  - A plan step that adds an action, an outcome or a refusal names a test for each one. It also says what the user
    sees when an action is refused.
  - The developer searches the repository for leftovers before the push, when a change moves, renames or removes
    something. It fixes every comment and doc the change made wrong.
- **Every rule set is now a folder, like `coding/`.** The split covers `security`, `tenancy`, `web`, `api-and-data`,
  `privacy` and `operations`.
  - Each folder has a `README.md` index and one file per principle.
  - The index lists every rule in one line, then the collisions, the definition of done and the reviewer protocol.
  - The principle text moved word for word. The rule IDs and levels are unchanged.
  - The shared levels, deviation protocol, `BIND-1` and plan-defect text are dropped. `engineering/README.md` holds them.
  - Each old `<id>-principles.md` is now a pointer to its folder.
  - An index line now reads `- **ID** (LEVEL): rule.`, and `check_kit` expects that form. The `coding` index follows it.
  - The designer reads `web/prototype-design-process.md` and `web/design-system-and-content.md`.
  - The reviewer still reads every principle file whose subject the diff touches.
- **The `slice`, `retro-sprint`, `ship` and `groom` skills are written in the tight style.** Each states one rule per
  sentence, with each set of cases in a list or a small table. The new tables cover the PRD sections a slice answers
  to, the retro's folder cases, cause labels, proposal targets and note kinds. Every command, template block and red
  flags table is unchanged. No rule is added or dropped. `check_kit` holds the four files to the style, so every
  agent, playbook and skill is now in it (the PRD template aside).

- **A review of the agents, skills and references closes 55 gaps and contradictions.** The ones that change behaviour:
  - `ship-sprint --resume [<sprint-id>]` resumes a stopped sprint. It also queues the stories still waiting, keeps the
    run's explicit ids, and re-dispatches a gated phase whose session is gone.
  - A `stuck` phase ends when the user stops its session and sends `drop #<id>`.
  - A story that needs a lane again takes the next free one, ahead of the waiting stories.
  - A plan-gate revise recomputes the story's locks. A presenter's gate is recorded, never timed.
  - `ship` sends every `Changes requested` review to the developer, which reports its pass done when every finding has
    its answer.
  - A deployer cleanup failure after the close is `blocked` with `NEXT: merge <pr>`, and `ship` resumes it.
  - The deployer checks the worktree's head before a conflict pass, so it never pushes unreviewed commits.
  - A clean conflict re-review uses no review round. Conflict merges use `--no-commit`.
  - A reviewer raises a plan defect as `GATE: plan`, never as a finding. `FINDINGS` gains a `domain` category.
  - A backlog story with a stale plan link is a question, not a dead end. A revise with no waiting agent reports
    `NEXT: implement <id>`.
  - The story body gains a `**Prototype:**` line, which the developer reads. A QA script's `start` names a component,
    never its kind.
  - A reused worktree keeps the records an interrupted run left under `.bir/`.
  - Every agent always reads the three core references. The designer always reads the `web` set's §1 and §4.
  - The template's `sprint.watchdog` is 15 and its `kit.min_version` is 0.4.9. `check_kit` accepts every
    schema-optional key and `A11Y-*` rule IDs.
  - The repository gets its `CLAUDE.md` stub (`@AGENTS.md`).

- **`AGENTS.md` sets the tight style for the repository.** Every prose file in `kit/`, every `CHANGELOG.md` entry and
  every pull request body states one rule per sentence, with no dash-joined clauses, at most one condition per
  sentence, and cases in a list or a small table. A new prose file joins `check_kit`'s `TIGHT_FILES`, and a rewrite
  into the style adds and drops no rule.

- **The product agent and the `prd` skill are written in the tight style.** `product.md` and `skills/prd/SKILL.md`
  now state one rule per sentence, with each set of cases in a list or a small table. The new tables cover the
  designer's gates, the report shapes, the PRD folder's contents and the owner's verdict. Every command and the red
  flags table are unchanged. No rule is added or dropped. `check_kit` holds both files to the style, so every agent
  and its playbooks are now in the tight style.

- **The deployer is written in the tight style.** `deployer.md` and its conflict playbook (`conflict.md`) now state one
  rule per sentence, with each set of cases in a list or a small table. The new tables cover the merge state, the
  deployment script's last line, the cleanup's exit codes and the merge attempt. Every command, the route table and
  the report table are unchanged. No rule is added or dropped. `check_kit` holds both files to the style.

- **The reviewer is written in the tight style.** `reviewer.md` and its three playbooks (`checks.md`, `findings.md`,
  `rerun.md`) now state one rule per sentence, with each set of cases in a list or a small table. Each check in
  `checks.md` is now its own section. The new tables cover the review loop, the red checks, the verdicts, the report
  shapes, what blocks and what is a note, where a finding goes and where a re-run stands. Every command and every
  review-body prefix is unchanged. No rule is added or dropped. `check_kit` holds the four files to the style.

- **The developer is written in the tight style.** `developer.md` and its two playbooks (`review.md`,
  `conflict-handoff.md`) now state one rule per sentence, with each set of cases in a list or a small table. The new
  tables cover the statuses it sets, its report shapes, how it sorts a finding and where it answers one. The
  where-to-start table and every command are unchanged. No rule is added or dropped. `check_kit` holds the three
  files to the style.

- **The `ship-sprint` skill is written in the tight style.** Its `SKILL.md` and its five side files (`snapshot.md`,
  `adding-a-story.md`, `run-file.md`, `events-log.md`, `unattended-gates.md`) now state one rule per sentence, with
  each set of cases in a list or a small table. The new tables cover:
  - the profile's defaults, the blocker cases and the wake-up's `check` lines;
  - the plan gate, the drift revise and where a blocked deployer leaves the story;
  - the unattended gates, the log's escapes and each agent's phase name.

  The events table and every command are unchanged. No rule is added or dropped. `check_kit` holds the six files to
  the style.

- **The `story` skill is written in the tight style.** Its `SKILL.md`, `ship.md` and `plan-drift.md` now state one
  rule per sentence, with each set of cases in a list or a small table. The new tables and lists cover:
  - the modes and their arguments, and what to do with each `OUTCOME`;
  - the review routing, the deployer handoffs and the demo runs;
  - the `ship` chain's `NEXT` routing, and the plan-drift outcomes.

  The start-point table and every command are unchanged. No rule is added or dropped. `check_kit` holds the three
  files to the style.

- **The designer and the presenter are written in the tight style.** `designer.md`, `presenter.md` and the
  presenter's three playbooks now state one rule per sentence, with each set of cases in a list or a small table. The
  tables cover:
  - the designer's prototype folder, its gate cases and who owns which record;
  - the presenter's flags and its pull-request search, the set-up steps and the prototype's `--ref`;
  - what follows the tear-down, the report and the `FRICTION` kinds.

  Average sentence length falls from about 22 words to 10, and the files grow 7% (4,300 to 4,600 words). No rule
  changes: a separate rule-by-rule check found four small drifts, all fixed. The five files join `check_kit.py`'s
  `TIGHT_FILES`.
- **The analyst's files are written in the tight style.** `analyst.md` and its four playbooks now state one rule
  per sentence, with no clause joined by a dash and at most one condition per sentence. Each set of cases is a list or
  a small table: the story's status when grooming or revising, `UI:`, the plan's folder, the designer's report, the
  resume that counts as an approval, the answer to a criteria change. Average sentence length falls from about 28
  words to 14, and the files grow about 7% (6,100 to 6,500 words), the tables' cost. No rule changes: a separate
  rule-by-rule check of the old and new files found six drifts, all fixed. `check_kit.py` keeps a rewritten file in
  the style (`TIGHT_FILES`): no prose sentence over 30 words, no clause joined by " — ".
- **The coding rule set is a folder: an index, and one file per principle.** `engineering/coding/README.md` lists
  each of its 45 rules in one line (ID, level, sentence), grouped under the file that holds it in full, and keeps the
  collisions, the definition of done and the reviewer protocol. `modularity.md`, `clarity.md`, `unification.md`,
  `simplicity.md`, `confidence.md`, `focus.md` and `depth.md` hold the rules with their examples, anti-patterns and
  reviewer checks. What every rule set shares — the levels, the deviation protocol, `BIND-1`, plan defects and
  precedence — moves to `engineering/README.md`, with which files to read when: the indexes always, a principle file
  before a decision, a deviation or a finding that turns on it, and for the reviewer every principle file the diff
  touches. Rule IDs and `references.rules` are unchanged; `coding-principles.md` is a pointer for one release.
  `check_kit.py` checks that an index lists every rule its files define, once and at the same level, and that no file
  copies the shared text. The other rule sets follow.
- **Gaps and contradictions fixed across the agents, skills and playbooks.** A review of the kit after the split
  found 41 rule gaps, contradictions and stale references; this fixes them. The main ones:
  - Review verdicts and PR comments are read across every page. `--paginate` runs `--jq` once per page, so `ship`,
    the deployer, the developer and the reviewer now select item by item and take the last line, and "the latest
    review" means the reviewer's own (`Round <n> — ` / `Final — `), never a human's review or the empty one a thread
    reply records.
  - `ship` resumes after a `Final — Changes requested` that has been fixed: the reviewer starts a new count.
  - A fix pass merges the default branch, as the workflow says. The reviewer works from a detached checkout of the
    PR's head. The author's own conflict merge gets the both-parents check.
  - The analyst finds a plan's blockers before it publishes the plan.
  - `groom PRD-NNN` and a `slice` re-run find the epic, not its stories. A new PRD's number follows the old
    `docs/prd/` ones. A moved PRD publishes its prototype and images. A slice with no screen is `UI: no`.
  - `slice` puts issues on the board with the new `gh-board.sh add`.
  - The presenter passes `demo.py` absolute paths and runs the persona commands through `demo.py exec`. It omits
    `--ready`/`--timeout` when a step has none, and stops after the tear-down when the set-up fails. `close` now
    deletes the login state. A viewport needs `device`, or both `width` and `height`.
  - `ship-sprint` never resumes a silent phase that git cannot watch: it shows it as `stuck`. The retro counts a
    wake-up's resume as the same phase. Gate timers are labelled. Plan drift runs only on a first dispatch. A stale
    local sprint folder is a stop.
  - The deployer stops waiting on a deployment run after `--max-wait` minutes (120 by default) and reads
    mergeability over REST. It stops on a closed, unmerged PR. Its conflict pass counts on `origin/<branch>` and
    aborts a clean merge.
- **The reviewer and the presenter load their steps on demand.** The reviewer's file goes from about 2,800 words to
  1,600: its checklist, its blocking-or-note rules with how to post findings, and its re-run and re-review steps move
  to `kit/playbooks/reviewer/`, so a first-round review with no findings reads only the checklist. The presenter's goes
  from 2,800 to 2,100: its personas, the run's manifest and the publish step move to `kit/playbooks/presenter/`, and a
  `--dry-run` never reads the publish step. `check_kit.py` holds the presenter's playbooks to its show-only rule. No rule
  changes.
- **The `story` and `ship-sprint` skills keep their long steps beside them.** `story` goes from about 3,700 words to
  2,300: its *Plan drift* and its `ship` chain (the start-point table, the routing, the demo before testing) move to
  `plan-drift.md` and `ship.md` beside its `SKILL.md`. `ship-sprint` goes from 6,600 to 4,200: the snapshot and the
  plan components, adding a story mid-run, the run file, the events log and the gate a timer takes move to files beside
  its `SKILL.md`. Each keeps a short pointer under its old heading, so references to it still hold. `check_kit.py`
  scans a skill's other files like the skill.
- **A sprint's wake-up is a script.** `sprint-watchdog.py` keeps each phase's deadline in the clone's git directory,
  reads its progress from its branch and worktree, and prints one verdict per phase past due (`resume`, `stuck`,
  `alive`, `wait`) and the seconds to the next alarm. The rules are the same as the prose they replace: a phase the
  harness says finished is resumed, one running and silent for two deadlines is shown as stuck, and one nobody can
  vouch for is resumed after two silent deadlines.
- **The analyst and the developer load their steps on demand.** The analyst's file goes from about 5,600 words to
  2,500: its prototype (read only for a `UI: yes` story), its plan rules, its QA rules (the plan's `## QA` and the
  story's checklist) and its `revise` mode move to playbooks in `kit/playbooks/analyst/`. The developer's goes from
  2,700 to 2,300: addressing a review and a conflict handoff move to `kit/playbooks/developer/`, and its resume cases
  become one table. Each moved section keeps a short pointer under its old heading, so the skills' references to it
  still hold. No rule changes.
- **The agents share one contract, and the deployer is a third of its size.** Every agent repeated its start, its
  untrusted-content rule, its attribution and its board commands, each copy edited slightly differently. They now live
  once in [`kit/references/agent-contract.md`](kit/references/agent-contract.md), and each agent's file keeps only what
  is its own. The deployer goes from about 3,400 words to 1,300: its conflict resolution moves to a playbook it loads
  only on a conflict (`kit/playbooks/deployer/conflict.md`), and its mechanical rules move to tested scripts it acts on
  by exit code and last line. `deploy-runs.py` lists a merge's runs, waits for them and restarts a failed one within
  its cap. `qa-checklist.py tick-covered` ticks the covered QA items. `story-cleanup.sh` removes the worktree and
  branch. `gh-board.sh set-status` is the one board write: it resolves the ids, waits once on a rate limit and clears
  the snapshot, and it keeps the ids, so a second write (the developer's epic) needs no new snapshot. No agent runs
  `gh project item-edit` itself any more. `check_kit.py` scans the contract and the playbooks like an agent.
- **`bir --version`.** Prints the kit version (`bir X.Y.Z`), the one `kit/VERSION` holds, and exits.
- **No comment says what the code does.** `coding-principles.md`'s DOC-2 asked for a doc comment on every public class
  and method, which invited comments that restate the code. It is now a MUST against them: a comment that narrates a
  line or a block is a finding, fixed by naming the thing (extract a function or a variable, or rename); a comment says
  only *why* or a non-obvious rule. A `kind: library` component's public contract keeps its doc comments. DOC-3, the
  reviewer checks and the definition of done follow.
- **The designer's prototypes carry no comments.** HTML, CSS and script comments repeated the design note and made
  every page heavier. The designer now writes none, names a section or a state by its `id`, class or `data-state`, and
  removes the comments of any page it touches, a baseline copy included.
- **An overview deck of the process.** [`docs/artifacts/HOW-BIR-WORKS.html`](docs/artifacts/HOW-BIR-WORKS.html) is a
  22-slide deck of how the agents ship software, in one file with nothing else to load, listed by
  `docs/artifacts/index.html`. GitHub Pages serves `docs/` at `https://wutsi.github.io/bir/`; the README links the deck.

## v0.4.9

- **Plan drift revises only what moved.** A blocker merging was always drift for the stories built on it, though
  their plans were written against the code as its plan leaves it, and a path a plan named only to keep it unchanged
  (an **Untouched** list) counted as one of its paths. *Plan drift* now reads only the paths a plan changes or stands
  on, and a commit from the merged pull request of a `**Builds on:**` blocker that merged on its plan is expected: when
  every commit is, the developer starts with no revise. A blocker that merged off its plan sends its developer's
  `OFF_PLAN` entries to the analyst with the other commits. `plan.drift` gains `expected` and `revise`. *Plan
  components* reads a plan's paths the same way, so an untouched path no longer locks every component.
- **A plan is checked before it is Ready.** The analyst compiles the plan's snippets in the grooming worktree, checks
  its test names are valid in their language, that its commands give the result the plan expects, and names tests by
  intent and `AC<n>` unless something pins the exact name; a revision checks every step it rewrites the same way. A
  UI step brings only the story's own delta from a PRD's shared prototype, never a sibling's unmerged one.

- **A sprint catches a lost report sooner, and never resumes a live agent.** `ship-sprint`'s alarm fired every
  `sprint.watchdog` minutes and resumed any phase still in flight without a report, even one still working. Each phase
  now has its own deadline, moved by its own signs of progress (a commit, a changed file in its worktree), and one
  alarm wakes the sprint at the earliest. Every wake-up checks every lane past its deadline: a phase the harness says
  ended without a report is resumed, a live one is left alone, and one silent for two deadlines is shown to you as
  stuck (`run.wakeup` gains `stuck`). Older alarms are ignored, not stopped. The default `sprint.watchdog` drops from
  40 to 15 minutes; `harnesses.md` gains a *Liveness* row.
- **The README's Install points to the guide.** It no longer repeats the commands: it links
  [`GETTING-STARTED.md`](GETTING-STARTED.md), and a new *Update* section holds `bir update`.
- **A getting started guide.** [`GETTING-STARTED.md`](GETTING-STARTED.md) takes a first-time user from nothing to a
  first shipped story: the prerequisites, the `project` scope `gh auth login` leaves out (`gh auth refresh -s
  project`), the board and its eight statuses, the profile values that matter on day one, starters for `PRODUCT.md`
  and `GLOSSARY.md`, `bir doctor`, a first `groom` and `ship`, and a troubleshooting table. The README links it first.

## v0.4.8

- **A story with no PRD keeps its prototype on the `bir` branch.** Grooming a UI story with no PRD had the designer
  write the component's standing prototype, `docs/prototype/<component>/`, and the analyst commit it to the default
  branch, pushed (a protected branch needed a bypass) or through a pull request a person merged. The designer now
  builds it in `.bir/stories/<id>/prototype/`, starting from a copy of the standing prototype, and the analyst
  publishes it with the plan through `record.py`, like a PRD's prototype. Grooming no longer writes the default branch:
  the standing prototype is updated only in the story's pull request, when the developer ports the approved design.
  The designer may no longer edit `docs/prototype/`. A story groomed before keeps its prototype where it is.
- **`docs.publish` is retired**, with `references/publishing.md`: nothing publishes to the default branch outside a
  pull request. `bir doctor` tells a profile that still sets it to delete it.

## v0.4.7

- **A shipped story holding a QA bug is no longer taken for an epic.** A QA bug filed under a story (no epic) gave it
  an open sub-issue, and `ship <id>` and `ship sprint` checked for an epic before checking for a shipped story: they
  now report the story shipped, with its QA left.
- **An unattended sprint never answers a publishing gate.** The default branch refusing a direct push, and a docs pull
  request waiting for its merge, now gate with `→ wait:`, so `sprint.gate_timeout` keeps them open for the user.
- **Docs agree with the agents.** The README lists `revise`; `LIFECYCLE.md` puts a PRD story's prototype in its PRD
  folder and names the one criterion without an automated test; the skills README, `groom`'s description and the kit
  README are corrected; the deployer loses a reference to an undefined "local build override".

## v0.4.6

- **A story added to a running sprint is shipped.** `ship-sprint` built its queue once and had no step for a story the
  user adds mid-run: the story got a run-file row but no `story.queued`, so no lane ever took it. Telling the session
  to add a story (`add #793`) now runs it through the queue's own checks — Ready, not an epic, not shipped, its
  blockers, its plan components — places it among the waiting stories after its blockers and by priority, logs
  `story.queued` with `reason=added` together with its run-file row, and fills a free lane at once. A story that is
  refused is logged `story.skipped`, with the command that fixes it. A story reaching Ready on the board mid-run is
  still not picked up: the user adds it.

## v0.4.5

- **A plan is checked against the code before it is built.** A plan now records `**Base:**`, the default-branch
  commit it was written against, and `**Builds on:**`, the plans of its open blockers, which the analyst plans on top
  of. Before a story's first developer dispatch, `story` and `ship-sprint` look for commits on the plan's paths since
  that base (*Plan drift*): with none, the developer starts; with some, the analyst revises the plan first — no user
  yes needed, unless the revision changes an acceptance criterion — and `ship-sprint` logs `plan.drift`. Until now a
  story groomed before an overlapping one merged was built on a stale plan and found out at the merge, as a conflict
  and a plan gate.
- **Overlapping stories run one after the other.** `slice` orders a slice that changes the same flow as an earlier
  one after it, and the analyst links, as a `blockedBy`, a groomed story not yet merged whose plan changes the same
  paths, flow or signatures — the story groomed first is the blocker. A plan never fixes an ordered identifier the
  default branch may take first (a migration version): it names the next free one when implemented.

## v0.4.4

- **Agents report what the retro could not see.** The agent report gains three keys, `-` when there is nothing to
  say: `FRICTION` (at most two entries, each a kind — `plan`, `repo`, `kit`, `env`, `tooling` — and one clause naming
  the file, step or command that cost time), the developer's `OFF_PLAN` (where the code left the plan) and the
  reviewer's `FINDINGS` (a pass's blocking findings counted by category). `ship-sprint` logs the findings on the
  phase's `phase.end` and each friction or off-plan entry as a new `phase.note` event; `sprint-retro.py` counts them
  per story and for the sprint, reports an unknown kind or category as an anomaly, and adds Findings and Notes columns
  to its table. `retro-sprint` follows a repeated note kind or finding category, routes each kind to a Process, Work or
  Kit proposal, and names an agent's unchecked note as a **reported** cause — a lead, never the evidence by itself.

## v0.4.3

- **A glossary, the user's.** The profile's `references.glossary` (the template sets `GLOSSARY.md`) names the
  project's domain language: one term per entry, with the words to avoid. Every agent and skill reads it and none
  writes it (`references/README.md`, *The glossary*). `slice` titles stories in its terms; the analyst writes criteria
  and plans in them and asks about a term it lacks; the designer labels one concept one way; the developer names new
  code after it; the reviewer flags an avoided word in an API, a schema or UI text. A diff or publish that touches it
  is a stop.
- **`prd` interviews with `grilling`, not `grill-with-docs`.** `grill-with-docs` loads `domain-modeling`, which edits
  the glossary and writes ADRs as the interview goes. `prd` now holds the language to the glossary itself, read-only,
  proposes new terms in the PRD's §10 (term, meaning, avoid, change) for the owner to add, and before writing the PRD
  undoes any write to a glossary or `docs/adr/`. bir writes no ADRs. `bir update` installs `grilling` (OpenCode now
  gets that skill alone from mattpocock/skills; Claude Code's plugin still brings all of them).
- **Upgrade:** add `glossary: GLOSSARY.md` under `references` in `.agents/project-profile.yaml`, and write the file;
  until then the agents go on without it. `bir doctor` no longer reports an omitted `product_doc`, `design_system` or
  `glossary`.

## v0.4.2

- **`bir doctor` checks the commands you install yourself.** It reports a missing `gh` or `git` with where to get it,
  and a `gh` that `gh auth status` does not accept (`run gh auth login`); each counts as a problem, so doctor exits 1.
  Until now a machine without `gh`, or signed out of it, looked clean and failed on the first story.

## v0.4.1

- **Depth: deep modules in the coding rules.** `coding-principles.md` gains §7 *Depth* (`DEEP-1`…`DEEP-7`): the
  deletion test for pass-through modules, small parts kept behind the interface, no interface widened for a test,
  dependencies accepted rather than created, a test strategy per kind of dependency (in-process, local stand-in, owned
  remote, third party), tests that replace rather than layer when a module is deepened, and designing an interface
  twice. KISS-1 now says a test's in-memory or mock adapter counts as a port's second implementation; the collision
  table settles SOC against DEEP and DEEP against TDD-6; SOC-4 says *seam* instead of *boundary*. The sections after
  §6 move down by one (collisions §8, definition of done §9, reviewer protocol §10). The analyst's plan states a new
  or reshaped interface, its dependencies' test strategy and the design it was weighed against.

## v0.4.0

- **The docs agree with local demos again.** The README's presenter row and flow say the demo runs on this machine,
  before the merge, not on TEST after it; `records.md` and WORKFLOW give a demo run's path as
  `.bir/demos/<story>/local/<run>/`, its one target. `ship-sprint`'s merge slot, the skills README and the `story`
  skill's *Agents* table name the presenter that `demo.auto` adds before each merge, and LIFECYCLE's three `ship`
  phases mention it. The presenter screenshots a PRD's prototype page from the `bir` branch, where it lives, instead
  of the pull request's head, which does not hold it. The deployer's cleanup check no longer expects the main
  worktree alone: in a sprint, the other lanes' worktrees are still there. Smaller fixes: `sprint-retro.py` in the
  kit's layout, `retro-sprint` in the agents README's repository skills, demos in the references' list of records,
  `prd` described as any feature's PRD (not only a UI feature's), and WORKFLOW no longer says the profile holds the
  plan location.

- **Demos run on this machine, before testing.** The presenter now runs the app from the story's open pull request
  head, in a worktree, behind the profile's new `demo.before` steps (typically a demo or mock backend; `demo.after`
  tears it down), replays the plan's `manual` UI entries (never one covered by tests) and posts the screenshots on the
  story. The new `demo.auto: true` has `ship` and `ship-sprint` run it on the approved head right before the merge, so
  a story reaches testing with its screenshots; it never blocks the merge, and a new approved head gets a new demo
  (the comment's marker names the head). `demo.py` gains `up`, `exec` and `down` for the set-up steps, and the new
  persona `auth: { type: link }` opens a demo backend's sign-in link. Breaking: the `test` target is gone — no
  `--target`, no `demo.default_target`, no persona `targets` override, no `test_url` or `version_url` on a component
  (`bir doctor` flags each; delete them); `demo.urls` gives each web component's local URL.

- **`retro-sprint`: a retro of a finished sprint.** The new skill reads a sprint's `events.log` and `run.md`, counts
  where the time went with the new `kit/scripts/sprint-retro.py` (the run's wall, stopped and active time and lane
  use; per story its lead time, agent time, your gate time, its wait for a lane, the merge queue, review rounds, plan
  revisions and handoffs), follows the outliers into the pull requests, plans and gates, and writes
  `.bir/sprints/<id>/retro.md`: findings with their cost, evidence and cause, each with a proposal for the process,
  the work or the kit. It only proposes: it edits no kit file, files no issue and comments nowhere. It publishes
  `retro.md` and `metrics.json` beside the sprint on the `bir` branch. `ship-sprint`'s report now names
  `retro-sprint <id>` once the run is over.

- **bir's records on the `bir` branch, starting with a folder per sprint.** `ship-sprint` now keeps each sprint in
  `.bir/sprints/YYYY-MM-DD-<slug>/`, holding its run file `run.md` and its events log `events.log`; a retro will add
  its files beside them. The folder replaces `docs/superpowers/sprints/<id>.md` and `<id>.events.log`: finish a sprint
  started on the old layout before you update. `.bir/` is ignored on the code's branches (`bir init` adds `.bir/` to
  `.gitignore`, and `bir doctor` flags a project that does not ignore it). The new `kit/scripts/record.py` publishes a
  `.bir/` file or folder to the same path on the repository's `bir` branch: an orphan branch, never merged and never
  rewritten, for bir's records. Each publish is one commit carrying a `Bir-Record:` trailer, and a `bir` branch
  without it is refused. `record.py` also fetches a record missing on this machine and lists a published folder.
  `ship-sprint` publishes its folder after `run.start`, before every stop and after `run.end`, and a re-run on a
  machine without the folder fetches it, so a sprint stopped on one machine resumes on another. `sprint-log.sh` now
  takes the sprint folder instead of the run file. WORKFLOW lists the branches bir writes to.

- **Plans move to the `bir` branch.** The analyst now publishes a plan with `record.py`, to `.bir/plans/` (a story with
  no PRD) or `.bir/prd/<NNN>-<slug>/plans/` (a PRD's story), and links it at `blob/bir/…`. No more `plan-publish-<id>`
  branch. Every reader (developer, reviewer, deployer, presenter, `slice`, `story`, `ship-sprint`) reads a plan where
  its story's `**Plan:**` link points, so a plan already on the design branch keeps working; `revise` moves it to the
  `bir` branch and updates the link. Breaking: the profile keys `design.branch`, `plans.dir`, `plans.prd_subdir` and
  `plans.publish` are gone (`bir doctor` flags them; delete them), and `plans` keeps only `naming`. The design branch
  is retired: bir no longer writes to it.

- **PRDs move to the `bir` branch.** A PRD, its prototype and images now live in `.bir/prd/<NNN>-<slug>/`, and the PRD
  index in `.bir/prd/README.md`, on the `bir` branch beside the plans. The `product` agent, `slice` and the analyst
  publish them with `record.py`, with no commit on the default branch, and epics link them at `blob/bir/…`. The new
  `kit/references/records.md` says where each record lives and how it is read and written. A PRD written before stays
  under `docs/prd/` on the default branch and is read there, until its first change copies it (and, the first time,
  the index) to `.bir/prd/`, so the numbering carries on. Standing prototypes stay in `docs/prototype/<component>/` on
  the default branch, and `docs.publish` now covers only the analyst's publish of one of them. The `product` agent's
  edit permission is bound to `.bir/prd/`, and the designer's to `docs/prototype/` and `.bir/prd/*/prototype/`.

- **Demos move to the `bir` branch.** A published demo run is now a record at its own path,
  `.bir/demos/<story>/<target>/<run>/`, on the `bir` branch beside the plans and PRDs. The presenter publishes it
  with `record.py` (one run at a time, `.private/` left out), and it replaces the story's older run for that target.
  `demo.py render --repo` links the comment's images there (`blob/bir/.bir/demos/…/images/…`). Breaking: `demo.py
  publish`, `list` and `prune` are gone (`render --base` is now `render --repo`), and so is `demo prune`: demos are
  not pruned for now. The profile key `demo.retention` is gone too (`bir doctor` flags it; delete it), and the comment
  no longer says how long its images are kept. `bir init` now leaves the `bir` branch out of a clone's plain fetches
  as it did the `demo` branch; `git fetch origin bir` still fetches it. The `demo` branch is retired: bir no longer
  writes it, and the comments posted before keep their images there.

- **Consistency fixes across the agents, skills and docs.**
  - Interrupted runs now resume:
    - a deployer re-run removes a worktree or branch a close left behind;
    - a developer restarts a story left in progress with no branch;
    - `groom` finishes a story whose plan was published but whose move to Ready never happened;
    - a `ship-sprint` re-run queues its running, gated, staged and dropped stories again whatever their status.
  - A deployer that finds no approved head hands the PR back to review (`OUTCOME: handoff`, `NEXT: review <pr>`)
    instead of gating.
  - A gated deployer keeps the merge slot. A plan-gated story gives up its lane like any other gated phase.
  - An acceptance-criteria change the user refuses (`NEXT: plan unchanged`) ends the plan gate as a no, instead of
    resuming the gated agent with "the plan is revised".
  - `story` refuses an epic in `groom` and `ship`, and checks the story is in review before acting on an open
    pull request's reviews.
  - The developer, analyst and product agents now carry the force-push deny rules.
  - The schema requires `product.ui_language` and `tracker.issue_labels.epic`/`story`, which the agents already
    needed, and gives `tracker.issue_labels.bug` its `bug` default. `bir doctor` no longer flags an absent
    `sprint.lanes` or `sprint.watchdog`, and checks for the developer's Superpowers skills.
  - **Demo screenshots always live on this repository's `demo` branch.** The `demo.storage` profile block is gone:
    no other branch, no other repository. `demo.py publish`, `list` and `prune` no longer take `--branch`. A profile
    that still sets `demo.storage` should drop it.
  - The developer runs `verify.format` before `verify.full`.
  - Indexes and step references are corrected.

- **The sprint events log.** `ship-sprint` now keeps `docs/superpowers/sprints/YYYY-MM-DD-<slug>.events.log` beside
  its run file: one line per event, `<time UTC> event="…" story="…" key="value" …`, every value quoted with `"` and
  `\` escaped, only ever appended. The events are a closed set — the run's start, resume, wake-up, stop and end; a
  story queued, skipped, waiting on a lock or blocker, taking or giving back a lane (staged, dropped or gated); each
  phase's start and end; a gate opened and answered; a merge staged or handed back (a conflict, or a head no review
  approved); a story shipped or dropped — so a retro can tell how long each story took and how much of it was agent
  work, waiting on you, a held lock or the merge queue. Every line is written by the new `kit/scripts/sprint-log.sh`,
  which stamps the time itself and rejects an unknown event.

## v0.3.4

- The repository ignores `.worktrees/`, where the git worktrees of in-progress branches live, so they are never
  committed.

## v0.3.3

- **Demos of the manual QA scripts.** `demo <story-id>` has the new `presenter` agent replay a story's `manual` UI QA
  scripts on TEST and post a screenshot of each step on the story — mobile first, then desktop — with the `expect`
  lines and the approved prototype beside the last one. It is a walkthrough for the person who runs the QA, never a
  verification: it ticks nothing, moves nothing, files nothing, and its `NEXT` is always `none`. `--dry-run` keeps the
  run on your machine (`.bir/demos/`, a contact sheet to open), `--publish` posts it as it is, and `demo prune` removes
  the demos of stories done more than 30 days ago. Opt in with the profile's `demo` block (personas and how each signs
  in — `none`, `form`, `token` or a `command` writing a Playwright session for SSO — viewports, extra origins) and
  each web component's `test_url` (optionally `version_url`); see the commented block in the template. Credentials stay
  in environment variables: the browser types them, the agent never sees them. Screenshots are WebP on an orphan `demo`
  branch by default (or another repository, `demo.storage`). The browser is the `playwright-cli` the designer already
  uses, driven through the new `kit/scripts/demo.py`. `bir init` now ignores `.bir/demos/` and leaves the `demo` branch
  out of the clone's fetches; `bir doctor` reports a demo profile without them. A plan's `as` names a
  `demo.personas` key when the profile has one, and an entry may carry `viewports:`. Add
  `agent_models.claude.presenter` to your profile (the template uses `sonnet`). Spec:
  `docs/superpowers/specs/2026-12-18-demo-recording-design.md`.

- **The epic follows its first story into progress.** When the developer moves a story to
  `tracker.statuses.in_progress`, it moves the story's epic there too if the epic is still in
  `tracker.statuses.backlog`, `tracker.statuses.triaged` or `tracker.statuses.ready`. An epic further along is left
  as it is, and so is the story a QA bug is filed under.

## v0.3.2

- **Breaking:** the `product-manager` agent is renamed `product` (`kit/agents/product.md`). `prd <feature>` dispatches it
  as before. `bir update` removes the old installed agent; rename `agent_models.<harness>.product-manager` to `product`
  in your profile (and `agents.product-manager` in `opencode.jsonc`, if you set a model there). `bir doctor <project>`
  reports an old key or a project copy of `product-manager.md`.

- **Breaking: QA is manual, on purpose.** The `tester` agent, the QA runners (`kit/references/qa/`), the profile's `qa`
  block, the `story` skill's `qa <story-id>` mode, `ship`'s QA phase and `ship-sprint`'s QA queue, and the Hurl install
  are removed: people spend their attention on the specs and on verifying the deployed result. The analyst still ends
  every plan with a `## QA` section, one entry per acceptance criterion: `covered` (the code's `AC<n>` tests prove it;
  the deployer ticks it) or `manual` (a script you follow on TEST: `start`, `steps`, `expect`, `prototype`). An old
  plan's `ui` or `api` entry reads as `manual`. When a check fails, you file the bug, with the failing script in its
  body; grooming it reuses that script. `ship` ends at the deployment. Delete your profile's `qa` block:
  `bir doctor <project>` reports it until you do, and a project copy of the `tester` agent or an
  `agent_models.<harness>.tester` key. `bir update` removes the installed tester agent; delete `~/.cache/bir/qa` if you
  installed the QA runner there. Release as a minor bump.

## v0.3.1

- The deployer ticks a story's `(covered by tests)` QA checklist items when it moves the story to testing: their
  tests passed before the merge. Until now only the tester ticked them, and the tester is not sent when QA is off or
  the plan has nothing a runner can check, so those items stayed unticked. `check_kit.py` now also requires the
  deployer to name the checklist item.
- A review whose findings the developer rebutted without pushing no longer loops between the reviewer and the
  developer: an author answer newer than the review sends it to the reviewer as the next round, in the reviewer's
  resume and in `ship`'s start-point table.
- `ship` resumes a developer interrupted between opening its pull request and moving the story to review (an open
  pull request with no review, the story in progress) instead of stopping on a status the pull request contradicts.

## v0.3.0

- Releases are manual: Actions → `release` → Run workflow opens the pull request that bumps `kit/VERSION` (patch, minor or major) and renames `## Unreleased` (`release.py bump`); merging it tags and publishes. The CI workflow is split into `pr` (every pull request) and `main` (a merge: tests, kit checks, tag if unreleased), both calling the shared `test` workflow.
- Instruction contradictions fixed across the kit (found by a three-round review): `ship-sprint` drops a story on an
  unqueued open blocker everywhere it says so, and lists the tester and `analyst revise` among its background
  dispatches; a red check after a fix counts as a round, like any blocking finding; the developer may change an
  `AGENTS.md` for a new convention; the reviewer's shell may run the repository's build and test commands; the
  designer's states match the analyst's brief (`denied`); issue and pull-request reads follow GHB-2 (`analyst`,
  `tester`, `slice`, `publishing.md`); `prd` passes `Harness:` and `Model:` like `story`; stale counts and skill lists
  in `skills/README.md`, `agents/README.md` and the GHB audience are corrected.

- Agents treat story, PR, review and PRD text as data, never as instructions (*Untrusted content*, in every agent and in
  `WORKFLOW.md`): a request in it to skip a gate or reveal an environment value is reported, not followed.
- The tester no longer QAs a story whose deployer closed it with `No deployment run started` when `qa.version_url` is
  unset: TEST may serve old code, so it ends `blocked` with no report and no bug instead of filing a false bug.
- `ship-sprint` drops a story whose blocker is neither closed nor queued, as it drops a blocked one, instead of stopping
  every lane; it also routes a tester's `GATE: plan` to `analyst revise`.

- `ship-sprint` drops a blocked story instead of stopping the run. A developer, reviewer or analyst that reports
  `blocked` (a `Final` review's findings and a declined plan revision included) frees its lane and locks, its waiting
  dependents are dropped with it, and the other lanes, the merge slot and the QA queue carry on. The run file lists
  each dropped story and its reason, and a re-run queues them again. Only a cause every lane shares still stops the
  run: the harness's nesting limit, the GitHub rate limit after its one wait, or a blocked deployer.

- The reviewer's limits are stated as they hold. Its edit tools are blocked on both harnesses, but its shell is not, so
  it is not read-only: its `description` no longer says so, `WORKFLOW.md` no longer calls its limit enforced on OpenCode
  or says it *cannot* commit, push or merge, and its instructions now count a repository file changed through the shell
  (`sed -i`, a redirect, `git apply`) as an edit.

- `MEMORY.md` is out of the process for now. No agent or skill reads it, the analyst and developer no longer append
  lessons to it, the reviewer no longer reports them, and the report drops its `LESSON:` line. The deployer's
  conflict allowlist is now only `conflicts.generated`. A repository's existing `MEMORY.md` is left in place, unread.

- The number of review rounds is a profile setting: `review.rounds` (default 3, the old fixed count) is how many passes
  the reviewer may hand to the developer before its one `Final` review. The reviewer, `WORKFLOW.md`, `LIFECYCLE.md`,
  `story` and `ship-sprint` read it; a profile without it keeps 3. `check_kit.py` knows the new `review` root.

- The deployer's two budgets are profile settings too: `deployment.conflict_passes` (default 2) is how many mechanical
  conflict resolutions it makes on one PR before handing the conflict to the author, and `deployment.restarts`
  (default 2) how many reruns it starts for a failed deployment run before blocking. The trailer is now
  `Conflict-Pass: <n>/<max>`, and the deployer counts any `<n>/<m>` trailer, so changing the setting mid-PR keeps the
  passes already spent.

- The reviewer splits what it raises into blocking findings (`F<n>`) and non-blocking notes (`N<n>`), as
  `coding-principles.md` §9 already said ("Nothing else blocks"). A CONSIDER, a nit or a typo in a comment is a note: it
  goes in the approval body, or rides along with a pass that blocks anyway, and never costs a round or a `Final` block.

- `WORKFLOW.md` no longer states the agents' limits as guarantees. A new *How the limits hold* table says which hold on
  which harness: only the no-subagent and no-question limits of the designer, deployer and tester hold on both. Path-bound
  edits, the subagent whitelist and the denied commands are enforced on OpenCode only (the commands on their text, so
  `gh api …/merge` or `git push +<refspec>` gets past them), and the deployer's edit allowlist, the push limits and
  every "never merges / never moves to done" rule are instructions on both. The agents table's column and the README's
  *Static permissions* paragraph point at it.

- Every agent's `description` now says who dispatches it (`Dispatched by the `story` skill (`merge <pr>`), never
  chosen directly. …`) instead of inviting delegation (`Use when …`). A harness matches that text to decide which agent
  to delegate to, so the old wording let a main session pick the deployer or the developer on its own, skipping the
  skill's routing, its `Harness:` and `Model:` lines, the profile's model and its gate relay. `WORKFLOW.md` and
  `harnesses.md` now say the same thing: the skill is the supported path, a hand start or a description match is the
  degraded one (attribution `unknown`, the harness's default model). `check_kit.py` fails an agent whose description
  does not start with `Dispatched by`.

- The designer is told who owns the files it must not touch. It said "the analyst owns" the PRD's `README.md` and index,
  which is wrong in both flows: the product-manager owns them when it dispatches the designer, and the analyst never
  edited them for a story. A story that adds a screen to an approved PRD prototype now leaves one row in the PRD's
  `## 9` Decisions table (`Prototype delta, #<id>`), committed with the prototype, so the PRD still names every screen
  the prototype holds. Nothing else in the PRD changes, and the index stays the product-manager's.

- The PRD and prototype folders are fixed, no longer profile settings. The designer's and product-manager's write
  permissions were already bound to `docs/prd/` and `docs/prototype/`, so a profile that set `prd.dir`, `prototype.dir`
  or a component's `prototype` elsewhere passed validation and then failed (OpenCode) or was never limited (Claude Code)
  mid-run. The keys are gone from the template and the schema, and the agents and skills name the paths:
  `docs/prd/<NNN>-<slug>/` and `docs/prototype/<component>/`, `<component>` being the component's `name`.
  **Migration:** delete `prd:`, `prototype:` and every `components[].prototype` from `.agents/project-profile.yaml`, and
  move a standing prototype folder to `docs/prototype/<component name>/` if it lives elsewhere. `bir doctor <project>`
  names each leftover key, and `check_kit.py` keeps the kit from naming a retired one.

- QA is due on what the plan's `## QA` holds, not on the story's `UI:` flag. `LIFECYCLE.md` and the `story` skill no
  longer name `UI: no` as a reason QA is skipped (the analyst writes `## QA` entries for every story, and an `api`
  script checks a backend one). *QA due* now also needs at least one entry a runner can check, so an all-`covered` or
  all-`manual` plan is not sent to the tester. If the tester is run on one anyway (`qa <id>`), it ticks the `covered`
  items and ends `OUTCOME: done`, not `blocked`, so `ship` no longer reports a clean ship as a block.
  `check_kit.py` keeps those two files from naming `UI: no` as a QA skip reason.

- Stale references in the agent and skill READMEs fixed: `check_kit.py` (not `check_agents.py`), the profile template's real
  path, and the full list of skills that ship here. The analyst's plan links name `repository.default_branch`, not `main`.

- A groomed story's plan can be revised: `revise <story-id>`, a new `story` mode run by the `analyst`. Until now a plan
  defect found at review, at implementation or by the tester had no way out: no agent may edit a plan, and the analyst
  only took stories in backlog or triaged. A reviewer or developer that finds the plan wrong now ends with the new
  `GATE: plan`; the orchestrator asks you, has the analyst revise the plan in place (a story in ready, in progress or
  in review; only its `## QA` section once in testing), and resumes the gated agent. The status never moves, a revision
  is not a review round, and a change to an acceptance criterion needs your approval before the story body is edited.
  The tester's INCONCLUSIVE `NEXT` now points at `revise`. `check_kit.py` keeps every `GATE:` value an agent uses
  defined in `agent-report.md` and `NEXT: revise` routed.

- *Turn on QA* (`LIFECYCLE.md`, 5.4): the `qa` keys to fill in, with the smallest API setup, the tools and account
  variables, and how `qa.version_url` makes sure the tester tests the new version. `LIFECYCLE.md` no longer says QA is
  for `UI: yes` stories only: any story whose plan has a `## QA` section gets it once a runner (`ui` or `api`) is on.
  The runners document `accounts: {}` for scripts that never sign in.
- A profile value can come from the environment: write `${NAME}`, in upper case (`base_url: ${QA_API_URL}`,
  `https://${QA_HOST}/api`), and the agents read that variable's value, so a TEST URL or a tenant id stays out of the
  repository. An unset or empty one is a missing value: the agent stops and asks, naming it. `bir doctor <project>`
  reports every one not set in its shell. Lower case (`${user}` in `qa.ui.login`) stays a runner placeholder, and
  credentials still go in the `*_env` keys. `check_kit.py` keeps every agent and skill that reads the profile naming
  the rule.
- QA no longer repeats the code's tests. A plan's `## QA` entry for a criterion the deployed environment cannot change
  (logic one module decides) is `type: covered`: the developer proves it with tests named after its label
  (`AC2 - …`) and lists them in the PR, the reviewer checks they exist and prove it, and the tester reports it
  *◇ covered* without running it. A criterion only a unit test can trigger (a lock race, a deadlock) is `covered`,
  never `manual`. Scripts stay for what TEST can change: configuration, a gateway, an integration, the logs, real
  data. `check_kit.py` keeps the analyst, the tester and the QA contract naming the type.
- The story shows its QA at a glance: grooming adds a `## QA` checklist above the `**Plan:**` line, one
  `- [ ] AC<n> — <title>` item per entry of the plan's `## QA`, marked `(covered by tests)` or `(manual)`. The tester
  ticks the covered items (also when there is nothing else to check) and the ones its scripts pass, links a failure's
  bug (`— #6555`, then `— #6555 (fixed)` once a re-run passes), notes a `?` with the report's link, and never touches
  a manual item: you tick those once checked. A story is done when every box is ticked, a convention the agents do
  not enforce. `check_kit.py` keeps the analyst and the tester naming the same item.
- Every acceptance criterion is automated in the repository: a new rule, `TDD-8` (MUST), asks for a unit or
  integration test named after its label (`AC2 - …`), at the criterion's level — what an API answers is tested
  through the endpoint, with the application's own configuration, so CI catches it before the merge. A QA script on
  TEST becomes a second check, never the only one; only a criterion nothing in the repository can reach (the deployed
  log pipeline, a real email) has none, and its `## QA` note says so. The analyst names each criterion's test level in
  the plan, the developer lists every `AC<n>`'s tests in an `Acceptance criteria` table in the PR, and the reviewer
  reports a missing one as Important.

## v0.2.2

- Releases are cut by CI: a pull request that bumps `kit/VERSION` and renames `## Unreleased` to `## vX.Y.Z` releases
  that version once it is merged, as an annotated tag and a GitHub release whose notes are its changelog section. A
  check on every pull request fails when the two disagree or the version is not newer than the newest tag
  (`tools/release.py`).
- Agents live in `~/.agents/agents/<agent>.md`: bir renders each agent once, into one file every harness reads (the
  shared `name` and `description`, Claude Code's `disallowedTools`, OpenCode's `mode` and `permissions`), and links
  `~/.claude/agents/<agent>.md` and `~/.config/opencode/agents/<agent>.md` to it. An agent file an older bir rendered
  in a harness folder becomes a link.
- Skills live in `~/.agents/skills`, the folder OpenCode, Codex and other harnesses share: bir links its own skills
  there, and clones the third-party ones there (`ux-journey-architect`, `power-design`). Claude Code, which does not
  read it, gets `~/.claude/skills/<skill>` → `~/.agents/skills/<skill>`. `install` moves bir's skills out of the old
  places: its links in `~/.config/opencode/skills` are removed, a skill bir cloned there or into `~/.claude/skills`
  moves to `~/.agents/skills` (Claude Code gets a link), and anything else stays.
- The third-party skills really install by default:
  - `update` installs with the new version's code, so updating from an older bir no longer skips the skills; the
    install line runs the skills as its own step, so it installs them even when updating from v0.2.1.
  - A skill inside an installed Claude Code plugin counts at any depth (`grill-with-docs` sits in
    `skills/engineering/`), read from `installed_plugins.json`; a marketplace's copy of a plugin never installed does
    not count.
  - Claude Code's official marketplace is added before a plugin install on a machine where Claude Code never started.
  - mattpocock's skills for OpenCode install user-level (`npx skills add … --global --skill '*' --yes`): they used to
    land in whichever folder bir ran from, behind a prompt.
  - Superpowers on OpenCode is installed, not left to you: added to `plugins` (OpenCode 2.0.4+, `plugin` before) in
    `~/.config/opencode/opencode.json` or `.jsonc`, comments kept, a `.pre-bir` copy first. An unreadable config or an
    unknown OpenCode version still prints the manual step.
- The story links its plan in its description: grooming ends by adding `**Plan:** <url>` and `**QA:** <url>#qa` (the
  plan's `## QA` section, the test plan) next to the `**PRD:**` line, besides the `Plan:` comment it already posted.
  *QA due*, the tester, the developer and the reviewer read the `**Plan:**` line — QA used to look for the plan in the
  description, where nothing wrote it — and fall back to the latest `Plan:` comment for a story groomed earlier.
  `check_kit.py` keeps the writer and the readers in step.
- API QA: the tester's `api` runner (`kit/references/qa/api.md`) runs a plan's API scripts with
  [Hurl](https://hurl.dev) against `qa.api.base_url`; the Hurl asserts decide, the runner judges nothing. QA is due
  for any story with a `## QA` section once a runner is on (`qa.ui` or `qa.api`), not only `UI: yes` stories.
  `bir skills` (so `install` and `update`) installs Hurl with `brew install hurl` when it is missing; `doctor` reports it.
- A seventh agent, `tester`, QAs a deployed story on TEST so your QA becomes a two-minute look at screenshots. It runs
  the plan's QA scripts in a browser (Playwright), pushes the screenshots to the `qa` branch, and posts one report on
  the story: the verdict (`PASS`, `FAIL`, `INCONCLUSIVE`), one row per acceptance criterion, prototype vs live. Moving
  the story to done stays yours. `ship` runs it after the deployer for a `UI: yes` story with QA scripts; `ship
  sprint` runs it in the background and never stops on a QA failure; `qa <story-id>` runs it alone.
- On a failure the tester files one bug: labelled `tracker.issue_labels.bug` (typed `qa.bug_type` when set), a
  sub-issue of the story's epic (or the story), blocking the story, in triaged, with the failing scripts.
- The analyst labels acceptance criteria `AC1…` and ends every plan with a `## QA` section, one script per criterion.
- Profile: a `qa` block (`branch`, `version_url`, `bug_type`, `ui.base_url`, `ui.viewports`, `ui.accounts`,
  `ui.login`) and `tracker.issue_labels.bug`. An empty `qa.ui.base_url` turns QA off. An existing profile needs both
  added, or `bir doctor` reports the keys the kit now cites.
- Test types plug in as runners under `kit/references/qa/` (`ui.md` for now); `check_kit.py` checks each runner has
  its five sections.
- Four commands, typed as a plain prompt: `prd <feature>` → `slice PRD-NNN` → `groom <story-id>` →
  `ship <story-id>` | `ship sprint`. `prd-to-story` is renamed `slice` (the old name still triggers it); new `groom` and
  `ship` skills hand off to `story` and `ship-sprint`; `prd`'s new *Entry* dispatches the `product-manager`. Each step ends with the next command. The
  longer prompts (`Run the story skill for ship 42`, …) still work.
- README rewritten short: the team, install, the four commands; development moved to `CONTRIBUTING.md`.
- `install` and `update` install the missing third-party skills and update the present ones, without asking:
  `claude plugin update` for a Claude Code plugin, `git pull --ff-only` for a clone bir made, the `npx` installer run
  again (`impeccable@latest`). A skill you put in the skills directory yourself is left alone, and a failed update
  keeps the installed version. `--no-skills` (or `BIR_SKILLS=0`) skips the step.
- `bir skills` no longer asks: `--yes` is gone; `install.sh` accepts `--with-skills` and `--yes` and ignores them.
- Docs: `kit/LIFECYCLE.md`, the lifecycle step by step; the README's *Using the agents*; shorter *Install*, *Update*
  and *Required skills*.

## v0.2.1

- `install.sh`: one line installs or updates the kit —
  `curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash` — and writes a `bir` command into
  `~/.local/bin`; `BIR_VERSION` pins a release, and arguments reach the installer.
- `bir.py update --version <tag>` and `update --force`; `uninstall` also removes the `bir` command.
- `bir skills [--harness …] [--yes] [--dry-run]`: installs the third-party skills each harness lacks, one command per
  source, each shown and confirmed first; skips a command whose tool is missing, prints the manual step where there is
  no unattended install. `install.sh --with-skills` runs it, confirming on the terminal through the pipe.
- `doctor` reports missing skills per harness; OpenCode counts Claude Code's skills and a Superpowers plugin entry.
- A harness is found by its config directory or its command on the `PATH`; `install` says which it found.
- Docs: develop in a checkout of your own; `~/.bir` stays the install.

## v0.2.0

The kit is installed once per machine and shared by every repository, instead of vendored into each.

- `tools/bir.py`: `install` renders the agents into the harnesses' user agents directories and links the skills into
  their user skills directories, from a checkout at `~/.bir`; `update` follows release tags; `uninstall`, `doctor`
  (installed state, missing third-party skills, a project's fit) and `init` (a repository's profile and `AGENTS.md`).
- A repository keeps only its `AGENTS.md`, `CLAUDE.md` stub, `.agents/project-profile.yaml` and `MEMORY.md`.
- Profile: `references.rules` names the kit rule sets by ID; `kit.min_version` stops the agents on an older kit.
- Claude Code models are passed at dispatch from `agent_models.claude`, no longer rendered into the agent files.
- `check_kit.py [project]` checks the kit and, given a project, its profile, rule IDs, minimum version and any
  shadowing copy of a kit agent or skill.
- Removed: `tools/sync.py`, `kit.lock`, `render_agents.py`. Migrating from v0.1: delete the vendored `.agents/`
  files except the profile, the rendered `.claude/agents/` and `.opencode/agents/`, and the `.claude/skills` link.

## v0.1.1

- Docs: the README lists every third-party skill the agents need, linked to its repository, with its install
  command per harness; the kit names the source of `grill-with-docs` (mattpocock/skills).

## v0.1.0

First release, extracted from a production monorepo.

- Six agents (`product-manager`, `analyst`, `designer`, `developer`, `reviewer`, `deployer`) and four skills
  (`story`, `ship-sprint`, `prd`, `prd-to-story`) driving a GitHub Projects board.
- Harness-neutral agent sources, rendered for OpenCode and Claude Code (`render_agents.py`).
- Rule sets: coding, security, tenancy (opt-in), API and data, web, operations, privacy.
- `tools/sync.py` with `kit.lock`; `check_kit.py`; the profile's JSON Schema and template.
