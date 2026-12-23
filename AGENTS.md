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

### Writing a skill

These rules apply to new or changed prose in a skill, an agent, a playbook or a reference.
They are adapted from [pstack](https://github.com/cursor/plugins/tree/main/pstack), from its `unslop` and `technical-writing` skills.
`check_kit.py` does not check them, so check them yourself before a commit.

Content:

- Keep only prose that changes what the agent does.
- Give a reason only when the rule is unclear or easy to misapply without it.
- Link to the file that owns a rule. Do not restate the rule.
- Move a rule a script can check into `check_kit.py`.

Sentences:

- Write each instruction as a command to the agent.
- Put the condition before the action: "If the build fails, stop."
- Aim for 20 words in an instruction and 25 in any other sentence.
- Use the active voice, and name who acts.
- Keep the articles and the verbs. Do not write arrows or shorthand in a sentence.
- Make each "it", "they" and "this" point at one obvious thing.

Words:

- Use one name per thing, and repeat it.
- Write the real file, command, flag or status name.
- Use the plain word: "use", not "utilize" or "leverage".
- Give the number or the mechanism, not an adjective.
- Cut filler, stacked hedges, metaphors and idioms.
- Cut AI vocabulary, such as "crucial", "delve", "enhance", "robust" and "seamless".
- Do not write "not just X, but Y", and do not force ideas into threes.
- Use a colon before a list or an example, never to join two clauses.

| Instead of | Write |
|---|---|
| "It is important to ensure that tests are run prior to pushing." | "Run the tests before you push." |
| "The story should be moved along once everything looks good." | "After you merge the pull request, move the story to the deploying status." |

### Enforcement

`kit/scripts/check_kit.py` checks the sentence length and the dashes in the files listed in its `TIGHT_FILES`.

- A new prose file in `kit/` joins `TIGHT_FILES`.
- A file rewritten in the tight style joins `TIGHT_FILES`.
- A file not in `TIGHT_FILES` yet follows the style in every line you change.
- `python3 kit/scripts/check_kit.py` exits 0 before a commit.

### Rewriting an existing file

A rewrite into the tight style changes the style only.

- It adds no rule, and drops no rule.
- It keeps every rule's condition, scope, order and exception.
- It keeps the frontmatter, every command, and every heading another file cites.
