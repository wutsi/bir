# Profile environments: `demo` under `environment.sandbox`

**Status:** approved 2026-12-25

## Intent

Move the `demo` block to `environment.sandbox`. Add `environment.test` and
`environment.production` with the same shape. For now, only `sandbox` is read by
the demo.

## Approaches

- Keep `demo` and add an environment selector inside it. Fewer renames, but it
  does not give each environment its own block.
- Put `sandbox`, `test` and `production` under `environment`, each with the
  old `demo` settings. Chosen: it matches the requested layout and lets each
  environment carry its own URLs, origins, personas and presentation settings.

## Design

- Remove the top-level `demo` property from the profile schema.
- Add an optional `environment` object with `sandbox`, `test` and `production`.
  Each uses one shared definition holding the old `demo` settings: `auto`,
  `mocked`, `urls`, `before`, `after`, `origins`, `personas`, `viewports`,
  `default_viewports`, `mask` and `image`.
- The demo reads only `environment.sandbox`. A profile without it has no demo.
  `environment.test` and `environment.production` are schema-valid and reserved
  for later.
- Rename every `demo.<key>` profile reference in the presenter docs, playbooks
  and skills to `environment.sandbox.<key>`. The `demo <story-id>` command and
  `demo.py` stay unchanged.
- Keep the run folder `.bir/demos/<story>/local/<run>/` and the manifest target
  `local`, so existing records stay unchanged.
- Move the template's commented example under `environment.sandbox`. Show
  `test` and `production` as reserved blocks with the same settings.
- `check_kit.py` flags a top-level `demo` block and tells the author to move it
  to `environment.sandbox`. Its demo setup check keys on
  `environment.sandbox`.
- `kit/PROFILE.md` documents every schema path, including
  `environment.test.*` and `environment.production.*`.

## Not now

- No `--environment` flag.
- No demo run on `test` or `production`.
- No change to the presenter's local-machine, pull-request-head behavior.
