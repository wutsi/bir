# Records: bir's files on the `bir` branch

A record is a file that belongs to bir's workflow, not to the code: a PRD, a plan, a sprint. It has the same path
everywhere: under `.bir/` in a checkout, where `.bir/` is ignored on the code's branches (`bir init`), and at that same
path on the repository's `bir` branch, an orphan branch never merged and never rewritten. Only
`~/.bir/kit/scripts/record.py` writes that branch.

| Record                         | Path                                           | Written by                                         |
|--------------------------------|------------------------------------------------|----------------------------------------------------|
| The PRD index                  | `.bir/prd/README.md`                           | the `product` agent (its row, and its Story through `bir-slice`) |
| A PRD                          | `.bir/prd/<NNN>-<slug>/README.md`, `images/`   | the `product` agent (§11 through `bir-slice`)           |
| A PRD's prototype              | `.bir/prd/<NNN>-<slug>/prototype/`             | the designer, published by the `product` agent; the `bir-prototype` skill |
| A story's prototype            | `.bir/stories/<id>/prototype/`                 | the designer, published by the analyst; the `bir-prototype` skill |
| A story's plan                 | `.bir/stories/<id>/plan.md`                    | the analyst                                        |
| A bug's investigation          | `.bir/stories/<id>/investigation.md`, `evidences/` | the investigator                               |
| A sprint                       | `.bir/sprints/<id>/`                           | the `bir` agent, through `sprint-record.py`        |
| A sprint's retro               | `.bir/sprints/<id>/retro.md`, `metrics.json`   | the `investigator`, or `bir-retro`          |

A component's standing prototype, `docs/prototype/<component>/`, is not a record: it lives with the code on the default
branch, and only a story's pull request changes it, the developer copying the story's approved prototype into it. It is
the baseline a story's prototype starts from. A story groomed before `.bir/stories/` keeps its approved prototype there.

`.bir/contradictions.jsonl` is not a record: it stays in the main checkout, and is
never published ([`README.md`](README.md), *The contradictions log*).

`.bir/demos/` is not a record either: `bir-demo` keeps its videos there, in the main
checkout, and never publishes them to the `bir` branch.

`bir init` leaves the `bir` branch out of a clone's plain fetches: name it
(`git fetch origin bir`) to read it.
The demo runs an older bir published stay on that branch, and on the retired
`demo` branch. bir no longer writes them.

## Reading

- `git fetch origin bir`, then `git show origin/bir:<path>` for a file and `git ls-tree --name-only origin/bir <folder>/`
  for a folder. Never check the branch out.
- A record's link is `https://github.com/<owner>/<repo>/blob/bir/<path>` (`tree/bir/<path>` for a folder).
- Read a record where its link points (`…/blob/<branch>/<path>`: `git fetch origin <branch>`, then
  `git show origin/<branch>:<path>`). An older record keeps its old link: a plan in
  `.bir/plans/` or in `.bir/prd/<NNN>-<slug>/plans/`, a plan on the retired design branch, a PRD under `docs/prd/` on the default branch.
- **`PRD-NNN`** resolves to the one folder `.bir/prd/NNN-*/` on `origin/bir` that holds a `README.md` (a folder with
  only `plans/` is a PRD written before the move). When there is none, it resolves to `docs/prd/NNN-*/` on
  `origin/<repository.default_branch>`, a PRD written before the move. None, or several: ask.

## Writing

1. Work in a fresh worktree cut from the default branch: it holds no `.bir/`, so nothing stale is published (a sprint
   and its retro excepted: each is published from the checkout it was made in, and a sprint's or retro's
   refused publish is a line in its report, retried at the next checkpoint, never a stop).
2. Fetch each record you will change: `record.py fetch --root <worktree> --path <path> --repo <owner>/<repo>`. One not
   published yet is new: create it.
   - `fetch` never overwrites a local record.
   - A record already under `.bir/` in a reused worktree is the interrupted run's work: keep it, and skip its fetch.
3. A PRD written before the move is moved on its first write: copy `docs/prd/<NNN>-<slug>/` (the worktree has it) to
   `.bir/prd/<NNN>-<slug>/`, and when `.bir/prd/README.md` is not published yet, start it as a copy of
   `docs/prd/README.md`, so the numbers carry on. From then on `PRD-NNN` resolves to the `bir` branch. Leave the old
   copy on the default branch as it is.
4. Edit under `<worktree>/.bir/`, then publish exactly the paths you changed, in one call:
   `record.py publish --root <worktree> --path <path> [--path …] --repo <owner>/<repo> --message <m> --trailer <t>`,
   with the attribution trailers of [`harnesses.md`](harnesses.md). A folder replaces its copy on the branch. Never
   publish a PRD's whole folder: an older one holds `plans/`, which are the analyst's. Name its `README.md`, `prototype/` and `images/`.
5. `record.py` retries a publish that races another once. A publish it still refuses (no access, a `bir` branch bir
   did not write) is a stop, but for a sprint's or a retro's (step 1): the records stay in the worktree for the resume.
