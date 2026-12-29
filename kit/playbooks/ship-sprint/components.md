# Ship sprint: a plan's components

The `developer` follows this file for `components <id> …`.
A sprint dispatches it when `sprint.py` prints a `components` line.

Read each named story's plan where its `**Plan:**` line points, not from the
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
- `none`, for any other path in `docs/` outside every component. Why: no
  component's checks cover it;
- `all`, when any other path is outside all of them, such as a root build file
  or `.github/workflows/`.

Leave out the components that depend on them: the script adds those, since their
verification runs too.
The script takes the locks of all of them.

If a story's plan is missing, or you cannot read its paths there, report that
story as blocked (*A sprint's reads* of `~/.bir/kit/agents/developer.md`).
Never guess the paths from the title.
