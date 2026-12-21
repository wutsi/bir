"""A fake `gh` for the script tests: canned replies by argument prefix, each call logged.

`install(folder, rules)` writes an executable `gh` into `folder` and returns the environment to run a script with.
`rules` is a list of `(prefix, replies)`: the first rule whose prefix starts the call's arguments answers it. A reply is
`{"out": str, "err": str, "rc": int}`; a rule with several replies answers with the next one on each call and repeats
the last. Every call is appended to `folder/calls.log`, one JSON list of arguments per line.
"""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

SCRIPT = r'''#!{python}
import json, sys
from pathlib import Path

folder = Path({folder!r})
args = sys.argv[1:]
with open(folder / "calls.log", "a") as log:
    log.write(json.dumps(args) + "\n")
rules = json.loads((folder / "rules.json").read_text())
state_path = folder / "state.json"
state = json.loads(state_path.read_text()) if state_path.exists() else {{}}
joined = " ".join(args)
for index, (prefix, replies) in enumerate(rules):
    if joined.startswith(prefix):
        used = state.get(str(index), 0)
        reply = replies[min(used, len(replies) - 1)]
        state[str(index)] = used + 1
        state_path.write_text(json.dumps(state))
        sys.stdout.write(reply.get("out", ""))
        sys.stderr.write(reply.get("err", ""))
        sys.exit(reply.get("rc", 0))
sys.stderr.write("fake gh: no rule for: " + joined + "\n")
sys.exit(99)
'''


def install(folder: Path, rules: list) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "rules.json").write_text(json.dumps(rules))
    gh = folder / "gh"
    gh.write_text(SCRIPT.format(python=sys.executable, folder=str(folder)))
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ)
    env["PATH"] = f"{folder}{os.pathsep}{env['PATH']}"
    return env


def calls(folder: Path) -> list[list[str]]:
    log = folder / "calls.log"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def reply(out="", err="", rc=0) -> dict:
    return {"out": out, "err": err, "rc": rc}
