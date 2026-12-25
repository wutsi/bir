# Web and UX principles

**Audience:** the `designer` agent before it builds a prototype, the `analyst` agent when a story changes a page, the
`developer` agent while porting the prototype into templates, and the `reviewer` agent when reviewing a pull request.
Read [`../README.md`](../README.md) first: the levels, the deviation protocol, the binding rule (`BIND-1`), plan defects
and precedence are there, shared by every rule set. The prototype process in
[`prototype-design-process.md`](prototype-design-process.md) governs how the prototype comes to exist;
[`baseline.md`](baseline.md), [`accessibility.md`](accessibility.md) and
[`design-system-and-content.md`](design-system-and-content.md) govern what it must do once built.

**Precedence.** The approved prototype wins only on appearance, never on behaviour, access or truth (*When the
principles collide*, below).

**Binding.** The repository's agent instructions and the touched module's name the design tokens, the product
language, the formatter, the prototype directory and the accessibility target. The placeholders — "the design tokens",
"the product language", "the module's formatter" — bind to what the repository's agent instructions designate. The
three design skills — `ux-journey-architect`, `power-design`, `impeccable` — are the ones the story workflow installs;
a repository that installs others substitutes them by role.

**Deviations.** A prototype has no PR yet: its deviation goes in the design note that accompanies the gate.

**The governing question.** *Can a customer on a mid-range phone, on a weak connection, holding it one-handed, with no
JavaScript and no patience, complete this task?* If a rule stops serving that question in a specific case, say so
rather than obeying its letter.

## The rules

Each rule in one line. Its principle file holds it in full, with its examples, anti-patterns and reviewer checks, and
wins where the two differ.

### Prototype design process: [`prototype-design-process.md`](prototype-design-process.md)

- **UX-1** (MUST): Journey first: name in the design note the flow, audience and emotional risk points from the module's
  journey map; take a flow the map lacks from the PRD or the story, and ask when neither has it.
- **UX-2** (MUST): States come from the map's pain points, not from the happy path, and each is named in the design
  note.
- **UX-3** (MUST): Build the prototype from the repository's design tokens and brand document, in the product language,
  with the design skills' numeric floor.
- **UX-4** (MUST): Run the design skills' critique at 390, 768 and 1440 px before the gate, and fix or justify every
  finding.
- **UX-5** (SHOULD): Walk the flow as the map's personas and record any requirement they add.

### Baseline, works before it is enhanced: [`baseline.md`](baseline.md)

- **WEB-1** (MUST): Every page and every flow works with JavaScript disabled.
- **WEB-2** (MUST): Nothing that matters is client-only: no script-only data, browser-only validation refusal or
  script-only route.
- **WEB-3** (MUST): Mobile-first: the phone layout is the design and desktop is the widening.
- **WEB-4** (MUST): A link shared into a chat carries its preview without JavaScript, in the document head.
- **WEB-5** (MUST): The product language is the page's language, with dates and amounts through the module's formatter.
- **WEB-6** (MUST): There is a performance budget: the first view paints on a slow mobile connection with no blocking
  third-party script.
- **WEB-7** (SHOULD): A third-party script is a decision, not a convenience: named in the PR, loaded asynchronously and
  removable.

### Accessibility: [`accessibility.md`](accessibility.md)

- **A11Y-1** (MUST): Semantic HTML first; ARIA only fills a gap the HTML does not cover.
- **A11Y-2** (MUST): Every control has a programmatic name and a visible label.
- **A11Y-3** (MUST): Every action is reachable and operable by keyboard, with visible focus in reading order and no
  focus trap.
- **A11Y-4** (MUST): Contrast meets the repository's target, and color never carries meaning alone.
- **A11Y-5** (MUST): Forms declare their purpose, identify errors in text, move focus to them and preserve the user's
  input.
- **A11Y-6** (MUST): Interactive targets meet the repository's target size, spacing included.
- **A11Y-7** (MUST): Motion respects the reduced-motion preference, nothing flashes, and nothing autoplays with sound.
- **A11Y-8** (SHOULD): At 200% zoom and the narrowest supported width, content reflows without loss or horizontal
  scrolling.
- **A11Y-9** (SHOULD): A meaningful image has alternative text, a decorative one is explicitly empty, and media has a
  text alternative.

### Design system and content: [`design-system-and-content.md`](design-system-and-content.md)

- **DS-1** (MUST): Colors, spacing, radii, shadows, type and breakpoints come from the designated design tokens.
- **DS-2** (MUST): Reuse the existing component or pattern; a new variant is named, documented and used more than once.
- **DS-3** (MUST): Every state is designed and implemented: empty, loading, error, success, partial and permission
  denied.
- **DS-4** (MUST): Copy is real: nothing invented, no implied progress, no promise the code does not keep.
- **DS-5** (MUST): An approved prototype is ported, not redesigned, and the prototype tree is never served as
  production.
- **DS-6** (SHOULD): An irreversible or consequential action names what it will do on the button, asks once and
  announces the result.
- **DS-7** (SHOULD): URLs are readable, stable and shareable.
- **DS-8** (SHOULD): The page is usable offline or on a failing network as far as the flow allows.
- **DS-9** (CONSIDER): The design skills' detector may be run on a changed template; its findings there are advisory.

## When the principles collide

| Conflict | Resolution |
| --- | --- |
| WEB baseline vs KISS | **The no-JavaScript path is the baseline.** It is the requirement, not an extra layer. |
| Design system vs a better component | **The system wins.** A new pattern is a design-system change with its own review. |
| Accessibility vs a visual idea | **AA wins.** Restyle the idea; do not lower the floor. |
| DS-4 vs marketing | **Truth wins.** No claim without the code, the data or the approval behind it. |
| WEB-5 vs DRY | **One message per meaning.** A string reused under a second meaning is a copy defect, not reuse. |
| Performance vs feature | **The budget is part of the feature.** A feature that breaks the first view is not done. |
| This document vs another rule set | **The stricter rule wins.** A genuine tie follows [`decision.md`](../../principles/decision.md); nothing in another rule set licenses weakening a rule here. |
| This document vs the prototype | **The approved prototype wins on appearance; these rules win on behaviour, access and truth.** |
| A design skill's rule vs this document | **The stricter value wins.** The skills own method and thresholds; this document owns behaviour, access and truth. |
| Prototype craft vs the production port | **The prototype holds the look; `DS-5` carries it across.** A template is not re-critiqued. |

When a case is genuinely not covered here, never pick a side silently.
Settle it as [`../../principles/decision.md`](../../principles/decision.md) says.

## Definition of done

Copy into the PR body when the story changes a page or a user-visible flow.

- [ ] The prototype behind this change was approved with its journey, states and critique record (UX-1–UX-4)
- [ ] The flow completes with JavaScript disabled (WEB-1, WEB-2)
- [ ] The phone layout is the design; nothing is hover-only (WEB-3)
- [ ] The shared link shows a correct title, description and image (WEB-4)
- [ ] Every date, amount and message is in the product language through its formatter (WEB-5)
- [ ] The first view meets the performance budget; third-party scripts are justified (WEB-6, WEB-7)
- [ ] Semantic HTML, named controls, visible focus, keyboard operation (A11Y-1, A11Y-2, A11Y-3)
- [ ] Contrast and non-color cues meet the target (A11Y-4)
- [ ] Forms identify errors in text and keep the user's input (A11Y-5)
- [ ] Target sizes, reduced motion and zoom are handled (A11Y-6, A11Y-7, A11Y-8)
- [ ] Every token used exists; no one-off styling (DS-1, DS-2)
- [ ] Empty, loading, error, success, partial and denied states exist (DS-3)
- [ ] Every sentence is true and the prototype was ported, not redesigned (DS-4, DS-5)
- [ ] A `Deviation:` line for every MUST that was not followed

## Reviewer protocol

- **Cite the rule, not your taste.** "WEB-1: this step posts through `fetch` and has no form fallback" is reviewable.
  "I don't like the layout" is not.
- **Blocking** is a MUST, or a rule whose violation cannot be reverted cheaply. **Finding** is a SHOULD without a
  stated reason. **Suggestion** is a CONSIDER. Nothing else blocks.
- **Walk the flow, do not read the diff.** Disable JavaScript, narrow the window, tab through it, submit it wrong.
- **A prototype is the reference for looks, not for rules.** If the prototype breaks a MUST, the implementation does
  not inherit the break: say so and route it to the approver.
- **The designer's record is evidence, not an artefact.** Read the journey, state and critique note as support for
  the approved prototype; do not re-run the critique on the template (`DS-9`).
