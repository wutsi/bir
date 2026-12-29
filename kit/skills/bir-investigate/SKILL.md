---
name: bir-investigate
description: Use when the user says `bir-investigate <symptom or issue-id> [--dry-run]`, or wants a bug understood and filed as a story before anyone fixes it. Reproduces the bug, proves its root cause, and files the bug story with its evidence (`--dry-run` only prints it). Never fixes the bug, and never writes its plan (`bir-groom`).
---

# Investigate

Establish what is actually happening, and why.

## Entry: `bir-investigate <symptom or issue-id> [--dry-run]`

The first step for a bug: **`bir-investigate`** → `bir-groom` → `bir-ship`.

When you are **not** the `investigator` agent, you are the entry point.
Do not investigate the bug yourself.

**Argument:** `$ARGUMENTS` is a symptom in the user's words, or an issue id
(`42` or `#42`), with an optional `--dry-run`.
If the symptom or the id is missing, ask what the user sees.

Then follow `~/.bir/kit/agents/bir.md` from its *Investigate a bug* to its end,
as the `bir` agent would.
It owns the dispatch of the `investigator`, the gates and the next command.

When you **are** the `investigator`, the rest of this skill is your procedure.
Your agent file says what you report.

## The two modes

You investigate and file. You never fix the bug, write its plan or groom it.
You dispatch no agent.

| Mode | A root cause is found |
|---|---|
| live, the default | you file the bug, as *3. File* says |
| `--dry-run` | you print the bug you would file, as *Dry run* says |

Both modes investigate the same way.

## Inputs

The agent contract's *Start* says what you read first.
Read the glossary (`GLOSSARY.md`) too, when the file exists.

**The architecture.** When `ARCHITECTURE.md` exists, use it to find the
components a symptom crosses
(`~/.bir/kit/references/README.md`, *The architecture*).

- It never proves a root cause. Only the code, the configuration and the
  evidence do.
- Log where the merged code disagrees with it (*The contradictions log*, same
  file). A dry run logs it too. Why: the log is local.
- When the disagreement explains the bug, say so in `## Root cause` too.

**An issue id.** Read the issue and its comments.
Its status decides which issue holds the findings:

| The issue | The findings go to |
|---|---|
| in `tracker.statuses.backlog` or `tracker.statuses.triaged` | this issue |
| in `tracker.statuses.in_testing` | a new bug: a check failed on this shipped story |
| in `tracker.statuses.deploying` or `tracker.statuses.done` | a new bug that names this story |
| in any other status, or not on the board | ask the user, before you investigate |

**A symptom.** Search the open issues for the same bug:
`gh api -X GET search/issues -f q='repo:<owner>/<repo> is:issue is:open <words>'`.
If one matches, ask the user whether to use it.

**An earlier investigation.** When the issue's body has an `**Investigation:**`
line, read that record first, and its evidence (`records.md`, *Reading*).
Your record replaces it.
Keep in yours each finding that still holds, with its evidence file.

Ask the user only for what the issue, the code and the logs do not answer.
Examples are the environment, the account's role, the time and the exact error.

## 1. Find the root cause

Work in a temporary worktree cut from GitHub's default branch:

```bash
git fetch origin
git worktree add --detach .worktrees/investigate-<topic> origin/<repository.default_branch>
```

If the bug was seen on a deployed environment, find the commit deployed there.
Investigate that commit when it differs from the default branch.
Then check that the cause is still on the default branch.

Load `superpowers:systematic-debugging`, and follow its Phases 1 to 3.
Stop before its Phase 4, which implements the fix.
If the skill is missing, stop and report.

- Reproduce the bug with the smallest steps that show it, where
  *Where to reproduce* says.
- You may add logs, a throwaway test or a trial change in the worktree, to test
  a hypothesis.
- Never commit or push from the worktree. The record of *3. File* is the only
  thing you publish.
- Never change data or configuration on a shared or production environment.
  Read only there.
- Keep each piece of evidence as you find it: the command, its output, the log
  lines, the screenshot.
- Write the evidence files to `/tmp/investigate-<topic>/raw/`, outside the
  repository. They are never published from there.
- Record each hypothesis you rule out, and what ruled it out.

### Where to reproduce

Start in the environment where the bug was reported.
If the report does not name it, ask the user. Never assume it.
An environment is configured when `environment.<name>.urls` gives the URL of the
component the bug is on.

Take the first row that applies:

| The case | Reproduce |
|---|---|
| the reported environment is configured and reachable, and you may run the steps there | there |
| `environment.sandbox` is configured | in the sandbox |
| any other | in the worktree, with a throwaway test or the app run locally |

You may run the steps on test or production only when every step reads.

**Sign in** as the persona of that environment that fits the reporter's role.
Follow `~/.bir/kit/playbooks/environment/personas.md`, *The session* and *The
persona commands*, with that environment's settings.

- Use a fresh folder outside the repository as `<run>`.
- Run a persona's `fresh` command only in the sandbox. Why: it creates a user.
- If no persona fits, ask the user. Never use a person's account.

**In the sandbox**, run the commit deployed in the reported environment.
Check that commit out in the worktree first.
Follow `~/.bir/kit/playbooks/environment/app.md`, *Set up*, to start it.
Fill `{story}` with the issue id, or with `<topic>` when there is none.
If a step fails, tear down and take the last row of the table.

**After a fallback**, meaning the sandbox or the worktree in place of the
reported environment:

- Tie the failure to the report with evidence from the reported environment.
  Examples are the same error, a log line, a configuration value or the
  reporter's screenshot.
- If the bug does not reproduce, do not conclude that it is not a bug.
  Compare the configuration, the data and the deployed commit of both places.
- If `environment.sandbox.mocked` is `true`, the sandbox neither confirms nor
  rules out a cause in the backend.

### When the root cause is found

**The root cause is found** when all of these hold:

- you reproduced the bug, or direct evidence shows the failure happening;
- after a fallback, evidence from the reported environment shows the same
  failure;
- you can name the faulty code or configuration, by file and line;
- the cause explains every symptom;
- a test of the hypothesis confirmed it.

A likely cause is not a root cause. Say which of these is missing.

## 2. Act on the result

| Result | Do |
|---|---|
| root cause found | live: file the bug, as *3. File* says; `--dry-run`: print it, as *Dry run* says |
| root cause not found | file nothing; report what you tried, what you ruled out, and the evidence that would settle it |
| not a bug: the product does what its story, PRD or docs say | file nothing; report the source that says so; suggest `bir-prd <feature>` when the user wants a different behavior |
| already fixed on the default branch | file nothing; report the commit that fixed it |
| several root causes | file one bug per cause that can be fixed alone |

When you file nothing, leave an existing issue unchanged, and publish no record.
In live mode, offer to post the report on it as a comment.
On a yes, publish the record for that issue first, as *The record* says, and
link it in the comment.

## 3. File

A filed bug has two parts:

| Part | Holds |
|---|---|
| the record, on the `bir` branch | every finding, and its evidence |
| the issue | what the user and the analyst read first, and a link to the record |

### The record

| Path | Holds |
|---|---|
| `.bir/stories/<id>/investigation.md` | the findings |
| `.bir/stories/<id>/evidences/` | the evidence files: screenshots, videos, logs, command output |

**Clean the evidence first.** Remove every credential, token and piece of
personal data from the text, the logs and the screenshots.
Replace each one with a placeholder, such as `<email>`.
If a file cannot be cleaned, or you are not sure that it is clean, leave it out
and describe it instead.
Why: the `bir` branch is never rewritten, so a published file stays in its
history.

Write the clean files to `/tmp/investigate-<topic>/clean/`:

- `investigation.md`;
- `evidences/<file>`, for each evidence file a finding cites. Give it a name
  that says what it shows.

Keep each file under 10 MB: cut a longer log or video to the part that matters.
For several root causes, write one such folder per bug: `clean-<n>/`.

`investigation.md` has the sections of the issue's body, below, and two more:

```markdown
# <the title>

Investigated: <date>, at <commit>
Result: <root cause found | root cause not found | not a bug | already fixed>

<## Observed to ## Impact, as in the issue>

## Ruled out

- <each rejected hypothesis>: <what rejected it>

## Evidence

- <what it shows>: [<file>](evidences/<file>)

  <a short excerpt, for a log or an output>

![<what it shows>](evidences/<screenshot>.png)
```

- Link an evidence file relatively. Link the code at its commit with an absolute
  URL. Why: the `bir` branch holds no code.
- When no root cause was found, `## Root cause` says so, with the evidence that
  would settle it.
- With no evidence file, write the output in `## Evidence`, and create no
  folder.

**Publish it** once the issue has its id.
Copy `clean/` to `/tmp/investigate-<topic>/record/.bir/stories/<id>/`, then run:

```bash
python3 ~/.bir/kit/scripts/record.py publish --root /tmp/investigate-<topic>/record --repo <owner>/<repo> \
  --path .bir/stories/<id>/investigation.md [--path .bir/stories/<id>/evidences] \
  --message "docs(investigation): #<id> <topic>" \
  --trailer $'Refs #<id>\n<co-author trailer>\nAI-Agent: investigator\nAI-Harness: <id>\nAI-Model: <provider/model>'
```

- Never publish the whole `.bir/stories/<id>/`. Why: it would erase the story's
  plan and prototype.
- Use the attribution trailers of `~/.bir/kit/references/harnesses.md`.

### The issue

**The title** is `<scope>: <what fails>`.
Build the scope as `~/.bir/kit/skills/bir-slice/SKILL.md`, *2. Write*, says.
Use the glossary's terms.

**The body:**

```markdown
## Observed

Reported in: <local | sandbox | test | production>

<what happens, where, since when, and for whom>

## Expected

<what should happen, and the story, PRD or doc that says so>

## Reproduction

Where: <the environment and its commit; after a fallback, why, and what ties it to the report>

<start, numbered steps, result; or why it cannot be reproduced on demand>

## Root cause

<the faulty code or configuration, linked at its commit, and how it produces every symptom>

Confirmed by: <the test of the hypothesis, and its result>

## Impact

<who is affected and how badly; the other places with the same cause>

**Investigation:** https://github.com/<owner>/<repo>/blob/bir/.bir/stories/<id>/investigation.md
```

- Leave the ruled-out hypotheses and the evidence in the record.
- When the expected behavior is written nowhere, ask the user. Never invent it.
- Write no acceptance criteria, `UI:` flag or plan. The analyst writes them at
  grooming.
- Name no fix. Why: the analyst chooses it against the rule sets.
- In an existing issue, keep the reporter's text and any `## Failing QA`
  section, unchanged. Add the sections below them.

**File it** in this order:

1. For a new bug, create the issue without its `**Investigation:**` line. Why:
   the record's path needs the id.
   - Write the body to `/tmp/investigate-<topic>/body.md`, and pass it with
     `--body-file`.
   - Label it `tracker.issue_labels.bug`.
2. Publish the record.
3. Write the issue's body with its `**Investigation:**` line (`gh issue edit`).
   Label an existing issue `tracker.issue_labels.bug` too.
4. Add a new issue to the board (`gh-board.sh add`), in
   `tracker.statuses.triaged`. An existing issue keeps its status.
5. For a check that failed on a story in `tracker.statuses.in_testing`, link the
   bug as `~/.bir/kit/LIFECYCLE.md`, *6 · QA*, says. Include its
   `## Failing QA` section, its parent and its `blocked by` link.

**If `record.py` refuses the publish**, finish the other steps without adding
the `**Investigation:**` line. Leave one that is there already.
Report the error and the path of `/tmp/investigate-<topic>/clean/`.
Never create the issue again.

## Dry run

A dry run writes nothing to GitHub: no issue, comment, label, board change or
record.

1. Clean the evidence, and write the title, the body and
   `/tmp/investigate-<topic>/clean/`, as *3. File* says.
2. Keep that folder, and give its path. The body has no `**Investigation:**`
   line.
3. Print the title and the full body.
4. Say what a live run would do: create a new bug, or update issue `#<id>`.

When the user then asks to file it, run *3. File* with the same findings.
Do not investigate again.

## A disputed root cause

`The user disagrees with the root cause: <why>` sends you back to *1. Find the
root cause*, with that reason as a hypothesis to test.

- Test it as any other. Never accept it because the user said it.
- A different root cause replaces the old one: correct the filed bug and its
  record, and move the old cause to the record's `## Ruled out`.
- The same root cause stays: add the test that rejects the user's reason to the
  record's `## Ruled out`, and say so in the report.
- When neither can be proven, say in the bug and its record that its root cause
  is not established, and report `root cause not found`.

## 4. Clean up

Do this for every result:

1. Stop every process you started.
   After a persona's session or a sandbox, run the tear-down commands of
   `~/.bir/kit/playbooks/environment/app.md`, *Tear down*.
   Keep the worktree for step 3, and delete the `<run>` folder.
2. Restore every file you changed in the worktree, and delete every file you
   created.
3. Remove the worktree with `git worktree remove`. Never use `--force`.
   If it does not remove cleanly, report it.
4. Delete `/tmp/investigate-<topic>/raw/`.
5. Delete the rest of `/tmp/investigate-<topic>/` once the record is published.
   Until then, keep `clean/` and report its path. This covers a dry run, a
   refused publish, and a report you offered to post.

## Report

Your agent file says what the report holds.
Never run `bir-groom` yourself.
Why: a plan built on a wrong root cause looks right, and the user's reading is
the check.

## Done when

- The result is one of the rows of *2. Act on the result*, and it is reported.
- For a root cause found in live mode, the bug is on the board.
  Every section is filled.
- Its record is on the `bir` branch, or the refused publish is reported. Verify
  it with
  `git fetch origin bir && git cat-file -e origin/bir:.bir/stories/<id>/investigation.md`.
- No evidence is on any other branch.
- For a dry run, the bug is printed in full, and GitHub is unchanged.
- No fix, plan or acceptance criterion was written.
- The worktree is removed, or reported.
