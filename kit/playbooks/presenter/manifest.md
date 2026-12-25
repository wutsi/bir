# Presenter: writing the run

After the tear-down (*4. Tear down and write the run* of `presenter.md`), the
presenter writes the run's manifest and renders it as this playbook says.

An `after` step that fails is a line in `NOTES`, never a stop: the run is
written all the same.
Write `manifest.json`, then render:

```bash
python3 ~/.bir/kit/scripts/demo.py render --run <run>
```

```json
{
  "story": 123, "title": "<the story's title>", "target": "local", "run": "20261218T101500Z",
  "url": "<environment.sandbox.urls of the primary entry's component>", "commit": "<the pull request's head>", "pr": 45,
  "mocked": "<environment.sandbox.mocked, default false>",
  "viewports": [{"name": "mobile", "width": 390}, {"name": "desktop", "width": 1440}],
  "entries": [{
    "ac": "AC2", "title": "<the entry's title>", "as": "admin",
    "steps": [{"text": "Click \"Save search\"", "shots": {"mobile": "AC2-1-mobile.webp"}}],
    "expect": ["A toast reads \"Search saved\""],
    "final": {"mobile": "AC2-end-mobile.webp"},
    "prototype": {"mobile": "AC2-prototype-mobile.webp"},
    "replay_failures": {"desktop": "step 2 (\"Hover the card\"): no hover on a touch device"}
  }],
  "skipped": ["AC5 starts on api"],
  "footer": "<the footer harnesses.md defines, with your agent, model and harness>"
}
```

- `steps` and `expect` are the plan's words, verbatim.
- `viewports` are in run order, the primary first. Each `width` is its CSS
  width.
- `render` writes `comment.md` and `index.html`, the contact sheet.
- `render` refuses a manifest naming an image that is not there.
