#!/usr/bin/env python3
"""Read what an agent's session used: its tokens and its cost, on any harness.

    python3 ~/.bir/kit/scripts/usage.py <session> …

It prints one JSON object per session: its owner (the session that dispatched it) and its totals per model, its helpers'
included. A session it cannot read prints `null`. It only reads, and it exits 0.

The session's id tells the harness, so nobody has to name it:

- `ses_…` is OpenCode's. `opencode api` gives the session's totals, with the cost OpenCode recorded (`source: harness`).
- any other id is Claude Code's. Its transcript gives the tokens. The cost is an estimate from PRICES, Anthropic's list
  prices (`source: estimated`): a subscription or a discount is not in it. A model without a price has no cost.

For another harness, write its reader and choose it in `reader`. A reader has `session(id)`, the owner and the totals, and
`own(id, since)`, the totals of that session alone from a time on.

Totals are `{model: {"in", "out", "cache_write", "cache_read", "cost", "source"}}`. `in` excludes the cache, and `out`
includes the reasoning. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

TOKENS = ("in", "out", "cache_write", "cache_read")
TIMEOUT = 15  # seconds, for one call to a harness

# USD per million tokens: input, 5-minute cache write, 1-hour cache write, cache read, output.
# From https://platform.claude.com/docs/en/about-claude/pricing on 2026-12-30.
PRICES = {
    "claude-fable-5-2": (8, 10, 16, 0.20, 40),
    "claude-mythos-5-2": (8, 10, 16, 0.20, 40),
    "claude-fable-5-1": (10, 12.50, 20, 0.25, 50),
    "claude-mythos-5-1": (10, 12.50, 20, 0.25, 50),
    "claude-fable-5": (10, 12.50, 20, 1, 50),
    "claude-mythos-5": (10, 12.50, 20, 1, 50),
    "claude-opus-5-6": (4, 5, 8, 0.20, 20),
    "claude-opus-5-5": (4, 5, 8, 0.20, 20),
    "claude-opus-5": (5, 6.25, 10, 0.50, 25),
    "claude-opus-4-8": (5, 6.25, 10, 0.50, 25),
    "claude-opus-4-7": (5, 6.25, 10, 0.50, 25),
    "claude-opus-4-6": (5, 6.25, 10, 0.50, 25),
    "claude-opus-4-5": (5, 6.25, 10, 0.50, 25),
    "claude-sonnet-5-6": (2, 2.50, 4, 0.10, 10),
    "claude-sonnet-5-5": (2, 2.50, 4, 0.10, 10),
    "claude-sonnet-5": (2, 2.50, 4, 0.20, 10),
    "claude-sonnet-4-6": (3, 3.75, 6, 0.30, 15),
    "claude-sonnet-4-5": (3, 3.75, 6, 0.30, 15),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
    "claude-haiku-4-5": (1, 1.25, 2, 0.10, 5),
}
LONG_PROMPT = {"claude-haiku-5-5": (100_000, 5)}  # a longer prompt multiplies every price
FAST = 2  # `speed: fast`
US_ONLY = 1.1  # `inference_geo: us`
WEB_SEARCH = 0.01  # USD for one search


class Unreadable(Exception):
    """The harness has no usage for this session."""


def count(value) -> int:
    return value if isinstance(value, int) and value > 0 else 0


def add(totals: dict, model: str, tokens: dict, cost: float | None, source: str) -> None:
    """Add one use of a model. One use without a cost leaves the model's total without one."""
    row = totals.setdefault(model, {**dict.fromkeys(TOKENS, 0), "cost": 0.0, "source": source})
    for key in TOKENS:
        row[key] += tokens[key]
    row["cost"] = None if cost is None or row["cost"] is None else row["cost"] + cost


def since_last(now: dict, before: dict) -> dict:
    """What `now` adds to an earlier reading of the same session, for the models it used since."""
    added = {}
    for model, row in now.items():
        old = before.get(model) or {**dict.fromkeys(TOKENS, 0), "cost": 0.0}
        tokens = {key: max(0, row[key] - old[key]) for key in TOKENS}
        cost = None if row["cost"] is None or old["cost"] is None else max(0.0, row["cost"] - old["cost"])
        if any(tokens.values()) or cost:
            added[model] = {**tokens, "cost": cost, "source": row["source"]}
    return added


# --- Claude Code -----------------------------------------------------------------------------------------------------


def estimate(model: str, usage: dict) -> float | None:
    """The list price of one response, or None for a model PRICES does not have."""
    price = PRICES.get(model)
    if price is None:
        return None
    fresh, read = count(usage.get("input_tokens")), count(usage.get("cache_read_input_tokens"))
    written = count(usage.get("cache_creation_input_tokens"))
    hour = min(written, count((usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens")))
    cost = sum(tokens * rate for tokens, rate in zip(
        (fresh, written - hour, hour, read, count(usage.get("output_tokens"))), price)) / 1_000_000
    limit, factor = LONG_PROMPT.get(model, (None, 1))
    if limit is not None and fresh + written + read > limit:
        cost *= factor
    if usage.get("speed") == "fast":
        cost *= FAST
    if usage.get("inference_geo") == "us":
        cost *= US_ONLY
    return cost + WEB_SEARCH * count((usage.get("server_tool_use") or {}).get("web_search_requests"))


class Claude:
    """The transcripts: `projects/<project>/<owner>.jsonl`, and `<owner>/subagents/agent-<id>.jsonl` for its agents."""

    def __init__(self) -> None:
        self.projects = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"

    @staticmethod
    def read(paths: list[Path], since: float = 0) -> dict:
        """Count a response once: a transcript repeats its usage on each of its lines, and a fork copies its parent's."""
        responses: dict[str, tuple[str, dict]] = {}
        for path in paths:
            with open(path, encoding="utf-8", errors="replace") as lines:
                for line in lines:
                    if '"usage"' not in line:
                        continue
                    try:
                        entry = json.loads(line)
                    except json.JSONDecodeError:  # the last line of a session that still runs
                        continue
                    message = entry.get("message") if isinstance(entry, dict) else None
                    if entry.get("type") != "assistant" or not isinstance(message, dict) or not message.get("usage"):
                        continue
                    if since and datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp() < since:
                        continue
                    responses[message.get("id") or entry.get("uuid")] = (message.get("model") or "unknown", message["usage"])
        totals: dict = {}
        for name, usage in responses.values():
            if name == "<synthetic>":  # a message the harness wrote itself
                continue
            model = re.sub(r"(-\d{8})?(\[1m\])?$", "", name)
            tokens = {"in": count(usage.get("input_tokens")), "out": count(usage.get("output_tokens")),
                      "cache_write": count(usage.get("cache_creation_input_tokens")),
                      "cache_read": count(usage.get("cache_read_input_tokens"))}
            add(totals, model, tokens, estimate(model, usage), "estimated")
        return totals

    def session(self, session: str) -> tuple[str, dict]:
        path = next(self.projects.glob(f"*/*/subagents/**/agent-{session}.jsonl"), None)
        if path is None:
            raise Unreadable(session)
        folder = next(p for p in path.parents if p.name == "subagents")
        children: dict[str, list[str]] = {}
        for meta in folder.rglob("agent-*.meta.json"):
            try:
                parent = json.loads(meta.read_text()).get("parentAgentId")
            except (OSError, ValueError):
                continue
            children.setdefault(parent, []).append(meta.name.removeprefix("agent-").removesuffix(".meta.json"))
        family = [session]
        for member in family:
            family += [child for child in children.get(member, []) if child not in family]
        paths = [found for member in family for found in folder.rglob(f"agent-{member}.jsonl")]
        return folder.parent.name, self.read(paths)

    def own(self, session: str, since: float) -> dict:
        paths = list(self.projects.glob(f"*/{session}.jsonl"))
        if not paths:
            raise Unreadable(session)
        return self.read(paths, since)


# --- OpenCode --------------------------------------------------------------------------------------------------------


class OpenCode:
    """OpenCode's own command line, which reads its database. A session keeps its running totals."""

    @staticmethod
    def run(*args: str) -> dict:
        result = subprocess.run(["opencode", *args], capture_output=True, text=True, timeout=TIMEOUT, stdin=subprocess.DEVNULL)
        if result.returncode:
            raise Unreadable(result.stderr.strip())
        return json.loads(result.stdout)

    @staticmethod
    def count(totals: dict, item: dict) -> None:
        tokens = item["tokens"]
        add(totals, (item.get("model") or {}).get("id") or "unknown",
            {"in": count(tokens["input"]), "out": count(tokens["output"]) + count(tokens["reasoning"]),
             "cache_write": count(tokens["cache"]["write"]), "cache_read": count(tokens["cache"]["read"])},
            item.get("cost"), "harness")

    def children(self, session: str) -> list[dict]:
        found, query = [], f"parentID={session}&limit=100"
        while True:
            page = self.run("api", "get", f"/api/session?{query}")
            found += page["data"]
            if len(page["data"]) < 100 or not page["cursor"].get("next"):
                return found
            query = f"cursor={page['cursor']['next']}&limit=100"

    def session(self, session: str) -> tuple[str, dict]:
        first = self.run("api", "get", f"/api/session/{session}")["data"]
        totals: dict = {}
        family = [first]
        for member in family:
            self.count(totals, member)
            family += self.children(member["id"])
        return first.get("parentID") or "", totals

    def own(self, session: str, since: float) -> dict:
        data = self.run("session", "export", session)
        totals: dict = {}
        for message in data["messages"]:
            if message.get("tokens") and message["time"]["created"] >= since * 1000:
                self.count(totals, {"model": data["info"].get("model"), **message})
        return totals


# --- Any harness -----------------------------------------------------------------------------------------------------


def reader(session: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", session):  # it goes in a path and in a URL
        raise Unreadable(session)
    return OpenCode() if session.startswith("ses_") else Claude()


FAILURES = (Unreadable, OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError)


def session(session_id: str) -> tuple[str, dict] | None:
    """The session's owner and its totals, its helpers' included. None when they cannot be read: never an error."""
    try:
        return reader(session_id).session(session_id)
    except FAILURES:
        return None


def own(session_id: str, since: float) -> dict | None:
    """What a session used itself from `since` on, without the agents it dispatched. None when it cannot be read."""
    try:
        return reader(session_id).own(session_id, since)
    except FAILURES:
        return None


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    for name in argv:
        found = session(name)
        print(json.dumps(found and {"session": name, "owner": found[0], "models": found[1]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
