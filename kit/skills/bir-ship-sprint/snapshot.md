# Ship sprint: the snapshot and the plan components

Read at the start of a run, before the queue is built (`SKILL.md`, *Queue*).
Read it also for a story added mid-run.

## The board snapshot

Before the first board read, check `bash ~/.bir/kit/scripts/gh-board.sh rate`.
Below 500 GraphQL points left, wait for the reset.
Why: GHB-4 defers only the non-essential reads, and the snapshot is the run's
one essential read.

Then take the board snapshot once.

- The board is GraphQL: Projects v2 has no REST API.
- Every agent of the run reuses the snapshot (GHB-1).
- Resolve it from the profile, not from a story. Why: a run without arguments
  has no story to start from.

```bash
CACHE=$(bash ~/.bir/kit/scripts/gh-board.sh snapshot <tracker.project>)   # writes the cache, prints its path
jq -r --arg status "<tracker.statuses.ready>" \
  '.items[] | select(.content.type=="Issue" and .status==$status) | "\(.content.number)\t\(.title)"' "$CACHE"
```

The script stops when no project, or several, match that title.
It tries `--owner @me` once.

It is the only board reader.
Never run `gh project list`, `item-list` or `field-list`, here or in a
dispatched agent.

Read the Ready items.
On a re-run, read also the stories the run file names (*Arguments*), whatever
their status.

Then enrich each with one GraphQL call.
Why: the snapshot returns neither dependencies, hierarchy nor the Priority
field.

On a rate-limit error, make one wait and one retry, never a loop (GHB-3):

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

- `<repository owner>` and `<repository name>` come from
  `gh repo view --json nameWithOwner`. They are not the project owner when the
  board belongs to a user and the repository to an organization.
- Priority is the value whose `field.name` is `Priority`.
- If a page fills `subIssues(first:100)` or `blockedBy(first:50)`, stop and ask.
  Never build a queue from a truncated page.

## Plan components

Read each queued story's plan where its `**Plan:**` line points, not from the
checkout.

- The link is `…/blob/<branch>/<path>`.
- The branch is the `bir` branch, or the retired design branch for an older
  plan.
- Fetch each branch once (`git fetch origin <branch>`), then run
  `git show origin/<branch>:<path>`.

Collect its paths as `~/.bir/kit/skills/bir-implement/plan-drift.md`, *Read the
plan*, defines them:

- *File Structure*;
- what *Global Constraints* reads or relies on;
- never a path named only to stay unchanged.

Map each path to the profile's `components` by `path`.

Its **touched components** are the developer's (§2). They are:

- the components those paths fall in;
- the component a standing prototype belongs to, for a path in
  `docs/prototype/<component>/`;
- none, for any other path in `docs/` outside every component. Why: no
  component's checks cover it;
- every component, when any other path is outside all of them, such as a root
  build file or `.github/workflows/`;
- every component that depends on one of those (`components[].depends_on`,
  transitively). Why: their verification runs too.

If a story's plan is missing, or you cannot read its paths there, stop and ask.
Never guess the paths from the title.

The touched components are the *Components* column of the run file, and the
input of the resource locks.
