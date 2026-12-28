"""The app and browser plumbing of the `bir-verify` and `bir-investigate` skills: set-up steps, sessions, screenshots.

The skill decides what to click; this script does the mechanical rest, so it is the same on every harness.
The browser is `playwright-cli` (the kit already installs it for the designer); a session is one entry in one
viewport. Credentials never pass through the agent: `open` reads them from the environment by name, writes them to a
private file `playwright-cli` substitutes (a field filled with a secret's NAME gets its value), and `close` deletes it.

    python3 ~/.bir/kit/scripts/app-run.py open --run DIR --session S --url URL [--device NAME | --size WxH]
        [--origin URL]... [--secret NAME]... [--state FILE] [--cookie NAME=ENV]... [--header NAME=ENV]...
    python3 ~/.bir/kit/scripts/app-run.py shot --run DIR --session S --out NAME [--format webp|jpeg] [--quality 75]
        [--scale 2] [--mask SELECTOR]...
    python3 ~/.bir/kit/scripts/app-run.py close --run DIR
    python3 ~/.bir/kit/scripts/app-run.py up --run DIR --name N --cwd DIR [--ready URL|tcp:PORT] [--timeout S] -- COMMAND
    python3 ~/.bir/kit/scripts/app-run.py exec --run DIR --name N --cwd DIR [--timeout S] -- COMMAND
    python3 ~/.bir/kit/scripts/app-run.py down --run DIR

The app runs on this machine, from a worktree of the commit being checked, behind the profile's set-up steps: `up`
starts a background step (its own process group, its output in `.private/logs/<name>.log`) and waits until `--ready`
answers (an HTTP response below 500, or a TCP connection); `exec` runs a one-shot step that must exit 0; `down` stops
every background step of the run and its children. A step that fails names its last log lines. The commands are the
profile's, passed as they are: this script runs what it is given and decides nothing.

A run folder holds `images/` and `.private/` (sessions, secrets, logs: never published). Standard library only.
"""

from __future__ import annotations

import argparse
import signal
import socket
import time
import urllib.error
import urllib.request
import base64
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

CLI = "playwright-cli"


class AppRunError(Exception):
    pass


# --- sessions --------------------------------------------------------------------------------------------------------


def origin(url: str) -> str:
    parts = urlsplit(url)
    if not parts.scheme or not parts.netloc:
        raise AppRunError(f"not an absolute URL: {url}")
    return f"{parts.scheme}://{parts.netloc}"


def _from_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise AppRunError(f"${{{name}}} is not set in the environment")
    return value


def _pairs(items: list[str], flag: str) -> list[tuple[str, str]]:
    pairs = []
    for item in items:
        key, sep, env = item.partition("=")
        if not sep or not key or not env:
            raise AppRunError(f"{flag} takes NAME=ENV, got {item!r}")
        pairs.append((key, env))
    return pairs


def session_config(url: str, origins: list[str], size: str | None, state: str | None,
                   cookies: list[tuple[str, str]], headers: list[tuple[str, str]], private: Path) -> dict:
    """The `playwright-cli` config of one session: isolated, held to the allowed origins, sized when no device."""
    allowed = sorted({origin(url), *(origin(o) for o in origins)})
    context: dict = {}
    if size:
        width, sep, height = size.lower().partition("x")
        if not sep or not width.isdigit() or not height.isdigit():
            raise AppRunError(f"--size takes WxH, got {size!r}")
        context["viewport"] = {"width": int(width), "height": int(height)}
    if headers:
        context["extraHTTPHeaders"] = {name: _from_env(env) for name, env in headers}
    if state or cookies:
        storage = json.loads(Path(state).read_text()) if state else {"cookies": [], "origins": []}
        host = urlsplit(url).hostname
        secure = urlsplit(url).scheme == "https"
        for name, env in cookies:
            storage.setdefault("cookies", []).append({
                "name": name, "value": _from_env(env), "domain": host, "path": "/", "expires": -1,
                "httpOnly": True, "secure": secure, "sameSite": "Lax",
            })
        merged = private / "state.json"
        _write_private(merged, json.dumps(storage))
        context["storageState"] = str(merged)
    return {"browser": {"isolated": True, "contextOptions": context}, "network": {"allowedOrigins": allowed}}


def _write_private(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(text)


def secrets_file(names: list[str]) -> str:
    """`NAME=value` lines for `playwright-cli`'s secrets file; values never leave this process but into the file."""
    lines = []
    for name in names:
        value = _from_env(name)
        if "\n" in value:
            raise AppRunError(f"${{{name}}} holds a newline")
        lines.append(f"{name}={value}")
    return "\n".join(lines) + ("\n" if lines else "")


def _cli(run: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    if not shutil.which(CLI):
        raise AppRunError(f"{CLI} is not installed: run `bir skills`")
    return subprocess.run([CLI, *args], cwd=run, capture_output=True, text=True, env={**os.environ, **(env or {})})


def open_session(args) -> int:
    run = Path(args.run).resolve()
    private = run / ".private" / args.session
    config = session_config(args.url, args.origin, args.size, args.state, _pairs(args.cookie, "--cookie"),
                            _pairs(args.header, "--header"), private)
    _write_private(private / "config.json", json.dumps(config, indent=2))
    env = {}
    if args.secret:
        _write_private(private / "secrets.env", secrets_file(args.secret))
        env["PLAYWRIGHT_MCP_SECRETS_FILE"] = str(private / "secrets.env")
    if args.device:
        env["PLAYWRIGHT_MCP_DEVICE"] = args.device
    result = _cli(run, f"-s={args.session}", "open", args.url, f"--config={private / 'config.json'}", env=env)
    if result.returncode:
        raise AppRunError(f"{CLI} open failed: {result.stderr.strip() or result.stdout.strip()}")
    print(f"session {args.session} open on {args.url}; allowed origins: {', '.join(config['network']['allowedOrigins'])}")
    return 0


# The screenshot is taken by Playwright (masking the selectors), then re-encoded by the browser itself in a blank page
# of the same context: canvas encodes WebP and JPEG, and resizes to the target pixel ratio, with no image library here.
SHOT_CODE = """async page => {
  const mask = %(mask)s.map(s => page.locator(s));
  const png = await page.screenshot({ type: 'png', mask });
  const ratio = await page.evaluate(() => window.devicePixelRatio);
  const blank = await page.context().newPage();
  try {
    return await blank.evaluate(async ([b64, type, quality, factor]) => {
      const img = new Image();
      img.src = 'data:image/png;base64,' + b64;
      await img.decode();
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(img.width * factor);
      canvas.height = Math.round(img.height * factor);
      canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL(type, quality);
    }, [png.toString('base64'), %(type)s, %(quality)s, Math.min(1, %(scale)s / ratio)]);
  } finally {
    await blank.close();
  }
}"""


def shot_code(fmt: str, quality: int, scale: float, masks: list[str]) -> str:
    if fmt not in ("webp", "jpeg"):
        raise AppRunError(f"--format is webp or jpeg, got {fmt!r}")
    return SHOT_CODE % {"mask": json.dumps(masks), "type": json.dumps(f"image/{fmt}"), "quality": quality / 100,
                        "scale": scale}


def decode_data_url(raw: str, fmt: str) -> bytes:
    text = raw.strip()
    if text.startswith('"'):
        text = json.loads(text)
    prefix = f"data:image/{fmt};base64,"
    if not text.startswith(prefix):
        # A browser without the encoder falls back to PNG: say so rather than save a mislabelled file.
        raise AppRunError(f"the browser did not encode {fmt}: {text[:40]!r}")
    return base64.b64decode(text[len(prefix):])


def shot(args) -> int:
    run = Path(args.run).resolve()
    name = Path(args.out).name
    if not name.endswith(f".{args.format}"):
        name = f"{name}.{args.format}"
    result = _cli(run, "--raw", f"-s={args.session}", "run-code", shot_code(args.format, args.quality, args.scale, args.mask))
    if result.returncode:
        raise AppRunError(f"{CLI} screenshot failed: {result.stderr.strip() or result.stdout.strip()}")
    data = decode_data_url(result.stdout, args.format)
    (run / "images").mkdir(parents=True, exist_ok=True)
    (run / "images" / name).write_bytes(data)
    print(f"images/{name} ({len(data) // 1024} KB)")
    return 0


def close(args) -> int:
    run = Path(args.run).resolve()
    private = run / ".private"
    sessions = [p.name for p in private.iterdir() if p.is_dir()] if private.exists() else []
    for session in sessions:
        _cli(run, f"-s={session}", "close")
        for leftover in ("secrets.env", "state.json", "config.json"):
            (private / session / leftover).unlink(missing_ok=True)
    print(f"closed {len(sessions)} session(s); secrets and session state deleted")
    return 0


# --- the local set-up and tear-down -----------------------------------------------------------------------------------

TAIL = 20  # the log lines a failed step names


def _steps_file(run: Path) -> Path:
    return run / ".private" / "steps.json"


def _steps(run: Path) -> list[dict]:
    path = _steps_file(run)
    return json.loads(path.read_text()) if path.exists() else []


def _save_steps(run: Path, steps: list[dict]) -> None:
    _write_private(_steps_file(run), json.dumps(steps, indent=2))


def _log(run: Path, name: str) -> Path:
    if not name or "/" in name or name.startswith("."):
        raise AppRunError(f"not a step name: {name!r}")
    path = run / ".private" / "logs" / f"{name}.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _tail(path: Path) -> str:
    lines = path.read_text(errors="replace").splitlines() if path.exists() else []
    return "\n".join(lines[-TAIL:]) or "(no output)"


def _command(parts: list[str]) -> str:
    command = " ".join(parts[1:] if parts and parts[0] == "--" else parts).strip()
    if not command:
        raise AppRunError("no command given after --")
    return command


def _answers(ready: str) -> bool:
    if ready.startswith("tcp:"):
        try:
            with socket.create_connection(("127.0.0.1", int(ready[4:])), timeout=1):
                return True
        except OSError:
            return False
    try:
        with urllib.request.urlopen(ready, timeout=2):
            return True
    except urllib.error.HTTPError as error:
        return error.code < 500
    except (urllib.error.URLError, OSError, ValueError):
        return False


def _stop(pid: int, grace: float = 5) -> None:
    """SIGTERM to the step's process group, then SIGKILL once the grace is over."""
    for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 1)):
        try:
            os.killpg(pid, sig)
        except (ProcessLookupError, PermissionError):
            return
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline:
            try:
                os.killpg(pid, 0)
            except (ProcessLookupError, PermissionError):
                return
            try:
                os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                pass
            time.sleep(0.1)


def up(args) -> int:
    run = Path(args.run).resolve()
    cwd = Path(args.cwd).resolve()
    if not cwd.is_dir():
        raise AppRunError(f"no such worktree: {cwd}")
    command = _command(args.step)
    log = _log(run, args.name)
    with open(log, "ab") as out:
        process = subprocess.Popen(["bash", "-c", command], cwd=cwd, stdout=out, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, start_new_session=True)
    _save_steps(run, _steps(run) + [{"name": args.name, "pid": process.pid, "command": command}])
    if not args.ready:
        print(f"{args.name} started (pid {process.pid}); log {log}")
        return 0
    deadline = time.monotonic() + float(args.timeout)
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AppRunError(f"{args.name} exited ({process.returncode}) before it was ready:\n{_tail(log)}")
        if _answers(args.ready):
            print(f"{args.name} ready on {args.ready} (pid {process.pid}); log {log}")
            return 0
        time.sleep(0.5)
    _stop(process.pid)
    raise AppRunError(f"{args.name} was not ready on {args.ready} after {args.timeout}s:\n{_tail(log)}")


def exec_step(args) -> int:
    run = Path(args.run).resolve()
    cwd = Path(args.cwd).resolve()
    if not cwd.is_dir():
        raise AppRunError(f"no such worktree: {cwd}")
    command = _command(args.step)
    log = _log(run, args.name)
    with open(log, "ab") as out:
        try:
            result = subprocess.run(["bash", "-c", command], cwd=cwd, stdout=out, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, timeout=float(args.timeout), start_new_session=True)
        except subprocess.TimeoutExpired:
            raise AppRunError(f"{args.name} did not finish in {args.timeout}s:\n{_tail(log)}") from None
    if result.returncode:
        raise AppRunError(f"{args.name} exited ({result.returncode}):\n{_tail(log)}")
    print(f"{args.name} done; log {log}")
    return 0


def down(args) -> int:
    run = Path(args.run).resolve()
    steps = _steps(run)
    for step in reversed(steps):
        _stop(step["pid"])
    if steps or _steps_file(run).exists():
        _save_steps(run, [])
    print(f"stopped {len(steps)} step(s)")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="The app and browser plumbing of verify and investigate.")
    sub = parser.add_subparsers(dest="command", required=True)
    o = sub.add_parser("open")
    o.add_argument("--run", required=True)
    o.add_argument("--session", required=True)
    o.add_argument("--url", required=True)
    device = o.add_mutually_exclusive_group()
    device.add_argument("--device")
    device.add_argument("--size")
    o.add_argument("--origin", action="append", default=[])
    o.add_argument("--secret", action="append", default=[])
    o.add_argument("--state")
    o.add_argument("--cookie", action="append", default=[])
    o.add_argument("--header", action="append", default=[])
    s = sub.add_parser("shot")
    s.add_argument("--run", required=True)
    s.add_argument("--session", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--format", default="webp")
    s.add_argument("--quality", type=int, default=75)
    s.add_argument("--scale", type=float, default=2)
    s.add_argument("--mask", action="append", default=[])
    c = sub.add_parser("close")
    c.add_argument("--run", required=True)
    for name in ("up", "exec"):
        step = sub.add_parser(name)
        step.add_argument("--run", required=True)
        step.add_argument("--name", required=True)
        step.add_argument("--cwd", required=True, help="the worktree of the commit being checked")
        if name == "up":
            step.add_argument("--ready", help="an http(s) URL, or tcp:PORT on this machine")
        step.add_argument("--timeout", type=float, default=120 if name == "up" else 600)
        step.add_argument("step", nargs=argparse.REMAINDER, help="-- then the profile's command")
    d = sub.add_parser("down")
    d.add_argument("--run", required=True)
    args = parser.parse_args(argv)
    handlers = {"open": open_session, "shot": shot, "close": close, "up": up, "exec": exec_step, "down": down}
    try:
        return handlers[args.command](args)
    except AppRunError as error:
        print(f"app-run: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
