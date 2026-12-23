---
name: skill-style
description: Use when writing or changing prose in kit/ - a skill, an agent, a playbook or a reference - or a skill in .agents/skills/. Gives the content, sentence and word rules.
---

# Skill style

These rules apply to new or changed prose in a skill, an agent, a playbook or a reference.
Follow the "Writing style" section of `AGENTS.md` too. It sets the hard limits, such as 30 words in a sentence.
`check_kit.py` does not check the rules below, so check them yourself before a commit.

The rules are adapted from [pstack](https://github.com/cursor/plugins/tree/main/pstack), from its `unslop` and `technical-writing` skills.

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
- Keep the articles and the verbs. Do not write arrows or shorthand in a sentence.
- Make each "it", "they" and "this" point at one obvious thing.

## Words

- Use one name per thing, and repeat it.
- Write the real file, command, flag or status name.
- Use the plain word: "use", not "utilize" or "leverage".
- Give the number or the mechanism, not an adjective.
- Cut filler, stacked hedges, metaphors and idioms.
- Cut AI vocabulary, such as "crucial", "delve", "enhance", "robust" and "seamless".
- Do not write "not just X, but Y", and do not force ideas into threes.
- Use a colon before a list or an example, never to join two clauses.

## Examples

| Instead of | Write |
|---|---|
| "It is important to ensure that tests are run prior to pushing." | "Run the tests before you push." |
| "The story should be moved along once everything looks good." | "After you merge the pull request, move the story to the deploying status." |
