---
name: bir-align
description: Use when the user says `bir-align [<file>…]`, or wants `PRODUCT.md`, `GLOSSARY.md`, `DESIGN.md` or `ARCHITECTURE.md` checked against the code and brought up to date with it. Lists each line the merged code contradicts, and changes only the lines the user approves, in a pull request. Never changes the code, and never creates a missing file.
---

# Align

Bring the project documents in line with the merged code.
The code is the reference. Only the documents change.

## Entry: `bir-align [<file>…]`

When you are **not** the `product`, `designer` or `developer` agent, you are the
entry point.
Do not compare the files yourself.

**Argument:** `$ARGUMENTS` names one or more of the four files, with or without
`.md`. With none, it is all four.
If it names any other file, stop and say which four it takes.

Then follow `~/.bir/kit/agents/bir.md` from its *Align the documents* to its
end, as the `bir` agent would.
It owns the dispatch of each file's owner, the approval and the end.

When you **are** one of those three agents, the rest of this skill is your
procedure.

## Who aligns which file

| File | Its owner |
|---|---|
| `PRODUCT.md`, `GLOSSARY.md` | `product` |
| `DESIGN.md` | `designer` |
| `ARCHITECTURE.md` | `developer` |

Align only the files your dispatch prompt names, and only your own.
Skip a file that does not exist, and say so in the report. Never create one.
When none of them exists, report `OUTCOME: done`, and do nothing else.

Your mode is Ask (`~/.bir/kit/references/principles/decision.md`), whatever your
agent file says for its other work.

## 1. Start

1. Look for an open pull request of an earlier alignment of yours:
   `gh pr list --state open --json number,url,headRefName`.
   Its branch starts with `docs/align-<agent>-`.
   If there is one, end with `OUTCOME: gate`, `GATE: question`. Recommend that
   the user merges or closes it first.
2. Create a worktree on the merged code:

   ```bash
   git fetch origin
   git worktree add --detach .worktrees/align-<agent> origin/<repository.default_branch>
   ```

   Reuse an existing one only when it is clean. Then move it to the merged code
   with `git -C <worktree> switch --detach origin/<repository.default_branch>`.
   If it is dirty, stop and report.
3. Read what the other agents logged for your files, in that worktree
   (`~/.bir/kit/references/README.md`, *The contradictions log*):

   ```bash
   python3 ~/.bir/kit/scripts/contradictions.py list --status all --file <file> [<file>]
   ```

Read the files and the code in that worktree only.
Why: the user's checkout can hold work that is not merged.

## 2. Compare

**The log first.** Check each entry against the merged code yourself.

| The entry | Do |
|---|---|
| `open` or `pending`, and the merged code shows it | propose its row |
| the same, but it is one stray place (below) | list it under *Stray code*, with no row |
| `pending`, the merged code does not show it, and one of its `stories` is still open | leave the entry: its story is not merged |
| `pending`, the merged code does not show it, and all its `stories` are closed | close it |
| `open`, and the merged code does not show it | close it |
| `kept`, and the file no longer has its `says` text, or now has its `missing` item | close it |
| any other `kept` | propose no row for it, and count it. When the user asks for the kept rows, propose them again |

Then compare the whole file, since the log holds only what an agent came across.
Take the file one statement at a time.
Look for the code that proves it or contradicts it.

| The statement | Do |
|---|---|
| the code proves it | nothing |
| the code contradicts it | propose a `change`, or a `remove` when nothing is left to say |
| the code cannot prove it | leave it, and count it as not checkable |
| it says that it is planned, or not built yet | leave it, unless the code now has it |

Then look for what the file lacks. Propose an `add` only for an item of the
file's own kind that the table below names.

| File | Compare with | Propose an `add` for |
|---|---|---|
| `PRODUCT.md` | the pages, endpoints, roles and limits the product has | a capability or a kind of user as large as those the file lists |
| `GLOSSARY.md` | the types, tables, endpoints, events, fields and UI text | a term the log says is missing, once the code uses it; a domain concept that has its own type or table, and that a user sees |
| `DESIGN.md` | the production stylesheets, tokens, templates and components | a token or a component used in more than one screen |
| `ARCHITECTURE.md` | the modules, their imports and calls, the build files and the configuration | a component, a dependency or an external system of the kind the file lists |

**What never counts:**

- In `PRODUCT.md`, the users' needs, the problems and the goals are not
  checkable. Never change them.
- In `GLOSSARY.md`, propose the word the code uses only when the code never uses
  the glossary's term. Otherwise the code drifts, and the entry stays.
- A prototype, a plan, a PRD, a test or a comment is not evidence. Only the
  production code and its configuration are.
- The words of a logged term are the exception: the user already settled them.
  Take them from the `## Glossary` section of a story in the entry's `stories`,
  or from §10 of its PRD (`~/.bir/kit/references/records.md`).
- Code behind a flag that is off is not live. Treat it as planned.

**One stray place is not the rule.**
When one place contradicts a statement that the rest of the code follows, keep
the statement.
List that place under *Stray code* in the report.

**A likely defect.**
The code can be what is wrong.
Keep the row when you think so, recommend `keep`, and say why.
Why: an alignment would write the defect down as intended.

**Evidence** (`~/.bir/kit/references/principles/evidence.md`).
Each row cites the code by `path:line`. Open that line before you cite it.
For a `remove`, name what you searched for and where.
A row with no evidence is not proposed.

Write the new text in the file's own style and language.
Change the statement that is wrong, and keep the rest of its paragraph.
Never describe one feature's behaviour in detail, and never write a history of
the changes.

## 3. The approval

When a file has a row to propose, end with `OUTCOME: gate`, `GATE: approval`.
Write nothing before the answer.

`NOTES` holds, for each file:

```text
<file>: <n> to decide, <n> not checkable, <n> kept earlier

<file> #<n> · <change | add | remove> · recommended: <apply | keep>
  Line:  <line number, or the section an `add` goes in>
  Now:   <the current text, word for word, or ->
  New:   <the new text, or ->
  Code:  <path:line>[, <path:line>]: <what it shows>
  Why keep: <only when you recommend `keep`>

Stray code:
- <path:line>: <the statement it breaks>
```

- Number the rows from 1 in each file.
- Give every row. Never shorten the list to fit.
- Keep the worktree, and give it as `WORKTREE`.

When no file has a row to propose, settle the log (*4. Apply*), then go to
*5. The end*.

## 4. Apply

Act on the user's answer for each row:

| The user | Do |
|---|---|
| approves it | apply it |
| gives other words | apply those words |
| refuses it, or does not mention it | leave the file as it is there |

Only the user's own answer counts. An `Unattended:` resume approves nothing: end
with the same gate again.

1. Run `git fetch origin`, then create the branch in the worktree:
   `git switch -c docs/align-<agent>-<YYYYMMDD> origin/<repository.default_branch>`.
   When that name exists, add `-<n>`, with the next free `<n>` from 2.
2. When the default branch moved since the comparison, open each approved row's
   lines again.
   If the statement or its evidence changed, leave the row out and report it.
3. Apply the approved rows, and nothing else.
4. Check that `git diff --name-only` lists only your files. Restore any other.
5. Commit as `docs: align <files> with the code`, with the attribution trailers
   of `~/.bir/kit/references/harnesses.md`. Push the branch.
6. Open the pull request with `gh pr create`. Its body lists each row applied:
   the old text, the new text and the code that shows it. It ends with the
   attribution footer.

With no row approved, skip these steps.

**Settle the log**, whatever the user approved:

| The row | Run |
|---|---|
| applied, and it was logged | `contradictions.py close <entry-id>` |
| refused, and it was logged | `contradictions.py keep <entry-id>` |
| refused, and it was not logged | `contradictions.py add` with `--kept`, from the worktree, with the file's current text |
| none: a logged stray place you listed | `contradictions.py keep <entry-id>` |
| not mentioned, or left out in step 2 | nothing: it stays open |

Close an entry only once the pull request is open.
`bir` never suggests a kept entry again, so never keep a row the user did not
mention.

The user merges it. Never merge it, never push the default branch, and never
force-push.
If a step fails, end with `OUTCOME: blocked`. Give the error and the worktree.

## 5. The end

Remove the worktree and its local branch (`git worktree remove`,
`git branch -D`). Never use `--force`.

Report:

| The run | The report |
|---|---|
| rows to decide | `OUTCOME: gate`, `GATE: approval`, `WORKTREE: <path>`, `NEXT: approve the rows`, and the list in `NOTES` |
| rows applied | `OUTCOME: done`, `BRANCH: <branch>`, `PR: <URL>`, `APPROVAL: yes`, `NEXT: merge the pull request`, and in `NOTES` the rows applied, and each row left out with its reason |
| no row approved | `OUTCOME: done`, `PR: -`, `APPROVAL: no`, `NEXT: none` |
| nothing to propose | `OUTCOME: done`, `PR: -`, `APPROVAL: -`, `NEXT: none`, and in `NOTES` the number not checkable, the number kept and the stray code, for each file |
| a file is missing | the row above that fits, and the file's name in `NOTES` |

## Done when

- Every statement of each file was compared, or counted as not checkable.
- Every row the user approved is in the pull request, or reported as left out.
- Each logged entry of those files is closed, kept, or left open for a reason
  this skill gives.
- No other file changed, and the code did not change.
- The worktree is removed, unless the run ends on a gate or a block.
