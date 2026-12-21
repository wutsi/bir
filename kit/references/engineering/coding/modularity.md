# Modularity — Separation of Concerns

A principle of the coding rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> One unit, one reason to change.

The concern is a *concept*, not a file and not a layer. Splitting a cohesive component across five files to satisfy a
diagram is a violation of this principle, not an application of it.

## Rules

- **SOC-1 (MUST).** A class or function has one concern, nameable as a single noun phrase with no "and" in it.
  "Formats an order for display" passes. "Validates, persists and e-mails an order" fails.
- **SOC-2 (MUST).** Follow the module's existing layering. A controller does not reach into a repository behind the
  service; a template does not compute a business rule.
- **SOC-3 (MUST).** Shared infrastructure lives in the module the repository designates for it — its agent
  instructions say which. Never copy it into a second module to avoid a release.
- **SOC-4 (SHOULD).** A change to one concern touches one package. If adding a field requires edits in five unrelated
  packages, the seam is in the wrong place: say so in the PR instead of quietly widening it.
- **SOC-5 (CONSIDER).** Prefer colocation of tightly coupled parts (the markup, style and behaviour of one component)
  over file-level purity. Conceptual separation, physical colocation.

## Anti-patterns

```kotlin
// Violates SOC-1: validation, persistence, presentation and delivery in one method.
fun createOrder(request: CreateOrderRequest): OrderDto {
    require(request.total > 0)
    val entity = repository.save(OrderEntity(total = request.total))
    mailer.send("Order received", formatter.money(request.total))
    return entity.toDto()
}
```

Also: `OrderManager`, `*Util`, `*Helper` as a dumping ground for functions that share nothing but their importer.

## Reviewer checks

- Can I state this unit's concern in one sentence without "and"?
- Does this diff mix a behaviour change with an unrelated refactor? (One concern per PR.)
- Is there a new "util" package? What holds it together other than convenience?
