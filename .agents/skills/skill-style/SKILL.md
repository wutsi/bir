---
name: skill-style
description: Use when writing or changing prose in kit/ - a skill, an agent, a playbook or a reference - or a skill in .agents/skills/. Gives the content, sentence, word and line rules.
---

# Skill style

These rules apply to new or changed prose in a skill, an agent, a playbook or a
reference.
Follow the "Writing style" section of `AGENTS.md` too.
It sets the hard limits, such as 30 words in a sentence.
`check_kit.py` checks the 80-character limit in the files of `TIGHT_FILES`.
It does not check the other rules below, so check them yourself before a commit.

The rules are adapted from
[pstack](https://github.com/cursor/plugins/tree/main/pstack), from its `unslop`
and `technical-writing` skills.

## Content

- Keep only prose that changes what the agent does.
- Give a reason only when the rule is unclear or easy to misapply without it.
- Link to the file that owns a rule. Do not restate the rule.
- Move a rule a script can check into `check_kit.py`.

## Sentences

- Write each instruction as a command to the agent.
- Put the condition before the action: "If the build fails, stop."
- Aim for 20 words in an instruction and 25 in any other sentence.
- Use the active voice, and name who acts.
- Keep the articles and the verbs. Do not write arrows or shorthand in a
  sentence.
- Make each "it", "they" and "this" point at one obvious thing.

## Words

- Use one name per thing, and repeat it.
- Write the real file, command, flag or status name.
- Use the plain word: "use", not "utilize" or "leverage".
- Give the number or the mechanism, not an adjective.
- Cut filler, stacked hedges, metaphors and idioms.
- Cut AI vocabulary, such as "crucial", "delve", "enhance", "robust" and
  "seamless".
- Do not write "not just X, but Y", and do not force ideas into threes.
- Use a colon before a list or an example, never to join two clauses.

## Line length

- Keep a line of prose to 80 characters at most, indentation included.
- Start each sentence of a paragraph on a new line.
- Break a longer sentence at a space.
- Indent the continuation of a list item to the item's text.
- Do not start a continuation with `-`, `+`, `*`, `#`, `>`, `|` or a number and
  a period. Why: Markdown reads it as a new list, heading, quote or table.
- Wrap only the lines you write or change. Leave the rest of the file as it is.

Never break these, even over 80 characters:

- YAML frontmatter, such as `description`.
- A table row.
- A heading.
- A fenced code block, including a template or a sample output inside it.
- An inline code span.
- A link or an image, from its `[` to its `)`, and a bare URL.
- An HTML comment.
- A fixed phrase that `check_kit.py` or another script matches on one line.

When one of these sits in a sentence, break the line before or after it.

Do not wrap the text of a pull request, an issue or a comment.
Why: GitHub renders each newline there as a line break.

## Examples

| Instead of | Write |
|---|---|
| "It is important to ensure that tests are run prior to pushing." | "Run the tests before you push." |
| "The story should be moved along once everything looks good." | "After you merge the pull request, move the story to the deploying status." |
