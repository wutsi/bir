# Accessibility

A principle of the web rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> AA is the floor, not the goal.

## Rules

- **A11Y-1 (MUST).** Semantic HTML first: landmarks, headings in document order, lists for lists, tables for tabular
  data, a real `button` for an action and a real link for navigation. ARIA only fills a gap the HTML does not cover.
- **A11Y-2 (MUST).** Every control has a programmatic name and a visible label. A placeholder is not a label; an icon
  alone is not a name.
- **A11Y-3 (MUST).** Every action is reachable and operable by keyboard, focus is visible, focus order follows the
  reading order, nothing traps focus, and repeated navigation has a skip link.
- **A11Y-4 (MUST).** Contrast meets the target in the repository's instructions (4.5:1 for body text, 3:1 for large
  text and meaningful boundaries). Color never carries meaning alone: errors, statuses and required fields also say so
  in text, shape or icon.
- **A11Y-5 (MUST).** Forms declare their purpose (`autocomplete`, `type`, input mode), identify errors in text next to
  the field and in a summary at the top, move focus to the summary or the first error, and preserve what the user
  typed when the submission fails.
- **A11Y-6 (MUST).** Interactive targets meet the target size in the repository's instructions, spacing included.
- **A11Y-7 (MUST).** Motion respects the reduced-motion preference, nothing flashes, and nothing autoplays with sound.
- **A11Y-8 (SHOULD).** At 200% zoom and at the narrowest supported width, content reflows without loss and without
  horizontal scrolling.
- **A11Y-9 (SHOULD).** An image that conveys meaning has alternative text; a decorative one is explicitly empty. A
  video or audio has a text alternative.

## Anti-patterns

```html
<!-- Violates A11Y-2, A11Y-4 and A11Y-5: an unnamed control, a red-only error, and a lost form. -->
<input placeholder="E-mail" class="error">
<span style="color:#e00">Erreur</span>
```

Also: a modal that never receives focus; a table used for layout; a status badge that is green or red with no word; an
error summary that lists fields but links nowhere.

## Reviewer checks

- Tab through the page. Can I reach and operate everything, and can I see where I am?
- If I cannot see color, what do I lose?
- Submit the form wrong. Where is focus, what does the page say, and is my input still there?
- Is there a heading level skipped, or a heading used because it is big?
