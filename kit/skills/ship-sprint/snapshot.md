# Ship sprint: the snapshot and the plan components

Read at the start of a run, before the queue is built (`SKILL.md`, *Queue*), and for a story added mid-run.

## The board snapshot

Before the first board read, check `bash ~/.bir/kit/scripts/gh-board.sh rate`; below 500 GraphQL points left, wait for the
reset (GHB-4). Then take the board snapshot once — the board is GraphQL (Projects v2 has no REST API) and every agent
of the run reuses it (GHB-1). Resolve it from the profile, not from a story: a run without arguments has no story to
start from.

```bash
CACHE=$(bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project>)   # writes the cache, prints its path
jq -r --arg status "<tracker.statuses.ready>" \
  '.items[] | select(.content.type=="Issue" and .status==$status) | "\(.content.number)\t\(.title)"' "$CACHE"
```

The script stops when no project, or several, match that title (it tries `--owner @me` once). It is the only board
reader — never run `gh project list`, `item-list` or `field-list` here or in a dispatched agent.

Read the Ready items — on a re-run, with the stories the run file names (*Arguments*), whatever their status — then
enrich each with one GraphQL call — the snapshot returns neither dependencies, hierarchy
nor the Priority field. On a rate-limit error make one wait and one retry, never a loop (GHB-3):

```bash
gh api graphql -f query='
query($owner:String!, $repo:String!, $n:Int!) {
  repository(owner:$owner, name:$repo) {
    issue(number:$n) {
      number title state
      parent { number state }
      subIssues(first:100) { totalCount nodes { number state } }
      blockedBy(first:50) { totalCount nodes { number title state } }
      projectItems(first:10) {
        nodes { fieldValues(first:50) { nodes {
          ... on ProjectV2ItemFieldSingleSelectValue {
            name
            field { ... on ProjectV2SingleSelectField { name } }
          }
        } } }
      }
    }
  }
}' -f owner=<repository owner> -f repo=<repository name> -F n=<id>
```

`<repository owner>` and `<repository name>` come from `gh repo view --json nameWithOwner`; they are not the project
owner when the board belongs to a user and the repository to an organization. Priority is the value whose
`field.name` is `Priority`. A page that fills `subIssues(first:100)` or `blockedBy(first:50)` is a stop and ask, never
a silently truncated queue.

## Plan components

Read each queued story's plan where its `**Plan:**` line points, not from the checkout: the link is
`…/blob/<branch>/<path>` — the `bir` branch, or the retired design branch for an older plan. Fetch each branch once
(`git fetch origin <branch>`), then `git show origin/<branch>:<path>`. Collect its paths as the `story` skill's
*Plan drift* defines them — *File Structure*, and what *Global Constraints* reads or relies on, never a path named only
to stay unchanged — and map each to the profile's `components` by `path`. Its **touched
components** are the developer's (§2): the components those paths fall in — every component when a path is outside
all of them, such as a root build file or `.github/workflows/` — plus every component that depends on one
(`components[].depends_on`, transitively), because their verification runs too. A story whose plan is missing, or whose paths cannot be read there, is a stop and ask — never guess them from the
title. The touched components are the *Components* column of the run file and the input of the resource locks.
