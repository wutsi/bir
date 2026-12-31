# Harnesses

The agents and skills run on more than one harness. Nothing in an agent or a skill names one: every value that differs
between harnesses is here, and the dispatcher tells each agent which harness and model it runs on.

## What the dispatcher passes

The `bir` agent and the `bir-story`, `bir-ship`, `bir-prd`, `bir-investigate`, `bir-groom` and `bir-align` skills, which dispatch the analyst, developer, reviewer, deployer, presenter, tester, investigator and `product` agent, add two lines to the dispatch
prompt. For a prototype, the designer writes no commit or comment, so its
dispatchers pass neither. For `align DESIGN.md`, they pass both:

```text
Harness: <id>
Model: <provider/model>
```

- `Harness` is the dispatcher's own harness: its id in the table below, the same key as the profile's
  `agent_models.<harness>`.
- `Model` is the model the dispatcher passes for that agent: the profile's `agent_models.<harness>.<agent>` written as
  `anthropic/<value>` under Claude Code, or the agent's `model` in `opencode.jsonc` under OpenCode. For `inherit`, or
  when no entry exists, it is the dispatcher's own model when it knows it, else `unknown`.

`bir` is the main agent: nothing dispatches it, and it runs on the session's own model.

An agent started by hand, or picked by a harness that matched its `description`, gets neither line: it writes the harness
and model it is certain of, otherwise `unknown`. That is the degraded path; the skills are the supported one
(`WORKFLOW.md`, *The agents*).
Never copy an example value, and never guess.

## The harnesses

| | `opencode` | `claude` |
|---|---|---|
| Name in a footer | OpenCode | Claude Code |
| Co-author trailer | `Co-authored-by: OpenCode <noreply@opencode.ai>` | `Co-authored-by: Claude <noreply@anthropic.com>` |
| Agents installed by `bir.py install` | `~/.config/opencode/agents/<agent>.md` | `~/.claude/agents/<agent>.md` |
| Skills installed by `bir.py install` | `~/.agents/skills/<skill>` → symlink into `~/.bir/kit/skills/` (the shared folder) | `~/.claude/skills/<skill>` → symlink to `~/.agents/skills/<skill>` |
| Model source | `opencode.jsonc` (`agents.<agent>.model`) | the profile's `agent_models.claude.<agent>`, passed at dispatch as the subagent tool's `model` |
| General-purpose helper subagent | `general` | `general-purpose` |
| Read-only explore subagent | `explore` | `Explore` |
| Background subagent (a sprint's phases) | the subagent tool with `background: true` before OpenCode 2.3; from 2.3, every subagent runs in the background | the subagent tool with `run_in_background: true` |
| Background shell (the sprint alarm, a gate's timer) | `shell` with `background: true` | `Bash` with `run_in_background: true` |
| Liveness (a sprint phase past its deadline) | none: the signs of progress alone | the background agent's task status: running or finished |
| Usage (a sprint's cost, read by `usage.py`) | `opencode api` and `opencode session export`: the tokens, and the cost OpenCode recorded | the session transcripts in `~/.claude/projects/`: the tokens; the cost is an estimate at list prices |
| Notification (a gate opened) | none: the gate is only shown | the `PushNotification` tool, when the session has it; none otherwise |
| Nesting limit | `experimental.subagent_depth` in `opencode.jsonc`, default 1 before OpenCode 2.6 and 2 from it | `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, default 3; an agent whose `disallowedTools` lists `Agent` cannot dispatch |
| The source's `permissions:` | rendered verbatim, enforced from OpenCode 2.0 | rendered as `disallowedTools` for an action denied outright (no subagents, no edits, no shell, no questions, no skills), and for a shell limited to a list; path- and command-bound rules hold as instructions only |

## What holds where

An agent's limits hold at one of three layers. Say which one when you document or rely on a limit: only the first is a
guarantee.

| Layer | Holds on | What it holds |
|---|---|---|
| 1. The repository's GitHub rules (rulesets, branch protection) | every harness, every token | Whatever the repository configures. The minimum: no force-push to and no deletion of the default branch. |
| 2. The rendered agent frontmatter | its harness | On OpenCode, each agent's edit paths, denied commands and allowed subagents; on Claude Code, only the actions an agent may not use at all, and a shell limited to a list, which is blocked whole (`disallowedTools`). OpenCode checks each sub-command of a shell call, but not a redirect to a file. The command rules match command text, so an equivalent command phrased differently (`gh api …/merge` for `gh pr merge`, a `+<refspec>` push for `--force`) is not caught. |
| 3. The agent's instructions | every harness | Everything else — the reviewer never merges, the deployer merges only an approved head or a failed deployment's revert pull request, only the tester moves a story to Done, once it is fully verified — and, on Claude Code, the path- and command-bound rules of layer 2. |

GitHub cannot hold approvals or per-agent limits while every agent works under one GitHub identity: GitHub refuses a
user's approval of their own pull request (the reviewer then posts its verdict as a comment), and a bypass granted to
that user covers every agent. Holding them needs one GitHub identity per role, such as a GitHub App per agent.

## Nesting

The orchestrator skills dispatch the phase agents, and a phase agent may dispatch its own helpers (the developer's
implementation agents, the reviewer's explore helper): two levels below the main session, for the `bir` agent,
a sprint included, and `bir-story` alike. A harness with a nesting limit needs it at 2 or more; OpenCode's default of 1, before 2.6, forbids the helpers.

**On OpenCode**, the depth is `experimental.subagent_depth`.
Read it in these files. The first one that sets it wins:

1. the project's `opencode.jsonc` or `opencode.json`;
2. the user's, with the same names, in `~/.config/opencode/`.

| The setting | OpenCode | The depth |
|---|---|---|
| set | any version | its value |
| absent | 2.6 or later | 2 |
| absent | older than 2.6, or unknown | 1 |

A change of the setting needs a restart of OpenCode.

A sprint needs OpenCode 2.
Why: an older version ignores the agents' `permissions:`, so no limit holds.

## Attribution

Every commit, pull request, review, review reply and comment an agent writes says which agent wrote it, on which
harness and with which model. A GitHub body with no footer is a human's.

- **A commit** ends with one trailer paragraph: the harness's co-author trailer, then `AI-Agent: <agent>`,
  `AI-Harness: <id>` and `AI-Model: <provider/model>`:

  ```bash
  git commit -m "<subject>" -m $'<co-author trailer>\nAI-Agent: <agent>\nAI-Harness: <id>\nAI-Model: <provider/model>'
  ```

- **A GitHub body** — a pull request, a review, a review reply, a PR or story comment — ends with this footer. Inline
  review comments belong to the review whose body carries it, so they do not repeat it. The orchestrators find an
  agent's comment by its `ai-agent: <agent>` marker, so the HTML comment keeps that exact form:

  ```text
  ---
  🤖 <agent> · <provider/model> · via <harness name>
  <!-- ai-agent: <agent>; ai-model: <provider/model>; ai-harness: <id> -->
  ```

- **A skill run in the session** (`bir-slice`, `bir-prototype`, `bir-verify`, `bir-demo`, `bir-retro`) names the session's agent, never the skill.
