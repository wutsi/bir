# Changelog

## v0.1.1

- Docs: the README lists every third-party skill the agents need, linked to its repository, with its install
  command per harness; the kit names the source of `grill-with-docs` (mattpocock/skills).

## v0.1.0

First release, extracted from a production monorepo.

- Six agents (`product-manager`, `analyst`, `designer`, `developer`, `reviewer`, `deployer`) and four skills
  (`story`, `ship-sprint`, `prd`, `prd-to-story`) driving a GitHub Projects board.
- Harness-neutral agent sources, rendered for OpenCode and Claude Code (`render_agents.py`).
- Rule sets: coding, security, tenancy (opt-in), API and data, web, operations, privacy.
- `tools/sync.py` with `kit.lock`; `check_kit.py`; the profile's JSON Schema and template.
