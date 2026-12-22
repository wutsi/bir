# bir

Read `CONTRIBUTING.md` for the layout, the release steps and CI.

## Writing style

Every prose file in `kit/` follows the tight style: the agents, the playbooks, the skills and the references.
The files rewritten so far are listed in `TIGHT_FILES`, and `check_kit.py` enforces the style on them.
`CHANGELOG.md` entries and pull request bodies follow it too.

- One rule per sentence.
- No clauses joined by a dash (` — `). A dash inside backticked code is fine.
- At most one condition per sentence.
- Put cases in a list or a small table, never in a long sentence.
- Keep a sentence to 30 words at most.
- A short "why" sentence is allowed. Start it with `Why:`.

`kit/scripts/check_kit.py` enforces these rules on the files listed in its `TIGHT_FILES`.

- A new prose file in `kit/` joins `TIGHT_FILES`.
- A file rewritten in the tight style joins `TIGHT_FILES`.
- A file not in `TIGHT_FILES` yet follows the style in every line you change.
- `python3 kit/scripts/check_kit.py` exits 0 before a commit.

A rewrite into the tight style changes the style only.

- It adds no rule, and drops no rule.
- It keeps every rule's condition, scope, order and exception.
- It keeps the frontmatter, every command, and every heading another file cites.
