# References: how the profile's `references` resolve

Every agent and skill reads, before acting, the documents the project profile (`.agents/project-profile.yaml`, in the
repository) lists under `references`, resolved like this:

- **`references.rules`** — the kit rule sets the project opts into, by ID. Each ID is a file of this directory:
  `~/.bir/kit/references/engineering/<id>-principles.md`. The IDs are `coding`, `security`, `tenancy` (multi-tenant
  repositories only), `api-and-data`, `web`, `operations` and `privacy`. A rule set the profile does not list is read
  by nobody.
- **Always read**, whatever the profile says: [`github-api-budget.md`](github-api-budget.md) (`GHB-*`, the shared
  GitHub token's budget), [`harnesses.md`](harnesses.md) (attribution, models and what holds on which harness) and
  [`publishing.md`](publishing.md) (how a step puts docs on the default branch: `docs.publish`) and
  [`records.md`](records.md) (bir's records on the `bir` branch: the PRDs, the plans, the sprints, the demos).
- **Every other key** under `references` (`product_doc`, `design_system`, …) is a path in the repository: the
  project's own documents.

**The kit version.** The kit is installed once per machine at `~/.bir` and shared by every repository. When the
profile sets `kit.min_version` and `~/.bir/kit/VERSION` is lower, stop and ask the user to run
`python3 ~/.bir/tools/bir.py update` — never run on an older kit than the project requires.
