# Depth — Deep modules

A principle of the coding rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> A small interface, a lot of behaviour behind it, tested through that interface.

The words, used exactly: a **module** is anything with an interface and an implementation — a function, a class, a
package. Its **interface** is everything a caller must know to use it correctly: the signature, but also its
invariants, ordering, error modes, required configuration and cost. A **seam** is where that interface lives — where
behaviour can change without editing the callers. An **adapter** fills a seam: the production client, the in-memory
fake. A module is **deep** when callers get a lot of behaviour per thing they must learn, **shallow** when its
interface is nearly as big as what it hides. Depth buys **leverage** for callers and **locality** for maintainers.

## Rules

- **DEEP-1 (SHOULD).** A new module earns its interface. Apply the deletion test: inline it into its callers. If the
  complexity vanishes, it was a pass-through — drop it. If it reappears across its callers, it earns its keep. A
  wrapper whose interface mirrors what it wraps is a finding.
- **DEEP-2 (SHOULD).** Hide what callers need not know. Prefer fewer entry points and simpler parameters; a caller
  that must call three methods in a fixed order is reading the implementation through the interface.
- **DEEP-3 (SHOULD).** Small parts stay inside. A deep module may be built from small single-concern parts (SOC-1);
  they are its implementation, not its interface. Never widen the interface — make a part public, add a parameter —
  only so a test can reach past it.
- **DEEP-4 (SHOULD).** Accept dependencies, do not create them, and return results rather than mutate inputs, wherever
  the module's pattern allows (KISS-5). A module that builds its own network client cannot be tested without the
  network.
- **DEEP-5 (SHOULD).** Test across the seam according to what the dependency is: **in-process** (pure logic, memory) —
  test through the interface, no fake; **local stand-in** (an embedded database, an in-memory file system the
  repository already uses) — run the stand-in; **owned remote** (the team's own services) — a port, a production
  adapter and an in-memory adapter for tests; **third party** — a port and a mock adapter. The libraries are the
  repository's (TDD-3).
- **DEEP-6 (SHOULD).** Replace, don't layer. When a planned step deepens a module, the tests at its new interface
  replace the tests on the parts it absorbed. The PR names each test it deletes and the test that now covers its
  behaviour.
- **DEEP-7 (CONSIDER).** Design it twice. When a plan introduces or reshapes a module's interface, sketch a second,
  genuinely different interface before choosing; the plan says which won and why (pairs with KISS-6).

## Anti-patterns

```kotlin
// Shallow: the interface is the implementation. Deleting it loses nothing (DEEP-1).
class OrderRepositoryWrapper(private val repository: OrderRepository) {
    fun save(order: OrderEntity) = repository.save(order)
    fun findById(id: Long) = repository.findById(id)
}

// Test-shaped interface: made public only so a test can reach past the seam (DEEP-3).
fun computeTaxInternal(lines: List<Line>): Money
```

## Reviewer checks

- Inline this new module into its callers: does complexity reappear, or vanish?
- Is the interface smaller than what it hides? What must a caller know that the signature does not say?
- Do the tests cross the same interface the callers use, or reach past it?
- Which kind of dependency sits behind each new seam, and does the test strategy match it (DEEP-5)?
