"""The presenter's plumbing: browser sessions, screenshots, the demo comment and contact sheet, and the demo storage.

The presenter agent decides what to click; this script does the mechanical rest, so it is the same on every harness.
The browser is `playwright-cli` (the kit already installs it for the designer); a session is one entry in one
viewport. Credentials never pass through the agent: `open` reads them from the environment by name, writes them to a
private file `playwright-cli` substitutes (a field filled with a secret's NAME gets its value), and `close` deletes it.

    python3 ~/.bir/kit/scripts/demo.py open --run DIR --session S --url URL [--device NAME | --size WxH]
        [--origin URL]... [--secret NAME]... [--state FILE] [--cookie NAME=ENV]... [--header NAME=ENV]...
    python3 ~/.bir/kit/scripts/demo.py shot --run DIR --session S --out NAME [--format webp|jpeg] [--quality 75]
        [--scale 2] [--mask SELECTOR]...
    python3 ~/.bir/kit/scripts/demo.py prototype --run DIR --session S --ref REF --page PATH --out NAME
        [--device NAME | --size WxH] [--format webp|jpeg] [--quality 75] [--scale 2]
    python3 ~/.bir/kit/scripts/demo.py close --run DIR
    python3 ~/.bir/kit/scripts/demo.py render --run DIR [--base URL]
    python3 ~/.bir/kit/scripts/demo.py publish --run DIR --repo OWNER/NAME --branch B [--remote URL]
    python3 ~/.bir/kit/scripts/demo.py list --repo OWNER/NAME --branch B [--remote URL]
    python3 ~/.bir/kit/scripts/demo.py prune --repo OWNER/NAME --branch B --drop STORY... [--remote URL]

A run folder holds `manifest.json` (the presenter writes it), `images/`, `comment.md` and `index.html` (`render`
writes them) and `.private/` (sessions, secrets, logs: never published). The storage is a branch of a GitHub
repository, the code repository's orphan `demo` branch by default: `<story>/<target>/<run>/<file>`. `publish` adds a
commit and replaces the story's older run for that target; `prune` rewrites the branch as one commit without the
stories it drops, and is the only command that force-pushes, and only that branch. Standard library only.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import functools
import http.server
from pathlib import Path
from urllib.parse import urlsplit

CLI = "playwright-cli"
FOOTER_MARKER = "bir-demo"


class DemoError(Exception):
    pass


# --- sessions --------------------------------------------------------------------------------------------------------


def origin(url: str) -> str:
    parts = urlsplit(url)
    if not parts.scheme or not parts.netloc:
        raise DemoError(f"not an absolute URL: {url}")
    return f"{parts.scheme}://{parts.netloc}"


def _from_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise DemoError(f"${{{name}}} is not set in the environment")
    return value


def _pairs(items: list[str], flag: str) -> list[tuple[str, str]]:
    pairs = []
    for item in items:
        key, sep, env = item.partition("=")
        if not sep or not key or not env:
            raise DemoError(f"{flag} takes NAME=ENV, got {item!r}")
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
            raise DemoError(f"--size takes WxH, got {size!r}")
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
            raise DemoError(f"${{{name}}} holds a newline")
        lines.append(f"{name}={value}")
    return "\n".join(lines) + ("\n" if lines else "")


def _cli(run: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    if not shutil.which(CLI):
        raise DemoError(f"{CLI} is not installed: run `bir skills`")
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
        raise DemoError(f"{CLI} open failed: {result.stderr.strip() or result.stdout.strip()}")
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
        raise DemoError(f"--format is webp or jpeg, got {fmt!r}")
    return SHOT_CODE % {"mask": json.dumps(masks), "type": json.dumps(f"image/{fmt}"), "quality": quality / 100,
                        "scale": scale}


def decode_data_url(raw: str, fmt: str) -> bytes:
    text = raw.strip()
    if text.startswith('"'):
        text = json.loads(text)
    prefix = f"data:image/{fmt};base64,"
    if not text.startswith(prefix):
        # A browser without the encoder falls back to PNG: say so rather than save a mislabelled file.
        raise DemoError(f"the browser did not encode {fmt}: {text[:40]!r}")
    return base64.b64decode(text[len(prefix):])


def shot(args) -> int:
    run = Path(args.run).resolve()
    name = Path(args.out).name
    if not name.endswith(f".{args.format}"):
        name = f"{name}.{args.format}"
    result = _cli(run, "--raw", f"-s={args.session}", "run-code", shot_code(args.format, args.quality, args.scale, args.mask))
    if result.returncode:
        raise DemoError(f"{CLI} screenshot failed: {result.stderr.strip() or result.stdout.strip()}")
    data = decode_data_url(result.stdout, args.format)
    (run / "images").mkdir(parents=True, exist_ok=True)
    (run / "images" / name).write_bytes(data)
    print(f"images/{name} ({len(data) // 1024} KB)")
    return 0


def prototype(args) -> int:
    """Screenshot one approved prototype page as it was at REF, in the same viewport: the page is served on
    localhost from a scratch copy (Playwright refuses file: URLs), then the session and the server stop."""
    run = Path(args.run).resolve()
    page = args.page.lstrip("/")
    folder = run / ".private" / "prototype"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    top = page.split("/")[0]
    archive = subprocess.run(["git", "archive", "--format=tar", args.ref, "--", top], capture_output=True)
    if archive.returncode:
        raise DemoError(f"git archive {args.ref} {top} failed: {archive.stderr.decode().strip()}")
    unpacked = subprocess.run(["tar", "-x", "-C", str(folder)], input=archive.stdout, capture_output=True)
    if unpacked.returncode or not (folder / page).is_file():
        raise DemoError(f"{page} is not a file at {args.ref}")
    handler = functools.partial(_QuietHandler, directory=str(folder))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/{page}"
        open_session(argparse.Namespace(run=str(run), session=args.session, url=url, device=args.device,
                                        size=args.size, origin=[], secret=[], state=None, cookie=[], header=[]))
        try:
            shot(argparse.Namespace(run=str(run), session=args.session, out=args.out, format=args.format,
                                    quality=args.quality, scale=args.scale, mask=[]))
        finally:
            _cli(run, f"-s={args.session}", "close")
    finally:
        server.shutdown()
        shutil.rmtree(folder, ignore_errors=True)
    return 0


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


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


# --- the comment and the contact sheet -------------------------------------------------------------------------------


def display_width(css_width: int | None) -> int:
    if css_width is None or css_width < 600:
        return 220
    return 280 if css_width < 1000 else 360


def _image_url(base: str | None, story: int, target: str, run: str, name: str) -> str:
    if base is None:
        return f"images/{name}"
    return f"{base}/{story}/{target}/{run}/{name}?raw=true"


def _cell(manifest: dict, base: str | None, name: str | None, viewport: dict) -> str:
    if not name:
        return "—"
    url = _image_url(base, manifest["story"], manifest["target"], manifest["run"], name)
    return f'<img src="{url}" width="{display_width(viewport.get("width"))}">'


def header_lines(manifest: dict) -> list[str]:
    where = manifest["target"] + (", mocked backend" if manifest.get("mocked") else "")
    at = f"`{manifest['commit'][:7]}`" if manifest.get("commit") else "commit not verified"
    viewports = ", ".join(v["name"] for v in manifest["viewports"])
    lines = [
        f"## Demo — #{manifest['story']} {manifest['title']}",
        f"{where} · {manifest['url']} @ {at} · {viewports}",
        "",
        "> A walkthrough, not a verification: run each script yourself and tick the checklist.",
    ]
    if manifest.get("kept_days") is not None:
        lines.append(f"> Images are kept {manifest['kept_days']} days after the story is done.")
    return lines


def render_comment(manifest: dict, base: str | None) -> str:
    viewports = manifest["viewports"]
    lines = header_lines(manifest)
    for entry in manifest["entries"]:
        failures = entry.get("replay_failures") or {}
        lines += ["", f"### {entry['ac']} — {entry['title']}" + (f" · as {entry['as']}" if entry.get("as") else "")]
        for viewport in viewports:  # the primary first: the manifest lists it first
            if viewport["name"] in failures:
                lines.append(f"**Couldn't replay on {viewport['name']}** at {failures[viewport['name']]}: "
                             "see its last screenshot.")
        lines += ["", "| Step | " + " | ".join(v["name"] for v in viewports) + " |",
                  "|---|" + "---|" * len(viewports)]
        for number, step in enumerate(entry.get("steps", []), 1):
            shots = step.get("shots") or {}
            cells = [_cell(manifest, base, shots.get(v["name"]), v) for v in viewports]
            lines.append(f"| {number}. {_md(step['text'])} | " + " | ".join(cells) + " |")
        expect = "<br>".join(_md(e) for e in entry.get("expect", []))
        final = entry.get("final") or {}
        lines.append(f"| **Expect:** {expect} | " + " | ".join(
            _cell(manifest, base, final.get(v["name"]), v) for v in viewports) + " |")
        prototype = entry.get("prototype") or {}
        if prototype:
            lines.append("| Prototype | " + " | ".join(
                _cell(manifest, base, prototype.get(v["name"]), v) for v in viewports) + " |")
    skipped = manifest.get("skipped") or []
    if skipped:
        lines += ["", "Not replayed: " + "; ".join(_md(s) for s in skipped) + "."]
    lines += ["", f"<!-- {FOOTER_MARKER} story={manifest['story']} target={manifest['target']} run={manifest['run']} -->"]
    if manifest.get("footer"):
        lines += ["", manifest["footer"]]
    return "\n".join(lines) + "\n"


def _md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render_index(manifest: dict) -> str:
    viewports = manifest["viewports"]
    head = "".join(f"<th>{html.escape(v['name'])}</th>" for v in viewports)

    def cell(name, viewport):
        if not name:
            return "<td class=none>—</td>"
        return f'<td><img src="images/{html.escape(name)}" width="{display_width(viewport.get("width"))}"></td>'

    sections = []
    for entry in manifest["entries"]:
        failures = entry.get("replay_failures") or {}
        rows = []
        for number, step in enumerate(entry.get("steps", []), 1):
            shots = step.get("shots") or {}
            rows.append(f"<tr><th>{number}. {html.escape(step['text'])}</th>"
                        + "".join(cell(shots.get(v["name"]), v) for v in viewports) + "</tr>")
        final = entry.get("final") or {}
        expect = "<br>".join(html.escape(e) for e in entry.get("expect", []))
        rows.append(f"<tr class=expect><th>Expect: {expect}</th>"
                    + "".join(cell(final.get(v["name"]), v) for v in viewports) + "</tr>")
        prototype = entry.get("prototype") or {}
        if prototype:
            rows.append("<tr><th>Prototype</th>" + "".join(cell(prototype.get(v["name"]), v) for v in viewports) + "</tr>")
        notes = "".join(f"<p class=fail>Couldn't replay on {html.escape(v['name'])} at "
                        f"{html.escape(failures[v['name']])}</p>" for v in viewports if v["name"] in failures)
        sections.append(f"<h2>{html.escape(entry['ac'])} — {html.escape(entry['title'])}</h2>{notes}"
                        f"<table><tr><th>Step</th>{head}</tr>{''.join(rows)}</table>")
    title = html.escape(f"Demo — #{manifest['story']} {manifest['title']}")
    meta = html.escape(header_lines(manifest)[1])
    return (f"<!DOCTYPE html><html lang=en><meta charset=utf-8><title>{title}</title><style>"
            "body{font:15px/1.45 system-ui,sans-serif;margin:2rem;color:#1a1a1a}"
            "table{border-collapse:collapse;margin-bottom:2rem}th,td{border:1px solid #ddd;padding:.5rem;"
            "vertical-align:top;text-align:left}th{max-width:16rem;font-weight:500}.expect th{font-weight:600}"
            ".fail{color:#a40000}.none{color:#888;text-align:center}.note{background:#f4f4f4;padding:.6rem 1rem}"
            f"</style><h1>{title}</h1><p>{meta}</p><p class=note>A walkthrough, not a verification: run each script "
            f"yourself and tick the checklist.</p>{''.join(sections)}</html>\n")


def load_manifest(run: Path) -> dict:
    try:
        manifest = json.loads((run / "manifest.json").read_text())
    except (OSError, ValueError) as error:
        raise DemoError(f"{run / 'manifest.json'}: {error}")
    for key in ("story", "title", "target", "run", "url", "viewports", "entries"):
        if key not in manifest:
            raise DemoError(f"manifest.json: missing {key!r}")
    return manifest


def render(args) -> int:
    run = Path(args.run).resolve()
    manifest = load_manifest(run)
    missing = sorted(_referenced(manifest) - {p.name for p in (run / "images").glob("*")})
    if missing:
        raise DemoError(f"manifest.json names images that are not in images/: {', '.join(missing)}")
    (run / "comment.md").write_text(render_comment(manifest, args.base))
    (run / "index.html").write_text(render_index(manifest))
    print(f"{run / 'comment.md'}\n{run / 'index.html'}")
    return 0


def _referenced(manifest: dict) -> set[str]:
    names = set()
    for entry in manifest["entries"]:
        for step in entry.get("steps", []):
            names.update(n for n in (step.get("shots") or {}).values() if n)
        for key in ("final", "prototype"):
            names.update(n for n in (entry.get(key) or {}).values() if n)
    return names


# --- the storage -----------------------------------------------------------------------------------------------------


def _git(work: Path, *args: str, env: dict | None = None, check: bool = True,
         stdin: str | None = None) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=work, capture_output=True, text=True, input=stdin,
                            env={**os.environ, **(env or {})})
    if check and result.returncode:
        raise DemoError(f"git {' '.join(args[:2])} failed: {result.stderr.strip()}")
    return result


def _remote(args) -> str:
    return args.remote or f"https://github.com/{args.repo}.git"


def _fetch(work: Path, remote: str, branch: str) -> str | None:
    """A scratch bare repository holding the branch's tip, or None when the branch does not exist yet."""
    _git(work, "init", "--quiet", "--bare")
    listed = _git(work, "ls-remote", "--heads", remote, branch).stdout.strip()
    if not listed:
        return None
    _git(work, "fetch", "--quiet", "--depth=1", remote, f"refs/heads/{branch}")
    return _git(work, "rev-parse", "FETCH_HEAD").stdout.strip()


OWNER_TRAILER = "AI-Agent: presenter"


def _owned(work: Path, tip: str | None, branch: str) -> None:
    """The branch is the presenter's: its tip was written by it. Anything else is someone's branch, never rewritten."""
    if tip and OWNER_TRAILER not in _git(work, "log", "-1", "--format=%B", tip).stdout:
        raise DemoError(f"{branch} exists and was not written by the presenter (no {OWNER_TRAILER!r} trailer on its "
                        "tip): name another branch in demo.storage.branch, or move that one")


def _identity(work: Path) -> dict:
    env = {}
    for key, var in (("user.name", "GIT_AUTHOR_NAME"), ("user.email", "GIT_AUTHOR_EMAIL")):
        value = subprocess.run(["git", "config", key], capture_output=True, text=True).stdout.strip()
        if value:
            env[var] = value
            env[var.replace("AUTHOR", "COMMITTER")] = value
    return env


def _stories(work: Path, tip: str | None) -> dict[str, list[str]]:
    if not tip:
        return {}
    paths = _git(work, "ls-tree", "-r", "--name-only", tip).stdout.split()
    stories: dict[str, set[str]] = {}
    for path in paths:
        parts = path.split("/")
        if len(parts) >= 4:
            stories.setdefault(parts[0], set()).add(f"{parts[1]}/{parts[2]}")
    return {story: sorted(runs) for story, runs in sorted(stories.items(), key=lambda item: item[0])}


def _entries(work: Path, tip: str | None) -> list[tuple[str, str, str]]:
    """(mode, blob, path) of every file on the tip."""
    if not tip:
        return []
    entries = []
    for line in _git(work, "ls-tree", "-r", tip).stdout.splitlines():
        meta, path = line.split("\t", 1)
        mode, _, blob = meta.split()
        entries.append((mode, blob, path))
    return entries


def _commit(work: Path, entries: list[tuple[str, str, str]], parent: str | None, message: str) -> str:
    """A commit of exactly these files, built in a scratch index: no checkout, no work tree."""
    env = {**_identity(work), "GIT_INDEX_FILE": str(work / "demo.index")}
    (work / "demo.index").unlink(missing_ok=True)
    _git(work, "read-tree", "--empty", env=env)
    if entries:
        _git(work, "update-index", "--index-info", env=env,
             stdin="".join(f"{mode} {blob}\t{path}\n" for mode, blob, path in entries))
    tree = _git(work, "write-tree", env=env).stdout.strip()
    return _git(work, "commit-tree", tree, *(["-p", parent] if parent else []), "-m", message, env=env).stdout.strip()


def publish(args) -> int:
    run = Path(args.run).resolve()
    manifest = load_manifest(run)
    if not (run / "comment.md").exists():
        raise DemoError("no comment.md: run `render` first")
    files = sorted(p for p in (run / "images").glob("*") if p.is_file()) + [run / "index.html"]
    remote = _remote(args)
    prefix = f"{manifest['story']}/{manifest['target']}"
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        for attempt in (1, 2):  # a publish racing another one is retried once, on the new tip
            tip = _fetch(work, remote, args.branch)
            _owned(work, tip, args.branch)
            entries = [e for e in _entries(work, tip) if not e[2].startswith(prefix + "/")]
            for file in files:
                blob = _git(work, "hash-object", "-w", str(file)).stdout.strip()
                entries.append(("100644", blob, f"{prefix}/{manifest['run']}/{file.name}"))
            message = f"demo: #{manifest['story']} {manifest['target']} {manifest['run']}\n\n{args.trailer or ''}".strip()
            commit = _commit(work, entries, tip, message)
            pushed = _git(work, "push", "--quiet", remote, f"{commit}:refs/heads/{args.branch}", check=False)
            if not pushed.returncode:
                break
            if attempt == 2:
                raise DemoError(f"push to {args.branch} refused: {pushed.stderr.strip()}")
    base = f"https://github.com/{args.repo}/blob/{args.branch}"
    print(base)
    return 0


def list_runs(args) -> int:
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        stories = _stories(work, _fetch(work, _remote(args), args.branch))
    print(json.dumps(stories))
    return 0


def prune(args) -> int:
    """Rewrite the branch as one commit without the dropped stories: their objects leave the branch's history."""
    drop = {str(story).lstrip("#") for story in args.drop}
    remote = _remote(args)
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        tip = _fetch(work, remote, args.branch)
        if not tip:
            print(f"{args.branch} does not exist: nothing to prune")
            return 0
        _owned(work, tip, args.branch)
        stories = _stories(work, tip)
        kept = [story for story in stories if story not in drop]
        entries = [e for e in _entries(work, tip) if e[2].split("/", 1)[0] in kept]
        message = f"demo: pruned {', '.join(sorted(drop & set(stories))) or 'nothing'}\n\n{args.trailer or ''}".strip()
        commit = _commit(work, entries, None, message)
        # Only this branch is ever rewritten: the refspec names it, and nothing else is pushed.
        _git(work, "push", "--quiet", remote, f"+{commit}:refs/heads/{args.branch}")
    print(json.dumps({"kept": kept, "dropped": sorted(drop & set(stories))}))
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="The presenter's demo plumbing.")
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
    pr = sub.add_parser("prototype")
    pr.add_argument("--run", required=True)
    pr.add_argument("--session", required=True)
    pr.add_argument("--ref", required=True)
    pr.add_argument("--page", required=True)
    pr.add_argument("--out", required=True)
    pdevice = pr.add_mutually_exclusive_group()
    pdevice.add_argument("--device")
    pdevice.add_argument("--size")
    pr.add_argument("--format", default="webp")
    pr.add_argument("--quality", type=int, default=75)
    pr.add_argument("--scale", type=float, default=2)
    c = sub.add_parser("close")
    c.add_argument("--run", required=True)
    r = sub.add_parser("render")
    r.add_argument("--run", required=True)
    r.add_argument("--base")
    for name in ("publish", "list", "prune"):
        command = sub.add_parser(name)
        command.add_argument("--repo", required=True)
        command.add_argument("--branch", required=True)
        command.add_argument("--remote")
        if name == "publish":
            command.add_argument("--run", required=True)
        if name == "prune":
            command.add_argument("--drop", nargs="+", required=True)
        if name != "list":
            command.add_argument("--trailer", help="the commit trailers the harness reference defines")
    args = parser.parse_args(argv)
    handlers = {"open": open_session, "shot": shot, "prototype": prototype, "close": close, "render": render, "publish": publish,
                "list": list_runs, "prune": prune}
    try:
        return handlers[args.command](args)
    except DemoError as error:
        print(f"demo: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
