"""The recorder of the `bir-demo` skill: plays a storyboard in an open browser session, and films it in one take.

The skill writes the storyboard and the user approves it; this script plays it the same way each time, so no pause of
the agent is in the video. The session is one `app-run.py open` opened and signed in, so no sign-in is filmed.
Its size decides the layout: a portrait one is shown on a phone, with the texts beside it.

    python3 ~/.bir/kit/scripts/demo-video.py check --storyboard FILE
    python3 ~/.bir/kit/scripts/demo-video.py rehearse --run DIR --session S --storyboard FILE [--mask SELECTOR]...
    python3 ~/.bir/kit/scripts/demo-video.py record --run DIR --session S --storyboard FILE [--mask SELECTOR]...
    python3 ~/.bir/kit/scripts/demo-video.py convert --run DIR
    python3 ~/.bir/kit/scripts/demo-video.py publish --file FILE --id ID -- COMMAND

`check` validates the storyboard and prints its length. `rehearse` plays it without the slides or the waits, and writes
`images/scene-<n>.jpeg` at the end of each scene. `record` writes `video/demo.webm`. `convert` writes `video/demo.mp4`
and the contact sheets `images/sheet-<n>.jpeg`; it needs `ffmpeg`. `publish` runs the profile's upload command and
prints the URL it returned.

A storyboard is data, never code:

    {"title": "...", "subtitle": "...", "note": "...",
     "scenes": [{"title": "...", "text": "...", "steps": [
        {"do": "goto", "path": "/travellers"},
        {"do": "fill", "label": "Name", "value": "Ada", "caption": "..."},
        {"do": "click", "role": "button", "name": "Save"},
        {"do": "see", "text": "Ada", "caption": "..."}]}],
     "closing": {"title": "...", "lines": ["..."]}}

A step names its element with one of `role` (and `name`), `label`, `text`, `testid` or `css`. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

CLI = "playwright-cli"
WIDTH, HEIGHT = 1920, 1080  # the video's; the app keeps the size its session was opened with
TARGETS = ("role", "label", "text", "testid", "css")
# Each action, and the field it needs beside its element. None: it needs no more.
ON_ELEMENT = {"click": None, "fill": "value", "select": "value", "check": None, "uncheck": None, "hover": None,
              "see": None}
ON_PAGE = {"goto": "path", "press": "key", "scroll": "by", "wait": "seconds"}
MAX_WAIT = 10


class DemoError(Exception):
    pass


# --- the storyboard --------------------------------------------------------------------------------------------------


def reading_ms(*texts: str) -> int:
    """How long a text stays on screen: 2 s, and 0.3 s a word, between 3 and 10 s."""
    words = sum(len(t.split()) for t in texts if t)
    return int(min(10, max(3, 2 + 0.3 * words)) * 1000)


def _text(node: dict, key: str, where: str, required: bool = False) -> str:
    value = node.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise DemoError(f"{where}: `{key}` is {'a required' if required else 'an optional'} text")
    return value


def _step(step: dict, where: str) -> dict:
    if not isinstance(step, dict):
        raise DemoError(f"{where}: a step is an object")
    do = step.get("do")
    if do not in ON_ELEMENT and do not in ON_PAGE:
        raise DemoError(f"{where}: unknown action {do!r} (allowed: {', '.join([*ON_ELEMENT, *ON_PAGE])})")
    needs = ON_ELEMENT.get(do) or ON_PAGE.get(do)
    allowed = {"do", "caption", *([needs] if needs else [])}
    if do in ON_ELEMENT:
        targets = [t for t in TARGETS if t in step]
        if len(targets) != 1:
            raise DemoError(f"{where}: `{do}` names its element with exactly one of {', '.join(TARGETS)}")
        _text(step, targets[0], where, required=True)
        allowed.add(targets[0])
        if targets[0] == "role":
            _text(step, "name", where)
            allowed.add("name")
    if unknown := sorted(set(step) - allowed):
        raise DemoError(f"{where}: `{do}` does not take {', '.join(unknown)}")
    if do in ("scroll", "wait"):
        value = step.get(needs)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise DemoError(f"{where}: `{needs}` is a number")
        if do == "wait" and not 0 < value <= MAX_WAIT:
            raise DemoError(f"{where}: `seconds` is above 0, and {MAX_WAIT} at most")
    elif needs:
        _text(step, needs, where, required=do != "fill")
    if do == "goto" and (not step["path"].startswith("/") or step["path"].startswith("//") or "\\" in step["path"]):
        raise DemoError(f"{where}: `path` starts with one `/`: a demo stays on the session's own site")
    caption = _text(step, "caption", where)
    return {**step, "hold": reading_ms(caption) if caption else 1200}


def load(path: str) -> dict:
    """The storyboard, checked, with the time each text stays on screen."""
    try:
        board = json.loads(Path(path).read_text())
    except (OSError, ValueError) as error:
        raise DemoError(f"cannot read the storyboard: {error}") from None
    if not isinstance(board, dict):
        raise DemoError("the storyboard is an object")
    if unknown := sorted(set(board) - {"title", "subtitle", "note", "scenes", "closing"}):
        raise DemoError(f"the storyboard does not take {', '.join(unknown)}")
    intro = [_text(board, "title", "storyboard", required=True), _text(board, "subtitle", "storyboard"),
             _text(board, "note", "storyboard")]
    scenes = board.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise DemoError("storyboard: `scenes` holds one scene or more")
    checked = []
    for number, scene in enumerate(scenes, 1):
        where = f"scene {number}"
        if not isinstance(scene, dict) or not isinstance(scene.get("steps"), list) or not scene["steps"]:
            raise DemoError(f"{where}: `steps` holds one step or more")
        title, text = _text(scene, "title", where, required=True), _text(scene, "text", where)
        checked.append({"title": title, "text": text, "hold": reading_ms(title, text),
                        "steps": [_step(s, f"{where}, step {n}") for n, s in enumerate(scene["steps"], 1)]})
    closing = board.get("closing")
    if not isinstance(closing, dict):
        raise DemoError("storyboard: `closing` is an object with a `title` and `lines`")
    lines = closing.get("lines", [])
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        raise DemoError("closing: `lines` is a list of texts")
    end = _text(closing, "title", "closing", required=True)
    return {"title": intro[0], "subtitle": intro[1], "note": intro[2], "hold": reading_ms(*intro), "scenes": checked,
            "closing": {"title": end, "lines": lines, "hold": reading_ms(end, *lines)}}


def length_s(board: dict) -> int:
    """About how long the video is: the texts and the pauses, and a second for each step's own action."""
    steps = [step for scene in board["scenes"] for step in scene["steps"]]
    held = board["hold"] + board["closing"]["hold"] + sum(s["hold"] for s in board["scenes"] + steps)
    waits = sum(step["seconds"] for step in steps if step["do"] == "wait")
    return round(held / 1000 + waits + len(steps))


# --- the take --------------------------------------------------------------------------------------------------------

# The page that is filmed. The app runs in its own page, and its picture is shown here: on a phone with the texts beside
# it, or on the whole frame with the caption below. So nothing is drawn on the app, whatever its policies allow, and a
# phone's narrow page is filmed large and sharp. Every text goes in as text, never as HTML.
STAGE = r"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=1920">
<style>
  * { box-sizing: border-box; margin: 0; }
  body { width: 1920px; height: 1080px; overflow: hidden; background: #e9edf4; color: #14213d;
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  #screen { position: absolute; overflow: hidden; background: #fff; }
  #screen img { display: block; width: 100%; height: 100%; }
  .phone #screen { border: 14px solid #14213d; border-radius: 52px; box-shadow: 0 24px 60px rgba(20, 33, 61, .3); }
  #cursor { position: absolute; left: 0; top: 0; width: 44px; height: 44px; margin: -22px 0 0 -22px; border-radius: 50%;
    background: rgba(255, 159, 28, .5); border: 3px solid #ff9f1c; opacity: 0;
    transition: transform .5s ease-in-out, opacity .2s; }
  .phone #texts { position: absolute; left: 140px; top: 0; bottom: 0; width: 860px; display: flex;
    flex-direction: column; justify-content: center; gap: 32px; }
  .phone #scene { font-size: 34px; font-weight: 600; color: #51607d; }
  .phone #caption { font-size: 60px; font-weight: 700; line-height: 1.2; }
  .wide #scene { display: none; }
  .wide #texts { position: absolute; left: 0; right: 0; bottom: 42px; display: flex; justify-content: center; }
  .wide #caption { background: rgba(20, 33, 61, .92); color: #fff; padding: 18px 36px; border-radius: 15px;
    font-size: 36px; max-width: 1500px; }
  .wide #caption:empty { display: none; }
  #slide { position: absolute; inset: 0; display: none; flex-direction: column; justify-content: center; gap: 30px;
    padding: 0 180px; background: #14213d; color: #fff; }
  #slide h1 { font-size: 78px; line-height: 1.15; }
  #slide p { font-size: 42px; line-height: 1.4; max-width: 1440px; }
  #slide .note { font-size: 30px; opacity: .8; }
</style>
<div id="screen"><img alt=""><div id="cursor"></div></div>
<div id="texts"><p id="scene"></p><p id="caption"></p></div>
<div id="slide"></div>
<script>
  const at = id => document.getElementById(id);
  let zoom = 1, shape = 1;
  window.stage = {
    layout({ width, height }) {
      const phone = width < height;
      shape = width / height;
      document.body.className = phone ? 'phone' : 'wide';
      zoom = phone ? Math.min(940 / height, 760 / width) : Math.min(1920 / width, 1080 / height);
      const edge = phone ? 28 : 0, w = width * zoom + edge, h = height * zoom + edge;
      Object.assign(at('screen').style, { width: `${w}px`, height: `${h}px`, top: `${(1080 - h) / 2}px`,
        left: `${phone ? 1460 - w / 2 : (1920 - w) / 2}px` });
    },
    async frame(data) {
      const next = new Image();
      next.src = `data:image/jpeg;base64,${data}`;
      await next.decode();
      const wrong = Math.abs(next.width / next.height / shape - 1) > 0.02;
      if (wrong) throw new Error(`the app's picture is ${next.width}x${next.height}, not its screen's shape`);
      document.querySelector('#screen img').replaceWith(next);
    },
    slide(title, lines, note) {
      const box = at('slide');
      box.replaceChildren();
      for (const [tag, name, text] of [['h1', '', title], ...lines.map(l => ['p', '', l]), ['p', 'note', note]]) {
        if (text) box.append(Object.assign(document.createElement(tag), { className: name, textContent: text }));
      }
      box.style.display = 'flex';
    },
    scene(title) {
      at('slide').style.display = 'none';
      at('scene').textContent = title;
      at('caption').textContent = '';
    },
    caption(text) { at('caption').textContent = text; },
    cursor(point) {
      const dot = at('cursor');
      dot.style.opacity = point ? 1 : 0;
      if (point) dot.style.transform = `translate(${point.x * zoom}px, ${point.y * zoom}px)`;
    },
  };
</script>"""

# Runs in every page and frame before its own scripts, so a masked element is never on screen unmasked.
MASK = r"""
(selectors => {
  if (!selectors.length || window.__birMask) return;
  window.__birMask = true;
  const sheet = new CSSStyleSheet();
  sheet.replaceSync(selectors.map(s => `${s} { filter: blur(10px) !important; }`).join('\n'));
  document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
})(%s)
"""

TAKE = r"""async page => {
  const { board, film, video, images, size, html, mask } = %s;
  let at = 'the start', stage, filming = false, pump, failed = 0;
  const hold = ms => page.waitForTimeout(film ? ms : 0);
  const show = (name, ...args) => film && stage.evaluate(([n, a]) => window.stage[n](...a), [name, args]);
  const find = s => (
    s.role ? page.getByRole(s.role, s.name ? { name: s.name } : {}) : s.label ? page.getByLabel(s.label)
      : s.testid ? page.getByTestId(s.testid) : s.css ? page.locator(s.css) : page.getByText(s.text));
  const reach = async target => {
    await target.waitFor({ state: 'visible', timeout: 15000 });
    await target.scrollIntoViewIfNeeded();
    const box = await target.boundingBox();
    if (!box || !film) return;
    await show('cursor', { x: box.x + box.width / 2, y: box.y + box.height / 2 });
    await hold(700);
  };
  const act = async s => {
    if (s.do === 'goto') return page.goto(await page.evaluate(() => location.origin) + s.path);
    if (s.do === 'press') return page.keyboard.press(s.key);
    if (s.do === 'scroll') return page.evaluate(by => window.scrollBy({ top: by, behavior: 'smooth' }), s.by);
    if (s.do === 'wait') return page.waitForTimeout(s.seconds * 1000);
    const target = find(s);
    if (s.do === 'see') { await target.waitFor({ state: 'visible', timeout: 15000 }); return target.scrollIntoViewIfNeeded(); }
    await reach(target);
    if (s.do === 'click') return target.click({ timeout: 15000 });
    if (s.do === 'select') return target.selectOption(s.value);
    if (s.do === 'check') return target.check();
    if (s.do === 'uncheck') return target.uncheck();
    if (s.do === 'hover') return target.hover();
    await target.fill('');
    return film ? target.pressSequentially(s.value, { delay: 60 }) : target.fill(s.value);
  };
  const settle = () => page.waitForLoadState('load', { timeout: 15000 });
  // The video shows the window's own surface, which the browser's toolbar makes shorter than the page: without this, the
  // bottom of the stage is a grey band. The toolbar's height differs by browser, so a frame tells it.
  const frameHeight = async () => {
    let done;
    const first = new Promise(resolve => { done = resolve; });
    await stage.screencast.start({ size: { width: size.width, height: size.height * 2 }, onFrame: f => done(f.data) });
    const jpeg = await Promise.race([first, stage.waitForTimeout(5000)]);
    await stage.screencast.stop();
    for (let i = 2; jpeg && i + 9 < jpeg.length; i += 2 + jpeg.readUInt16BE(i + 2)) {
      if (jpeg[i + 1] >= 0xc0 && jpeg[i + 1] <= 0xc2) {
        return Math.round(jpeg.readUInt16BE(i + 5) * size.width / jpeg.readUInt16BE(i + 7));
      }
    }
    throw new Error('the browser sent no frame to measure');
  };
  const fit = async () => {
    const cdp = await stage.context().newCDPSession(stage);
    let height = size.height, shown = 0;
    try {
      const { windowId } = await cdp.send('Browser.getWindowForTarget');
      // The window takes a moment to follow, so a measure can be the one before: correct it until it is right.
      for (let i = 0; i < 6; i += 1) {
        await cdp.send('Browser.setWindowBounds', { windowId, bounds: { width: size.width, height } });
        await stage.waitForTimeout(300);
        shown = await frameHeight();
        if (Math.abs(shown - size.height) <= 1) return;
        height += size.height - shown;
      }
    } finally {
      await cdp.detach();
    }
    throw new Error(`the window shows ${shown} px of ${size.height}`);
  };
  // Copies the app's picture to the stage until the end. A picture lost while a page loads is not an error.
  let frames = 0;
  const copy = async () => {
    const jpeg = await page.screenshot({ type: 'jpeg', quality: 85, caret: 'initial', timeout: 3000 });
    await show('frame', jpeg.toString('base64'));
    frames += 1;
  };
  const mirror = async () => {
    while (filming) {
      await copy().then(() => { failed = 0; }, () => { failed += 1; });
      await stage.waitForTimeout(failed ? 100 : 15);
    }
  };
  let started = 0;
  try {
    await page.addInitScript(mask);
    for (const frame of page.frames()) await frame.evaluate(mask);
    if (film) {
      at = 'the stage';
      stage = await page.context().newPage();
      await stage.setViewportSize(size);
      await stage.setContent(html);
      await show('layout', page.viewportSize());
      await fit();
      await copy();
      await show('slide', board.title, [board.subtitle], board.note);
      await stage.screencast.start({ path: video, size });
      filming = true;
      started = Date.now();
      frames = 0;
      pump = mirror();
      await hold(board.hold);
    }
    for (const [i, scene] of board.scenes.entries()) {
      at = `scene ${i + 1}`;
      await show('slide', scene.title, [scene.text], '');
      await hold(scene.hold);
      await show('cursor', null);
      await show('scene', scene.title);
      for (const [j, step] of scene.steps.entries()) {
        at = `scene ${i + 1}, step ${j + 1} (${step.do})`;
        if (step.caption) await show('caption', step.caption);
        await act(step);
        await settle();
        await hold(step.hold);
        if (failed > 20) throw new Error("the app's page sends no picture");
      }
      if (!film) await page.screenshot({ path: `${images}/scene-${i + 1}.jpeg`, type: 'jpeg', quality: 80 });
    }
    at = 'the closing';
    await show('slide', board.closing.title, board.closing.lines, '');
    await hold(board.closing.hold);
    return { ok: true, fps: film ? Math.round(frames * 1000 / (Date.now() - started)) : 0 };
  } catch (error) {
    return { ok: false, at, error: String(error.message || error).split('\n')[0] };
  } finally {
    if (filming) {
      filming = false;
      await pump;
      await stage.screencast.stop();
    }
    if (stage) await stage.close();
  }
}"""


def take_code(board: dict, run: Path, film: bool, masks: list[str]) -> str:
    return TAKE % json.dumps({
        "board": board, "film": film, "video": str(run / "video/demo.webm"), "images": str(run / "images"),
        "size": {"width": WIDTH, "height": HEIGHT}, "html": STAGE, "mask": MASK % json.dumps(masks)})


def play(args, film: bool) -> int:
    run = Path(args.run).resolve()
    board = load(args.storyboard)
    if not shutil.which(CLI):
        raise DemoError(f"{CLI} is not installed: run `bir skills`")
    for folder in ("images", "video", ".private"):
        (run / folder).mkdir(parents=True, exist_ok=True)
    video = run / "video/demo.webm"
    if film:
        for old in (video, video.with_suffix(".mp4")):
            old.unlink(missing_ok=True)
    code = run / ".private/take.js"
    code.write_text(take_code(board, run, film, args.mask))
    result = subprocess.run([CLI, "--raw", f"-s={args.session}", "run-code", f"--filename={code}"], cwd=run,
                            capture_output=True, text=True)
    code.unlink()
    try:
        outcome = json.loads(result.stdout)
    except ValueError:
        outcome = None
    if result.returncode or not isinstance(outcome, dict):
        raise DemoError(f"{CLI} failed: {result.stderr.strip() or result.stdout.strip()}")
    if not outcome.get("ok"):
        if film:
            video.unlink(missing_ok=True)
        raise DemoError(f"stopped at {outcome.get('at')}: {outcome.get('error')}")
    if not film:
        print(f"rehearsed {len(board['scenes'])} scene(s); see images/scene-<n>.jpeg")
        return 0
    if not video.exists() or not video.stat().st_size:
        raise DemoError("the browser wrote no video")
    print(f"{video} ({video.stat().st_size // 1024} KB; {outcome.get('fps')} pictures of the app a second)")
    return 0


def check(args) -> int:
    board = load(args.storyboard)
    seconds = length_s(board)
    print(f"{len(board['scenes'])} scene(s), about {seconds // 60} min {seconds % 60:02d} s")
    return 0


# --- the files ------------------------------------------------------------------------------------------------------


def _ffmpeg(*args: str) -> None:
    result = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, text=True,
                            stdin=subprocess.DEVNULL)
    if result.returncode:
        raise DemoError(f"ffmpeg failed: {result.stderr.strip()}")


def convert(args) -> int:
    run = Path(args.run).resolve()
    source, target = run / "video/demo.webm", run / "video/demo.mp4"
    if not source.exists():
        raise DemoError(f"no video to convert: {source}")
    if not shutil.which("ffmpeg"):
        raise DemoError("ffmpeg is not installed: the video stays a WebM")
    _ffmpeg("-i", str(source), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-movflags", "+faststart", "-an",
            str(target))
    (run / "images").mkdir(parents=True, exist_ok=True)
    for old in (run / "images").glob("sheet-*.jpeg"):
        old.unlink()
    _ffmpeg("-i", str(target), "-vf", "fps=1/2,scale=640:-1,tile=3x4", str(run / "images/sheet-%d.jpeg"))
    print(f"{target} ({target.stat().st_size // 1024} KB)")
    for sheet in sorted((run / "images").glob("sheet-*.jpeg")):
        print(sheet)
    return 0


def publish(args) -> int:
    """Run the profile's upload command, and print the URL on its last line."""
    video = Path(args.file).resolve()
    if not video.is_file():
        raise DemoError(f"no such video: {video}")
    command = " ".join(args.upload[1:] if args.upload[:1] == ["--"] else args.upload).strip()
    if "{file}" not in command:
        raise DemoError("the upload command names no {file}")
    command = command.replace("{file}", shlex.quote(str(video))).replace("{id}", shlex.quote(args.id))
    try:
        result = subprocess.run(["bash", "-c", command], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                                timeout=args.timeout, env=os.environ)
    except subprocess.TimeoutExpired:
        raise DemoError(f"the upload did not finish in {args.timeout:g}s; the video is still at {video}") from None
    if result.returncode:
        tail = "\n".join((result.stderr or result.stdout).strip().splitlines()[-5:])
        raise DemoError(f"the upload exited ({result.returncode}); the video is still at {video}\n{tail}")
    lines = result.stdout.strip().splitlines()
    if not lines or not lines[-1].strip().startswith(("https://", "http://")):
        raise DemoError("the upload printed no URL on its last line; it may have worked: check before a retry")
    print(lines[-1].strip())
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="The recorder of bir-demo.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check").add_argument("--storyboard", required=True)
    for name in ("rehearse", "record"):
        take = sub.add_parser(name)
        take.add_argument("--run", required=True)
        take.add_argument("--session", required=True)
        take.add_argument("--storyboard", required=True)
        take.add_argument("--mask", action="append", default=[])
    sub.add_parser("convert").add_argument("--run", required=True)
    p = sub.add_parser("publish")
    p.add_argument("--file", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--timeout", type=float, default=600)
    p.add_argument("upload", nargs=argparse.REMAINDER, help="-- then the profile's command")
    args = parser.parse_args(argv)
    handlers = {"check": check, "rehearse": lambda a: play(a, False), "record": lambda a: play(a, True),
                "convert": convert, "publish": publish}
    try:
        return handlers[args.command](args)
    except DemoError as error:
        print(f"demo-video: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
