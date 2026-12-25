# Maven verify: reactor repositories, `-Pfast` and named formatters

**Status:** approved 2026-12-25

## Intent

Let `verify.tool: maven` build a component inside a Maven reactor, run the
quick modes with the project's `fast` profile, and choose the formatter goal by
name.

## Approaches

- Keep `-f <component>/pom.xml`, read the module graph and install sibling
  modules first. It adds a graph and risks stale local artifacts.
- Run from the reactor root with `-pl <module> -am`. Chosen: Maven builds
  sibling dependencies from reactor source, and each component stays the module
  it already is.
- Map named formatters (`spotless`, `ktlint`) to goals. Chosen: the profile
  names the formatter, and an explicit `verify.format` command still overrides.
- Pass `-Pfast` on `compile` and `fast` only. Chosen: `full` stays the real CI
  build with the formatter check and coverage gate; `format` stays the fix.

## Design

- Add optional `verify.maven`, an object for Maven-only options. Its keys are
  `reactor` and `formatter`.
- Add `verify.maven.reactor`, a string path to the reactor root relative to
  the repository root. `"."` means the repository root. Absent means each
  component is its own build.
- Add `verify.maven.formatter`, `spotless` (default) or `ktlint`. It picks
  the goal for the `format` mode: `spotless:apply` or
  `antrun:run@ktlint-format`.
- `components[].verify.maven` overrides the profile values key by key, as
  every other `verify` key does. The nested `maven` map merges key by key.
- A reactor command uses the wrapper at the reactor root, then the repository
  root, then `mvn`. A reactor other than `.` adds `-f <reactor>/pom.xml`.
- A component below the reactor runs with `-pl <module>`, where `<module>` is
  its path relative to the reactor root. `compile`, `fast` and `full` add `-am`;
  `format` does not. A component equal to the reactor root runs the whole
  reactor without `-pl`.
- A component path outside the reactor root is an error.
- `compile` and `fast` add `-Pfast` in both reactor and non-reactor mode.
- Reactor `fast` adds `-Dsurefire.failIfNoSpecifiedTests=false` so upstream
  modules selected by `-am` do not fail when they lack the named tests.
- Offline-first `-o`, online fallback, HTTP 429 retries, and explicit command
  overrides are unchanged.

## Not now

- Inferring `components[].depends_on` from the reactor module graph.
- Custom formatter names or arbitrary formatter goals.
- Activating a Maven profile for the `ktlint-format` execution.
