# Prototype design process

A principle of the web rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> The prototype decides the look; these rules make sure the look was decided, not stumbled into.

This section binds the agent that builds a prototype, before any markup exists. It governs how the page comes to exist;
[`baseline.md`](baseline.md), [`accessibility.md`](accessibility.md) and
[`design-system-and-content.md`](design-system-and-content.md) govern what it must do once built, in the prototype and
in the template alike.

## Rules

- **UX-1 (MUST).** Journey first. Read the journey map the repository keeps for the module, and name in the
  prototype's design note the flow, the audience it serves, and the emotional risk points this story touches. A flow
  the map does not cover comes from the PRD or the story. Name that source in
  the note. When neither describes the flow, ask: never invent it.
- **UX-2 (MUST).** States come from the map's pain points, not from the happy path. Enumerate the states
  [`design-system-and-content.md`](design-system-and-content.md) names — empty, loading, error, success, partial, denied
  — plus the interrupted-and-returning state the risk points imply, and name each in the design note. A state the map
  names and the prototype does not show is a finding.
- **UX-3 (MUST).** The prototype is built from the repository's design tokens and brand document, in the product
  language, with the design skills' numeric floor. Where a skill's threshold and [`accessibility.md`](accessibility.md)
  or [`design-system-and-content.md`](design-system-and-content.md) disagree, the stricter value wins; where the
  repository's instructions are silent, `BIND-1` applies.
- **UX-4 (MUST).** Critique before the gate. Run the design skills' critique — the detector and the critique rubric —
  at 390, 768 and 1440 px, and fix every finding or list it in the design note with the reason it stands. A
  prototype is not reported ready with a finding that is neither fixed nor justified.
- **UX-5 (SHOULD).** Walk the flow as the map's personas — the confused first-timer, the keyboard and screen-reader
  user, the distracted mobile user — and record any requirement they add. Where the map already carries a baseline
  for them, say where the prototype disagrees with it.

The record lives where the builder can write: in the prototype tree or in the gate's design note. The module's journey
map is updated by whoever owns it, from that note — the prototype agent does not edit it.
