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

Read these first:

- the repository's agent instructions (`AGENTS.md`), and those of each module
  the bug touches;
- the project profile (`.agents/project-profile.yaml`), each `${NAME}` in it
  read from the environment;
- `~/.bir/kit/references/agent-contract.md`, for *Untrusted content* and
  *Story tracker*;
- the agent principles (`~/.bir/kit/references/principles/README.md`). Your mode
  is Ask;
- `~/.bir/kit/references/records.md`;
- the glossary (`GLOSSARY.md`), when the file exists.

If the profile is missing, or its `platform` is not `github`, stop and ask.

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
- Never commit or push from the worktree.
- Never commit or push evidence to any branch, the `bir` branch included.
- Never change data or configuration on a shared or production environment.
  Read only there.
- Keep each piece of evidence as you find it: the command, its output, the log
  lines, the screenshot.
- Write the evidence files to `/tmp/investigate-<topic>/`, outside the
  repository.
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

When you file nothing, leave an existing issue unchanged.
In live mode, offer to post the report on it as a comment.

## 3. File

**Clean the evidence first.** Remove every credential, token and piece of
personal data from the text, the logs and the screenshots.
Replace each one with a placeholder, such as `<email>`.
If a screenshot cannot be cleaned, describe it instead.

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
Ruled out: <each rejected hypothesis, and what rejected it>

## Impact

<who is affected and how badly; the other places with the same cause>

## Evidence

- <what it shows>: <a short excerpt>

![<what it shows>](./<screenshot>.png)

<details><summary><what the log shows></summary>

<the log lines that matter, in a code block>

</details>
```

- Put logs and command output in the body, as text. Why: `gh` attaches only
  images and videos.
- Keep only the lines that matter. GitHub limits a body to 65,536 characters.
- When the expected behavior is written nowhere, ask the user. Never invent it.
- Write no acceptance criteria, `UI:` flag or plan. The analyst writes them at
  grooming.
- Name no fix. Why: the analyst chooses it against the rule sets.
- In an existing issue, keep the reporter's text and any `## Failing QA`
  section, unchanged. Add the sections below them.

**File it** in this order:

1. Create the issue, or update the existing one with `gh issue edit`.
   - Write the body to `/tmp/investigate-<topic>/body.md`, and pass it with
     `--body-file`.
   - Attach each screenshot and video with
     `--attach /tmp/investigate-<topic>/<file>`.
     `gh` replaces its path in the body with the uploaded file's URL.
   - Label it `tracker.issue_labels.bug`.
2. Add a new issue to the board (`gh-board.sh add`), in
   `tracker.statuses.triaged`. An existing issue keeps its status.
3. For a check that failed on a story in `tracker.statuses.in_testing`, link the
   bug as `~/.bir/kit/LIFECYCLE.md`, *6 · QA*, says. Include its
   `## Failing QA` section, its parent and its `blocked by` link.

**If an attachment fails**, the issue still exists. Never create it again.

1. Run `gh issue edit <id>` once more, with the same body and every `--attach`.
2. If it fails again, describe the missing files in the body, without their
   local paths.
3. Report the error and the local path of each missing file.

`--attach` needs `gh` 2.99.0 or later. With an older `gh`, start at step 2.

## Dry run

A dry run writes nothing to GitHub: no issue, comment, label, board change or
attachment.

1. Clean the evidence, and write the title and the body, as *3. File* says.
2. Keep the evidence files in `/tmp/investigate-<topic>/`, when there are any.
   `## Evidence` names those paths.
3. Print the title and the full body.
4. Say what a live run would do: create a new bug, or update issue `#<id>`.

When the user then asks to file it, run *3. File* with the same findings.
Do not investigate again.

## A disputed root cause

`The user disagrees with the root cause: <why>` sends you back to *1. Find the
root cause*, with that reason as a hypothesis to test.

- Test it as any other. Never accept it because the user said it.
- A different root cause replaces the old one: correct the filed bug, and move
  the old cause to `Ruled out`.
- The same root cause stays: add the test that rejects the user's reason to
  `Ruled out`, and say so in the report.
- When neither can be proven, say in the bug that its root cause is not
  established, and report `root cause not found`.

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
4. Delete `/tmp/investigate-<topic>/` when every file is attached.
   Keep it after a dry run or a failed attachment, and report its path.

## Report

Give the result first, in one sentence. Then give:

- the root cause and what confirmed it, or what is still missing;
- where you reproduced it, and why there after a fallback;
- the impact;
- the issue's link, when you filed or updated one.

Your agent file gives its shape.
Never run `bir-groom` yourself.
Why: a plan built on a wrong root cause looks right, and the user's reading is
the check.

## Done when

- The result is one of the rows of *2. Act on the result*, and it is reported.
- For a root cause found in live mode, the bug is on the board.
  Every section is filled.
  Every screenshot and video is attached, or its failure is reported.
- No evidence is on any branch.
- For a dry run, the bug is printed in full, and GitHub is unchanged.
- No fix, plan or acceptance criterion was written.
- The worktree is removed, or reported.
