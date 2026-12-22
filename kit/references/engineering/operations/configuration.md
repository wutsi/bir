# Configuration and change safety

A principle of the operations rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> A deploy is a planned event; a rollback is part of the plan.

## Rules

- **OPS-19 (MUST).** Configuration is external and per environment, with a documented default, or an explicit
  required-and-fail-fast designation, for every key. A setting that must never be on in production defaults to off
  and requires an explicit enablement.
- **OPS-20 (MUST).** The deploy order respects the data migrations (see the API and data principles). When a change is
  irreversible, the PR states the rollback or the forward fix.
- **OPS-21 (MUST).** An operational or administrative surface is off in production unless deliberately enabled, and
  requires the repository's administrative authorization when on.
- **OPS-22 (MUST).** A feature switch or compatibility shim is removed when its rollout ends. A flag without a removal
  condition is debt with a deadline nobody wrote.
- **OPS-23 (SHOULD).** The capacity is stated: expected volume, memory per unit of work, and the point at which the
  design breaks. If the answer is "it should be fine", the story is not done.

## Anti-patterns

```yaml
# Violates OPS-19: a production-unsafe default and no way to tell it is on.
features:
  bypass_verification: true
```

Also: an admin route enabled "temporarily" since last year; an environment variable read with an empty fallback; a
memory-hungry image pipeline sized against a developer laptop.

## Reviewer checks

- Which environments read this setting, and what happens when it is absent?
- Can this change be rolled back? If not, where is the forward fix?
- Is this switch removed by a story that exists, or by an intention?
- What is the expected volume, and what happens at ten times it?
