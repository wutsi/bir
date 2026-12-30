"""Run a component's verify mode from the project profile: a Maven command, offline first, with 429 retries.

Usage:
    python3 ~/.bir/kit/scripts/verify.py <mode> <component> [--tests <path> ...] [--online] [--root <dir>]

Modes: `compile`, `fast`, `full`, `format`. A component's `verify` overrides the profile's key by key.

When the component or profile sets `verify.tool: maven`, bir supplies the command. `compile` and `fast` add `-Pfast`:

- `compile`: `-B -ntp -Pfast test-compile`
- `fast`: `-B -ntp -Pfast test -Dtest=<classes> -DfailIfNoTests=false`, classes from the `--tests` files
- `full`: `-B -ntp verify`
- `format`: `-B -ntp spotless:apply`, or `antrun:run@ktlint-format` with `verify.maven.formatter: ktlint`

`./mvnw` is used from the component, else the repository, else `mvn`; a component path other than `.` adds
`-f <path>/pom.xml`. With `verify.maven.reactor`, bir runs from the reactor root instead: `-f <reactor>/pom.xml` when the
reactor is not `.`, and `-pl <module>` for a component below it. `compile`, `fast` and `full` add `-am`; `format` does
not. Reactor `fast` adds `-Dsurefire.failIfNoSpecifiedTests=false`.

An explicit `full`, `fast`, `compile` or `format` string in the profile overrides the tool's command for that mode,
with `{path}` and `{tests}` replaced (classes for Maven). An explicit command runs without the offline attempt.

A tool command runs with `-o` first. When Maven reports that the repository system or an artifact is offline, the
command runs online instead. An online run that answers HTTP 429 waits and retries, up to three attempts; it honors a
`Retry-After` header when Maven prints one. `--online` skips the offline attempt, for a cold cache such as CI.

Profile values may name environment variables as `${NAME}` (upper case); an unset or empty one is an error. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath

PROFILE = ".agents/project-profile.yaml"
MODES = ("compile", "fast", "full", "format")
TOOLS = {"maven"}
MAVEN_COMMANDS = {
    "compile": ["test-compile"],
    "full": ["verify"],
}
MAVEN_FORMATTERS = {
    "spotless": ["spotless:apply"],
    "ktlint": ["antrun:run@ktlint-format"],
}
VARIABLE = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")
OFFLINE_MISS = re.compile(r"offline mode|repository system is offline", re.IGNORECASE)
RATE_LIMITED = re.compile(r"status code:?\s*429|too many requests", re.IGNORECASE)
RETRY_AFTER = re.compile(r"retry-after:\s*(\d+)", re.IGNORECASE)
RETRY_DELAYS = (2, 4)


class VerifyError(Exception):
    pass


def _strip_comment(line: str) -> str:
    quote = None
    escaped = False
    for index, char in enumerate(line):
        if quote:
            if escaped:
                escaped = False
            elif char == "\\" and quote == '"':
                escaped = True
            elif char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char == "#" and (index == 0 or line[index - 1].isspace()):
            return line[:index]
    return line


def _scalar(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        if value[0] == '"':
            try:
                return json.loads(value)
            except ValueError:
                return value[1:-1]
        return value[1:-1].replace("''", "'")
    return value


def _flow_map(raw: str) -> dict[str, str] | None:
    value = raw.strip()
    if not (value.startswith("{") and value.endswith("}")):
        return None
    inner = value[1:-1].strip()
    if not inner:
        return {}
    parts: list[str] = []
    current: list[str] = []
    quote = None
    escaped = False
    for char in inner:
        if quote:
            current.append(char)
            if escaped:
                escaped = False
            elif char == "\\" and quote == '"':
                escaped = True
            elif char == quote:
                quote = None
        elif char in "'\"":
            quote = char
            current.append(char)
        elif char == ",":
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    mapping: dict[str, str] = {}
    for part in parts:
        key, sep, value = part.partition(":")
        if not sep:
            raise VerifyError(f"invalid flow mapping {raw!r}")
        mapping[key.strip()] = _scalar(value)
    return mapping


def _lines(text: str) -> list[tuple[int, str]]:
    lines = []
    for raw in text.splitlines():
        clean = _strip_comment(raw).rstrip()
        if not clean.strip():
            continue
        lines.append((len(clean) - len(clean.lstrip(" ")), clean.strip()))
    return lines


def _block(lines: list[tuple[int, str]], name: str) -> tuple[str, list[tuple[int, str]]]:
    for index, (indent, text) in enumerate(lines):
        if indent == 0 and (text == f"{name}:" or text.startswith(f"{name}:")):
            rest = text[len(name) + 1 :].strip()
            end = index + 1
            while end < len(lines) and lines[end][0] > 0:
                end += 1
            return rest, lines[index + 1 : end]
    return "", []


def _parse_map(block: list[tuple[int, str]]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    index = 0
    while index < len(block):
        indent, text = block[index]
        index += 1
        if ":" not in text:
            continue
        key, _, raw = text.partition(":")
        key = key.strip()
        value = raw.strip()
        if value:
            mapping[key] = _scalar(value)
            continue
        end = index
        while end < len(block) and block[end][0] > indent:
            end += 1
        nested = block[index:end]
        index = end
        if nested:
            for subkey, subvalue in _parse_map(nested).items():
                mapping[f"{key}.{subkey}"] = subvalue
        else:
            mapping[key] = ""
    return mapping


def _parse_components(block: list[tuple[int, str]]) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    base = 0
    index = 0
    while index < len(block):
        indent, text = block[index]
        if text == "-" or text.startswith("- "):
            if current is not None:
                entries.append(current)
            current = {"verify": {}}
            base = indent
            body = text[1:].strip()
            if body:
                key, sep, raw = body.partition(":")
                if sep and key.strip() != "verify":
                    current[key.strip()] = _scalar(raw)
            index += 1
            continue
        if current is not None and indent == base + 2 and ":" in text:
            key, _, raw = text.partition(":")
            key = key.strip()
            if key == "verify":
                flow = _flow_map(raw)
                if flow is not None:
                    current["verify"] = flow
                    index += 1
                else:
                    end = index + 1
                    while end < len(block) and block[end][0] > indent:
                        end += 1
                    current["verify"] = _parse_map(block[index + 1:end])
                    index = end
                continue
            current[key] = _scalar(raw)
        index += 1
    if current is not None:
        entries.append(current)
    return entries


def load_profile(root: Path) -> tuple[dict[str, str], list[dict]]:
    # Nested Maven options (`maven.reactor`, `maven.formatter`) are flattened so a component overrides them key by key.
    path = root / PROFILE
    if not path.exists():
        raise VerifyError(f"{PROFILE}: missing")
    lines = _lines(path.read_text())
    verify_rest, verify_block = _block(lines, "verify")
    if verify_rest:
        flow = _flow_map(verify_rest)
        if flow is None:
            raise VerifyError(f"{PROFILE}: verify must be a mapping")
        verify = flow
    else:
        verify = _parse_map(verify_block)
    _, component_block = _block(lines, "components")
    return verify, _parse_components(component_block)


def expand(value: str, env: dict[str, str] | None = None) -> str:
    environment = os.environ if env is None else env

    def replace(match: re.Match) -> str:
        name = match.group(1)
        resolved = environment.get(name, "")
        if not resolved:
            raise VerifyError(f"${{{name}}} is not set in the environment")
        return resolved

    return VARIABLE.sub(replace, value)


def test_classes(tests: list[str]) -> list[str]:
    classes = []
    for test in tests:
        name = PurePosixPath(test).name
        if name.endswith((".java", ".kt")):
            name = name.rsplit(".", 1)[0]
        if not name:
            raise VerifyError(f"empty test name from {test!r}")
        classes.append(name)
    return classes


def _normalize(path: str) -> str:
    value = PurePosixPath(path).as_posix()
    return "" if value == "." else value


def _wrapper(root: Path, directory: str) -> str:
    if directory and (root / directory / "mvnw").is_file():
        return f"./{(PurePosixPath(directory) / 'mvnw').as_posix()}"
    if (root / "mvnw").is_file():
        return "./mvnw"
    return "mvn"


def _module_path(path: str, reactor_root: str) -> str:
    component = _normalize(path)
    if not reactor_root:
        return component
    if component == reactor_root:
        return ""
    prefix = reactor_root + "/"
    if component.startswith(prefix):
        return component[len(prefix):]
    raise VerifyError(f"component path {path!r} is not under reactor {reactor_root!r}")


def maven_argv(root: Path, path: str, mode: str, tests: list[str], offline: bool,
               reactor: str = "", formatter: str = "spotless") -> list[str]:
    in_reactor = bool(reactor)
    reactor_root = _normalize(reactor) if in_reactor else ""
    component = _normalize(path)
    module = _module_path(path, reactor_root) if in_reactor else ""
    argv = [_wrapper(root, reactor_root if in_reactor else component), "-B", "-ntp"]
    if offline:
        argv.append("-o")
    if mode in ("compile", "fast"):
        argv.append("-Pfast")
    if in_reactor:
        if reactor_root:
            argv.extend(["-f", (PurePosixPath(reactor_root) / "pom.xml").as_posix()])
        if module:
            argv.extend(["-pl", module])
            if mode != "format":
                argv.append("-am")
    elif component:
        argv.extend(["-f", (PurePosixPath(component) / "pom.xml").as_posix()])
    if mode == "fast":
        if not tests:
            raise VerifyError("fast needs at least one test file (--tests)")
        argv.extend(["test", f"-Dtest={','.join(test_classes(tests))}", "-DfailIfNoTests=false"])
        if in_reactor:
            argv.append("-Dsurefire.failIfNoSpecifiedTests=false")
    elif mode == "format":
        goals = MAVEN_FORMATTERS.get(formatter)
        if goals is None:
            raise VerifyError(
                f"unsupported verify.maven.formatter {formatter!r} "
                f"(supported: {', '.join(sorted(MAVEN_FORMATTERS))})"
            )
        argv.extend(goals)
    else:
        argv.extend(MAVEN_COMMANDS[mode])
    return argv


def run(argv, root: Path, shell: bool = False) -> tuple[int, str]:
    try:
        process = subprocess.Popen(argv, cwd=root, shell=shell, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True)
    except OSError as error:
        raise VerifyError(f"cannot run {argv!r}: {error}") from error
    lines: list[str] = []
    assert process.stdout is not None
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        lines.append(line)
    return process.wait(), "".join(lines)


def retry_delay(output: str, attempt: int) -> int:
    match = RETRY_AFTER.search(output)
    if match:
        return int(match.group(1))
    return RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]


def run_online(argv, root: Path, shell: bool = False) -> int:
    attempts = len(RETRY_DELAYS) + 1
    for attempt in range(attempts):
        code, output = run(argv, root, shell=shell)
        if code == 0 or attempt == attempts - 1 or not RATE_LIMITED.search(output):
            return code
        delay = retry_delay(output, attempt)
        print(f"verify: HTTP 429, retrying in {delay}s", file=sys.stderr, flush=True)
        if delay:
            time.sleep(delay)
    return 1


def execute(args) -> int:
    root = Path(args.root).resolve()
    profile_verify, components = load_profile(root)
    found = next((item for item in components if item.get("name") == args.component), None)
    if found is None:
        raise VerifyError(f"unknown component {args.component!r}")
    path = expand(found.get("path", "")).strip()
    if not path:
        raise VerifyError(f"component {args.component!r} has no path")
    effective = dict(profile_verify)
    effective.update(found.get("verify") or {})
    tool = expand(effective.get("tool", "")).strip()
    command = expand(effective.get(args.mode, "") or "").strip()
    if command:
        value = ",".join(test_classes(args.tests)) if tool == "maven" else ",".join(args.tests)
        command = command.replace("{path}", path).replace("{tests}", value)
        return run_online(command, root, shell=True)
    if not tool:
        raise VerifyError(f"component {args.component!r}: no verify.{args.mode} command and no verify.tool")
    if tool not in TOOLS:
        raise VerifyError(f"unsupported verify.tool {tool!r} (supported: {', '.join(sorted(TOOLS))})")
    reactor = expand(effective.get("maven.reactor", "") or "").strip()
    formatter = expand(effective.get("maven.formatter", "") or "").strip() or "spotless"
    if not args.online:
        code, output = run(
            maven_argv(root, path, args.mode, args.tests, offline=True, reactor=reactor, formatter=formatter), root
        )
        if code == 0 or not OFFLINE_MISS.search(output):
            return code
        print("verify: not in the offline cache, retrying online", file=sys.stderr, flush=True)
    return run_online(
        maven_argv(root, path, args.mode, args.tests, offline=False, reactor=reactor, formatter=formatter), root
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a component's verify mode from the project profile.")
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("component")
    parser.add_argument("--tests", action="append", default=[], help="a test file the change touches (fast)")
    parser.add_argument("--online", action="store_true", help="skip the offline attempt")
    parser.add_argument("--root", default=".", help="repository root (default: current directory)")
    args = parser.parse_args(argv)
    try:
        return execute(args)
    except VerifyError as error:
        print(f"verify: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
