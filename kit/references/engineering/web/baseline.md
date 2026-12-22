# Baseline: works before it is enhanced

A principle of the web rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> The page is the product; the script is an improvement.

## Rules

- **WEB-1 (MUST).** Every page and every flow works with JavaScript disabled: server-rendered HTML, real links, real
  form submissions, real navigation. A script enhances; it never enables the task.
- **WEB-2 (MUST).** Nothing that matters is client-only: no data fetched only by script, no validation refusal that
  only exists in the browser, no route reachable only by script. The server refuses and explains, whatever the client.
- **WEB-3 (MUST).** Mobile-first: the phone layout is the design and desktop is the widening. One readable column,
  actions within thumb reach, no hover-only affordance, no horizontal scroll for content.
- **WEB-4 (MUST).** A link shared into a chat carries its preview without JavaScript: title, description, image,
  canonical URL in the document head. The preview is the first impression of the page and often the only one.
- **WEB-5 (MUST).** The product language is the page's language: the document declares it, user-visible text is in it,
  dates and amounts go through the module's formatter, and no hard-coded pattern, currency symbol or month name
  appears in a template.
- **WEB-6 (MUST).** There is a performance budget: the first view paints on a slow mobile connection with the page's
  own CSS and no blocking third-party script; images carry their dimensions and load lazily when off-screen; fonts are
  subset or system.
- **WEB-7 (SHOULD).** A third-party script is a decision, not a convenience: it is named in the PR with its purpose,
  loaded asynchronously, and removable without touching the flow.

## Anti-patterns

```html
<!-- Violates WEB-1 and WEB-2: without JavaScript the page is an empty shell. -->
<div id="app"></div>
<script src="/app.js"></script>
```

Also: a `<div onclick>` where a link or a button belongs; a form that posts only through `fetch`; a date rendered as
`MM/DD/YYYY` in a product that reads it another way; a carousel that hides every item from the keyboard.

## Reviewer checks

- Disable JavaScript and walk the flow. What breaks first?
- Does the server enforce and explain every rule the browser also enforces?
- Is this previewable when pasted into a chat application?
- Which formatter does this date or amount go through?
