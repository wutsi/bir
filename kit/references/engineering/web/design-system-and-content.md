# Design system and content

A principle of the web rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> Tokens make the page consistent; real copy makes it credible.

## Rules

- **DS-1 (MUST).** Colors, spacing, radii, shadows, type and breakpoints come from the design tokens the repository
  designates. No hard-coded hex, no arbitrary pixel, no one-off component styling.
- **DS-2 (MUST).** Reuse the existing component or pattern. A new variant is named, added to the design system
  documentation, and used more than once; a variant used once is a page-level exception, labelled as one.
- **DS-3 (MUST).** Every state is designed and implemented: empty, loading, error, success, partial and permission
  denied. An empty list says why it is empty and what to do next; an error says what failed and what to do now.
- **DS-4 (MUST).** Copy is real: no lorem ipsum, no invented testimonial, figure, certification or feature. Never
  imply progress that has not happened, and never promise something the code does not do.
- **DS-5 (MUST).** An approved prototype is ported, not redesigned. A deviation is named in the PR and shown to the
  approver; the prototype tree is never served as production.
- **DS-6 (SHOULD).** Irreversible and consequential actions name what they will do on the button, ask once, and
  announce the result. Destructive and constructive actions are not adjacent without separation.
- **DS-7 (SHOULD).** URLs are readable, stable and shareable. A route that moves keeps a redirect; a filtered or
  paginated view encodes its state in the URL.
- **DS-8 (SHOULD).** The page is usable offline or on a failing network as far as the flow allows: the form keeps its
  input, the retry is explicit, and a timeout is a message, not a spinner forever.
- **DS-9 (CONSIDER).** The design skills' detector may be run on a changed template; its findings there are advisory. A
  template is judged on behaviour, access and truth ([`baseline.md`](baseline.md),
  [`accessibility.md`](accessibility.md), [`design-system-and-content.md`](design-system-and-content.md)), and its look
  is the approved prototype's (`DS-5`).

## Anti-patterns

```css
/* Violates DS-1: a magic number that will not follow the next theme or density change. */
.card { color: #1d7edf; margin-top: 37px; }
```

Also: a "coming soon" badge without a story; a success screen shown before the server confirmed; a confirmation dialog
whose button says "OK"; an empty state that reads "Aucun résultat" and stops there.

## Reviewer checks

- Does this color, size or radius exist as a token? If not, why is it a new one?
- Which state is missing from this diff: empty, loading, error, success, denied?
- Is every sentence on the page true today?
- Does the diff match the approved prototype? If not, is the deviation stated?
