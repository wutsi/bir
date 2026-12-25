"""Check the bir kit's invariants, and a project's fit with the shared kit installed at ~/.bir.

The agents and skills are prose read by a model, not a compiler; nothing else notices when one file's vocabulary
drifts from another's. These checks are deliberately textual and narrow: each one fails on a real drift and names the
file and line. Two roots: the bir checkout (`kit/` is read there) and the project (its profile, its instruction files).
Run `python3 ~/.bir/kit/scripts/check_kit.py [project]`; a project adds its own checks by importing this module and
calling `main(project)`. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

AGENT_OUTCOMES = {"done", "handoff", "gate", "blocked"}
SKILL_OUTCOMES = AGENT_OUTCOMES | {"staged"}
ROUND_TOKENS = {"n", "<n>", "1", "2", "3", "Final"}
CONFLICT_PATTERNS = {"<n>/<max>", r"[0-9]\+/[0-9]\+"}
PROFILE_ROOTS = (
    "tracker|repository|plans|product|sprint|review|deployment|verify|components|locks|conflicts|agent_models|kit"
)
PROFILE_KEY = re.compile(rf"\b((?:{PROFILE_ROOTS})(?:\[\])?(?:\.[a-z_]+){{1,2}})\b")
# A file name whose stem is a profile root (`sprint.log`, `verify.sh`) is not a key: its last part is an extension.
FILE_EXTENSIONS = {"py", "sh", "md", "json", "yaml", "yml", "log", "txt", "html"}
ROUND = re.compile(r"Round\s+([^—\n]+?)\s+—\s+(Approved|Changes requested)")
ROUND_ASCII = re.compile(r"Round\s+[^—\n]+\s+-\s+(?:Approved|Changes requested)")
FIXER = re.compile(r"\s*\(author\)")
CONFLICT_PASS = re.compile(r"Conflict-Pass:\s*(\S+)")
PROFILE = ".agents/project-profile.yaml"
SCHEMA = "kit/project-profile.schema.json"
# Directories never searched for instruction files: dependencies, build output, and hidden ones (.git, worktrees).
SKIP_DIRS = {"node_modules", "target", "build", "dist", "vendor", "venv"}


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _read(path: Path) -> list[str]:
    try:
        return path.read_text().splitlines()
    except OSError:
        return []


def _agent_files(root: Path) -> list[Path]:
    return sorted(root.glob("kit/agents/*.md"))


def _skill_files(root: Path) -> list[Path]:
    return sorted(root.glob("kit/skills/*/SKILL.md"))


def _playbook_files(root: Path) -> list[Path]:
    """Instructions outside the agent and skill files: the shared contract, the playbooks an agent loads on demand, and
    the files a skill keeps beside its SKILL.md."""
    contract = root / "kit/references/agent-contract.md"
    beside = [p for p in sorted(root.glob("kit/skills/*/*.md")) if p.name != "SKILL.md"]
    return ([contract] if contract.exists() else []) + sorted(root.glob("kit/playbooks/**/*.md")) + beside


def _scan(root: Path):
    for path in _agent_files(root) + _skill_files(root) + _playbook_files(root):
        for number, line in enumerate(_read(path), 1):
            yield path, number, line


def check_outcomes(root: Path) -> list[str]:
    findings = []
    for path in _agent_files(root) + _skill_files(root) + _playbook_files(root):
        allowed = SKILL_OUTCOMES if "kit/skills/" in path.as_posix() else AGENT_OUTCOMES
        for number, line in enumerate(_read(path), 1):
            for match in re.finditer(r"OUTCOME:\s*([A-Za-z]+(?:\|[A-Za-z]+)*)", line):
                for token in match.group(1).split("|"):
                    if token not in allowed:
                        allowed_list = ", ".join(sorted(allowed))
                        findings.append(
                            f"{_rel(path, root)}:{number}: unknown OUTCOME {token!r} (allowed: {allowed_list})"
                        )
    return findings


def check_gates(root: Path) -> list[str]:
    """Every `GATE: <kind>` an agent or skill uses is one `agent-report.md` defines in its template line."""
    report = root / "kit/agent-report.md"
    template = re.search(r"^GATE:\s*(\S+)", report.read_text(), re.MULTILINE) if report.exists() else None
    if not template:
        return []
    allowed = set(template.group(1).split("|"))
    findings = []
    for path, number, line in _scan(root):
        for match in re.finditer(r"GATE:\s*([a-z-]+(?:\|[a-z-]+)*)", line):
            for token in match.group(1).split("|"):
                if token not in allowed:
                    findings.append(
                        f"{_rel(path, root)}:{number}: unknown GATE {token!r} (agent-report.md defines: "
                        f"{', '.join(sorted(allowed))})"
                    )
    return findings


RETIRED_KEYS = re.compile(
    r"\bprd\.dir\b|\bprototype\.dir\b|components\[\]\.prototype\b"
    r"|\bdesign\.branch\b|\bplans\.(?:dir|prd_subdir|publish)\b|\bdocs\.publish\b"
    r"|\breferences\.(?:product_doc|design_system|glossary|rules)\b"
)
# Keys a profile once set for the plans: they live on the `bir` branch now, at fixed `.bir/` paths.
RETIRED_PLAN_KEYS = ("design.branch", "plans.dir", "plans.prd_subdir", "plans.publish")
RETIRED_PROJECT_DOCS = {
    "references.product_doc": "PRODUCT.md",
    "references.design_system": "DESIGN.md",
    "references.glossary": "GLOSSARY.md",
}
RETIRED_PROFILE_KEY = re.compile(r"^(?:prd|prototype):|^\s+prototype:", re.MULTILINE)


def check_retired_keys(root: Path) -> list[str]:
    """The PRD and prototype folders are fixed (.bir/prd, .bir/stories, docs/prototype/<component>): no agent, skill or doc may send a
    reader to a profile key for them."""
    files = sorted(root.glob("kit/**/*.md")) + [root / "templates/project-profile.yaml"]
    return [
        f"{_rel(path, root)}:{number}: names a retired profile key ({match.group(0)}); the layout is fixed"
        for path in files
        for number, line in enumerate(_read(path), 1)
        for match in [RETIRED_KEYS.search(line)]
        if match
    ]


MOVED_DEMO_KEY = re.compile(
    r"\bdemo\.(auto|mocked|urls|before|after|origins|personas|viewports|default_viewports|mask|image)\b"
)


def check_moved_demo_references(root: Path) -> list[str]:
    """A kit doc or template still names a profile key that moved under environment.sandbox."""
    files = sorted(root.glob("kit/**/*.md")) + [root / "templates/project-profile.yaml"]
    findings = []
    for path in files:
        for number, line in enumerate(_read(path), 1):
            for key in sorted(set(MOVED_DEMO_KEY.findall(line))):
                findings.append(
                    f"{_rel(path, root)}:{number}: names the retired profile key `demo.{key}`; "
                    f"it moved to `environment.sandbox.{key}`"
                )
    return findings


def check_retired_docs_publish(root: Path, project: Path) -> list[str]:
    """A project profile still saying how grooming reaches the default branch: it no longer does, every prototype being
    a record on the `bir` branch."""
    if "docs.publish" not in _profile_keys(project):
        return []
    return [f"{PROFILE}: `docs.publish` is no longer a setting: grooming publishes a story's prototype to the bir branch, "
            f"under .bir/stories/<id>/prototype/, never to the default branch; delete it"]


def check_retired_plan_keys(root: Path, project: Path) -> list[str]:
    """A project profile still setting where the plans go: they live on the `bir` branch, under `.bir/`."""
    defined = _profile_keys(project)
    return [
        f"{PROFILE}: `{key}` is no longer a setting: plans live on the bir branch, under .bir/plans/ and "
        f".bir/prd/<NNN>-<slug>/plans/; delete it"
        for key in RETIRED_PLAN_KEYS
        if key in defined
    ]


# The `test` target's keys: a demo runs on this machine only, from the pull request head
# (environment.sandbox.urls, environment.sandbox.before).
RETIRED_TEST_TARGET_KEYS = re.compile(r"^\s+(test_url|version_url):", re.MULTILINE)


def check_retired_demo_keys(root: Path, project: Path) -> list[str]:
    """A project profile still setting a demo key that is gone, or the old top-level `demo` block."""
    keys = _profile_keys(project)
    findings = []
    if "demo" in keys:
        findings.append(f"{PROFILE}: `demo` is no longer a setting: move its settings under `environment.sandbox`")
    if "demo.retention" in keys:
        findings.append(f"{PROFILE}: `demo.retention` is no longer a setting: demos are not pruned; delete it")
    try:
        text = (project / PROFILE).read_text()
    except OSError:
        text = ""
    retired = [k for k in sorted(keys) if k == "demo.default_target" or re.fullmatch(r"demo\.personas\.[^.]+\.targets", k)]
    retired += sorted({m.group(1) for m in RETIRED_TEST_TARGET_KEYS.finditer(text)})
    findings += [f"{PROFILE}: `{key}` is no longer a setting: demos run on this machine only "
                 f"(environment.sandbox.urls, environment.sandbox.before); delete it" for key in retired]
    return findings


def check_obsolete_qa_block(root: Path, project: Path) -> list[str]:
    """A project profile still holding the `qa` block of the removed tester: QA is manual, so nothing reads it."""
    if "qa" not in {key.split(".")[0] for key in _profile_keys(project)}:
        return []
    return [f"{PROFILE}: the qa block is no longer used (QA is manual): delete it"]


# Agents the kit once had, and what became of each. A project copy of one still claims its old dispatch, and a harness
# may pick it; a profile model for one sets nothing.
RETIRED_AGENTS = {"tester": "was removed (QA is manual)"}
RENAMED_AGENTS = {"product-manager": "product"}


def check_retired_agents(root: Path, project: Path) -> list[str]:
    """No project copy of a removed or renamed agent, and no profile model for one."""
    fates = dict(RETIRED_AGENTS)
    fates.update({old: f"is now `{new}`" for old, new in RENAMED_AGENTS.items()})
    findings = [
        f"{_rel(path, project)}: the {agent} agent {fate}: delete it"
        for agent, fate in fates.items()
        for path in (project / d / f"{agent}.md" for d in (".claude/agents", ".opencode/agents", ".agents/agents"))
        if path.exists() or path.is_symlink()
    ]
    for key in sorted(_profile_keys(project)):
        if not key.startswith("agent_models.") or key.count(".") != 2:
            continue
        agent = key.rsplit(".", 1)[1]
        if agent in RETIRED_AGENTS:
            findings.append(f"{PROFILE}: {key} names the removed {agent} agent: delete it")
        elif agent in RENAMED_AGENTS:
            findings.append(f"{PROFILE}: {key} names the {agent} agent, now `{RENAMED_AGENTS[agent]}`: rename the key")
    return findings


def check_retired_profile_keys(root: Path, project: Path) -> list[str]:
    """A project profile still setting a retired key: delete it, the paths are fixed."""
    try:
        text = (project / PROFILE).read_text()
    except OSError:
        return []
    findings = [
        f"{PROFILE}: `{key}` is no longer a setting: {path} at the repository root replaces it; delete it"
        for key, path in RETIRED_PROJECT_DOCS.items()
        if key in _profile_keys(project)
    ]
    if "references.rules" in _profile_keys(project):
        findings.append(f"{PROFILE}: `references.rules` is no longer a setting: the rule sets are fixed per agent "
                        f"(references/README.md); delete it")
    findings += [
        f"{PROFILE}: `{match.group(0).strip().rstrip(':')}` is no longer a setting; the layout is fixed "
        f"(.bir/prd/<NNN>-<slug>/, docs/prototype/<component>/): delete it"
        for match in RETIRED_PROFILE_KEY.finditer(text)
    ]
    return findings


def check_agent_dispatcher(root: Path) -> list[str]:
    """Every agent's description names who dispatches it: a harness matches that text when it picks an agent, and the
    main model must not choose one of these on its own."""
    findings = []
    for path in _agent_files(root):
        match = re.search(r"^description:\s*(.*)$", path.read_text(), re.MULTILINE)
        if match and not match.group(1).startswith("Dispatched by"):
            findings.append(f"{_rel(path, root)}: the description must start with `Dispatched by` and name the dispatcher")
    return findings


def check_rounds(root: Path) -> list[str]:
    findings = []
    for path, number, line in _scan(root):
        if "Round" in line and ROUND_ASCII.search(line):
            findings.append(
                f"{_rel(path, root)}:{number}: ASCII hyphen in a round label (use an em dash: Round <n> — …)"
            )
        for match in ROUND.finditer(line):
            for token in re.split(r"[|,]\s*", match.group(1)):
                label = token.strip().strip("<>`")
                if label and label not in ROUND_TOKENS:
                    findings.append(
                        f"{_rel(path, root)}:{number}: malformed round label {match.group(0)!r} "
                        f"(use Round <n> or Final)"
                    )
            if match.group(2) == "Changes requested" and not FIXER.match(line[match.end() :]):
                findings.append(
                    f"{_rel(path, root)}:{number}: Changes requested without (author) — "
                    f"the reviewer never fixes, so the developer owns every pass"
                )
    return findings


# The deployer resolves a conflict, and counts its passes, in the playbook it loads for one.
DEPLOYER_CONFLICT = "kit/playbooks/deployer/conflict.md"


def check_conflict_passes(root: Path) -> list[str]:
    findings = []
    for path, number, line in _scan(root):
        for match in CONFLICT_PASS.finditer(line):
            value = match.group(1).strip("\"'`(),;.")
            if value not in CONFLICT_PATTERNS:
                findings.append(
                    f"{_rel(path, root)}:{number}: unexpected Conflict-Pass value {value!r} (use <n>/<max>)"
                )
    for required in (DEPLOYER_CONFLICT, "kit/agents/reviewer.md"):
        path = root / required
        if path.exists() and "Conflict-Pass: " not in path.read_text():
            findings.append(f"{required}: missing the Conflict-Pass trailer")
    playbook = root / DEPLOYER_CONFLICT
    if playbook.exists() and r"[0-9]\+/[0-9]\+" not in playbook.read_text():
        findings.append(f"{DEPLOYER_CONFLICT}: missing the Conflict-Pass counter regex")
    return findings


def _profile_keys(root: Path) -> set[str]:
    """Every dotted key the profile defines. The profile is plain block-style YAML, read by indentation."""
    lines = _read(root / PROFILE)
    if not lines:
        return set()

    keys: set[str] = set()
    stack: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("-") or ":" not in stripped:
            continue
        key = stripped.split(":", 1)[0].strip()
        if not re.fullmatch(r"[a-z_][a-z_-]*", key):
            continue
        depth = (len(line) - len(line.lstrip())) // 2
        stack = stack[:depth] + [key]
        keys.add(".".join(stack))
    return keys


# Opt-in features: a project without the root never uses them, so the kit citing their keys is not a drift. Keys with a
# documented default the agents apply when the profile omits them are optional too, and so are the project's own
# documents: one the profile does not name is skipped (references/README.md).
OPTIONAL_ROOTS: set[str] = set()
OPTIONAL_KEYS = {
    "tracker.issue_labels.bug", "review.rounds", "deployment.conflict_passes", "deployment.restarts",
    "sprint.lanes", "sprint.watchdog", "sprint.gate_timeout",
    # Optional in the schema: a schema-valid profile may omit every one of them.
    "tracker.story_title", "tracker.story_title.separator", "plans.naming.pattern", "plans.naming.title",
    "plans.naming.max_title_length", "deployment.workflows", "conflicts.generated", "conflicts.ordered",
    "kit.min_version",
    "verify.tool", "verify.maven", "verify.maven.reactor", "verify.maven.formatter", "verify.full", "verify.fast",
    "verify.compile", "verify.format", "verify.coverage_gate", "verify.notes",
}


def check_profile_keys(root: Path, project: Path) -> list[str]:
    defined = _profile_keys(project)
    roots = {key.split(".")[0] for key in defined}
    findings = []
    for path, number, line in _scan(root):
        for match in PROFILE_KEY.finditer(line):
            key = match.group(1)
            if key.startswith("agent_models") or key.rsplit(".", 1)[-1] in FILE_EXTENSIONS:
                continue
            if key in OPTIONAL_KEYS or (key.split(".")[0] in OPTIONAL_ROOTS - roots):
                continue
            clean = key.replace("[]", "")
            if clean in defined:
                continue
            if "[]" in key and clean.split(".")[0] in roots:
                continue
            findings.append(
                f"{_rel(path, root)}:{number}: {key} is not defined in .agents/project-profile.yaml"
            )
    return findings


NEXT_MODES = {"implement", "review", "merge", "revise"}
NEXT_TARGET = re.compile(r"NEXT:\s*(implement|review|merge|revise)\b")
NEXT_HANDLER = ("→", "dispatch", "record it")


def _next_handled(root: Path, mode: str) -> bool:
    for path in sorted(root.glob("kit/skills/story/*.md")) + sorted(root.glob("kit/skills/ship-sprint/*.md")):
        for line in _read(path):
            if f"NEXT: {mode}" in line and any(marker in line for marker in NEXT_HANDLER):
                return True
    return False


def check_next_targets(root: Path) -> list[str]:
    """Every routed NEXT mode must reach an agent; free-form next actions are allowed by the report template.

    `groom` and `ship` are entry modes, never NEXT targets, so a `NEXT: ship` is not routable either — but the
    producer would have to mean it, and the report template lets a human-facing action be free-form.
    """
    return [
        f"{_rel(path, root)}:{number}: NEXT {match.group(1)!r} is not handled by story or ship-sprint"
        for path, number, line in _scan(root)
        for match in NEXT_TARGET.finditer(line)
        if not _next_handled(root, match.group(1))
    ]


def check_skill_outcomes(root: Path) -> list[str]:
    findings = []
    for path in _skill_files(root):
        lines = _read(path)
        enums = {number for number, line in enumerate(lines, 1) if re.search(r"OUTCOME:\s*[a-z]+\|", line)}
        for number in sorted(enums):
            match = re.search(r"OUTCOME:\s*([a-z]+(?:\|[a-z]+)*)", lines[number - 1])
            if not match:
                continue
            for token in match.group(1).split("|"):
                handled = any(
                    f"`{token}`" in other or f"OUTCOME: {token}" in other
                    for index, other in enumerate(lines, 1)
                    if index not in enums
                )
                if not handled:
                    findings.append(
                        f"{_rel(path, root)}:{number}: OUTCOME {token!r} is enumerated but never handled "
                        f"in this skill"
                    )
    return findings


def check_no_model_in_agents(root: Path) -> list[str]:
    findings = []
    for path in _agent_files(root):
        lines = _read(path)
        if not lines or lines[0].strip() != "---":
            continue
        for number, line in enumerate(lines[1:], 2):
            if line.strip() == "---":
                break
            if re.match(r"model\s*:", line):
                findings.append(
                    f"{_rel(path, root)}:{number}: model: in an agent file — models live in opencode.jsonc and the profile's agent_models"
                )
    return findings


NEVER_PROHIBITION = re.compile(r"\bnever\b[^.;]{0,60}\b(?:force|rebase)\b", re.IGNORECASE)


def check_no_force_push(root: Path) -> list[str]:
    findings = []
    for path, number, line in _scan(root):
        if "--force-with-lease" in line:
            findings.append(
                f"{_rel(path, root)}:{number}: --force-with-lease: the workflow never force-pushes, it merges"
            )
            continue
        following = _read(path)[number : number + 2]
        if "resource:" in line and any("effect: deny" in item or "effect: ask" in item for item in following):
            continue
        if NEVER_PROHIBITION.search(line):
            continue
        short_flag = re.search(r"git push\b[^\n]*\s-[A-Za-z]*f", line)
        if "--force" in line or short_flag:
            findings.append(f"{_rel(path, root)}:{number}: force-push instruction: {line.strip()}")
    return findings


HARNESS_LITERAL = re.compile(r"Co-authored-by:\s*\S|noreply@|via (?:OpenCode|Claude Code)\b")
HARNESS_REFERENCE = "kit/references/harnesses.md"


def check_harness_neutral(root: Path) -> list[str]:
    """No agent or skill hard-codes a harness's attribution: the trailers and footers live in the harness reference.

    A literal co-author trailer or footer in an agent credits one harness on every run, whichever runs it. Every agent
    with an *Attribution* section points at the reference instead.
    """
    findings = [
        f"{_rel(path, root)}:{number}: harness-specific attribution ({match.group(0)!r}); use {HARNESS_REFERENCE}"
        for path, number, line in _scan(root)
        for match in [HARNESS_LITERAL.search(line)]
        if match
    ]
    for path in _agent_files(root):
        text = path.read_text()
        if "## Attribution" in text and HARNESS_REFERENCE not in text:
            findings.append(f"{_rel(path, root)}: its Attribution section does not point at {HARNESS_REFERENCE}")
    return findings


def _profile_scalars(root: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    stack: list[str] = []
    for line in _read(root / PROFILE):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("-") or ":" not in stripped:
            continue
        key, _, value = stripped.partition(":")
        if not re.fullmatch(r"[a-z_]+", key.strip()):
            continue
        depth = (len(line) - len(line.lstrip())) // 2
        stack = stack[:depth] + [key.strip()]
        values[".".join(stack)] = value.split("#", 1)[0].strip().strip("'\"")
    return values


def _required(schema: dict, prefix: str = "") -> list[str]:
    keys = []
    for name in schema.get("required", []):
        key = f"{prefix}{name}"
        keys.append(key)
        child = schema.get("properties", {}).get(name, {})
        if child.get("type") == "object":
            keys.extend(_required(child, f"{key}."))
    return keys


def check_profile_required(root: Path, project: Path) -> list[str]:
    """The profile defines every key the schema requires, and `platform` is the one supported value."""
    if not (project / PROFILE).exists():
        return [f"{PROFILE}: missing"]
    try:
        schema = json.loads((root / SCHEMA).read_text())
    except (OSError, ValueError):
        return [f"{SCHEMA}: missing or not JSON"]
    defined = _profile_keys(project)
    findings = [f"{PROFILE}: required key {key} is missing" for key in _required(schema) if key not in defined]
    platform = _profile_scalars(project).get("platform")
    if platform is not None and platform != "github":
        findings.append(f"{PROFILE}: platform {platform!r} is not supported (github)")
    return findings


CLAUDE_STUB = "@AGENTS.md\n"


def _instruction_dirs(root: Path) -> list[Path]:
    dirs = {root}
    for name in ("AGENTS.md", "CLAUDE.md"):
        for path in root.rglob(name):
            parts = path.relative_to(root).parts[:-1]
            if any(part.startswith(".") or part in SKIP_DIRS for part in parts):
                continue
            dirs.add(path.parent)
    return sorted(dirs)


def check_claude_stubs(root: Path) -> list[str]:
    """`AGENTS.md` holds the instructions; a `CLAUDE.md` only imports it, so Claude Code reads the same file.

    Every `AGENTS.md` has a `CLAUDE.md` beside it that is exactly the stub, and no `CLAUDE.md` stands without an
    `AGENTS.md`: anything written into a stub is read by one harness only.
    """
    findings = []
    for folder in _instruction_dirs(root):
        agents, claude = folder / "AGENTS.md", folder / "CLAUDE.md"
        if agents.exists() and not claude.exists():
            findings.append(f"{_rel(claude, root)}: missing; it must be the one-line stub {CLAUDE_STUB.strip()!r}")
        elif claude.exists() and not agents.exists():
            findings.append(f"{_rel(claude, root)}: has no AGENTS.md beside it to import")
        elif claude.exists() and claude.read_text(encoding="utf-8") != CLAUDE_STUB:
            findings.append(f"{_rel(claude, root)}: must be exactly {CLAUDE_STUB.strip()!r}; instructions go in AGENTS.md")
    return findings


RULE_DEFINED = re.compile(r"^- \*\*([A-Z][A-Z0-9]*-\d+) \((MUST|SHOULD|CONSIDER)\)\.\*\*", re.M)
RULE_INDEXED = re.compile(r"^- \*\*([A-Z][A-Z0-9]*-\d+)\*\* \((MUST|SHOULD|CONSIDER)\): ", re.M)
RULE_GROUP = re.compile(r"^### .*\]\(([\w-]+\.md)\)\s*$", re.M)
# The shared text of engineering/README.md that a rule set's own files must not copy.
SHARED_RULE_TEXT = ("| **MUST** | Do it, or record a `Deviation:`.", "You may break a MUST. You may not break it silently.",
                    "**BIND-1 (MUST).**")


def check_rule_sets(root: Path) -> list[str]:
    """A split rule set's index lists every rule its principle files define, once, at the same level and under the
    file that defines it; no rule is defined twice or indexed without a definition; no file of the set copies the
    levels, the deviation protocol or BIND-1 from engineering/README.md (references/engineering/README.md)."""
    findings: list[str] = []
    engineering = root / "kit/references/engineering"
    for index in sorted(engineering.glob("*/README.md")) if engineering.is_dir() else []:
        folder = index.parent
        defined: dict[str, tuple[str, str]] = {}
        for principle in sorted(folder.glob("*.md")):
            text = principle.read_text()
            for needle in SHARED_RULE_TEXT:
                if needle in text:
                    findings.append(f"{_rel(principle, root)}: copies {needle!r} from engineering/README.md")
            if principle.name == "README.md":
                continue
            for rule, level in RULE_DEFINED.findall(text):
                if rule in defined:
                    findings.append(f"{_rel(principle, root)}: {rule} is also defined in {defined[rule][1]}")
                defined[rule] = (level, principle.name)
        indexed: dict[str, tuple[str, str]] = {}
        text = index.read_text()
        groups = [(m.start(), m.group(1)) for m in RULE_GROUP.finditer(text)]
        for m in RULE_INDEXED.finditer(text):
            group = next((name for start, name in reversed(groups) if start < m.start()), "-")
            if m.group(1) in indexed:
                findings.append(f"{_rel(index, root)}: {m.group(1)} is indexed twice")
            indexed[m.group(1)] = (m.group(2), group)
        for rule, (level, name) in sorted(defined.items()):
            if rule not in indexed:
                findings.append(f"{_rel(index, root)}: {rule} ({name}) has no line in the index")
            elif indexed[rule] != (level, name):
                findings.append(f"{_rel(index, root)}: {rule} is indexed as {indexed[rule][0]} under "
                                f"{indexed[rule][1]}, but {name} defines it as {level}")
        for rule in sorted(set(indexed) - set(defined)):
            findings.append(f"{_rel(index, root)}: {rule} is indexed but no principle file defines it")
    return findings


PRINCIPLE_ROW = re.compile(r"^\| \[`([\w-]+\.md)`\]\(\1\) \| `([A-Z]+)-\*` \|", re.M)


def check_principles(root: Path) -> list[str]:
    """Every agent principle has its row in principles/README.md, with the prefix its rules use; every rule the kit
    cites with such a prefix exists; and every agent file names its mode (references/principles/README.md)."""
    folder = root / "kit/references/principles"
    if not (folder / "README.md").exists():
        return []
    findings: list[str] = []
    rows = dict(PRINCIPLE_ROW.findall((folder / "README.md").read_text()))
    defined: set[str] = set()
    for path in sorted(folder.glob("*.md")):
        if path.name == "README.md":
            continue
        if path.name not in rows:
            findings.append(f"{_rel(path, root)}: has no row in principles/README.md")
        for rule, _ in RULE_DEFINED.findall(path.read_text()):
            if rule in defined:
                findings.append(f"{_rel(path, root)}: {rule} is defined twice")
            if path.name in rows and rule.split("-")[0] != rows[path.name]:
                findings.append(f"{_rel(path, root)}: {rule} does not use the prefix {rows[path.name]} of its row")
            defined.add(rule)
    for name in sorted(set(rows) - {p.name for p in folder.glob("*.md")}):
        findings.append(f"kit/references/principles/README.md: lists {name}, which does not exist")
    if rows:
        cited = re.compile(rf"\b(?:{'|'.join(sorted(set(rows.values())))})-\d+\b")
        for path in sorted(root.glob("kit/**/*.md")):
            for number, line in enumerate(_read(path), 1):
                for rule in cited.findall(line):
                    if rule not in defined:
                        findings.append(f"{_rel(path, root)}:{number}: cites {rule}, which no agent principle defines")
    for path in _agent_files(root):
        if path.name == "README.md":
            continue
        section = re.search(r"^## Decisions\n(.*?)(?=^## |\Z)", path.read_text(), re.M | re.S)
        if not section or "Your mode" not in section.group(1):
            findings.append(f"{_rel(path, root)}: names no mode in a `## Decisions` section (principles/decision.md)")
    return findings


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", text)[:3])


def check_min_version(root: Path, project: Path) -> list[str]:
    """The installed kit is at least the version the profile requires (`kit.min_version`)."""
    wanted = _profile_scalars(project).get("kit.min_version")
    have = (root / "kit/VERSION").read_text().strip() if (root / "kit/VERSION").exists() else "0"
    if wanted and _version(have) < _version(wanted):
        return [f"{PROFILE}: requires bir {wanted}, the installed kit is {have}; run python3 ~/.bir/tools/bir.py update"]
    return []


def check_no_shadow(root: Path, project: Path) -> list[str]:
    """No project copy of a kit agent or skill: a harness prefers the project's, so a copy silently wins."""
    agents = [p.stem for p in root.glob("kit/agents/*.md") if p.name != "README.md"]
    skills = [p.parent.name for p in root.glob("kit/skills/*/SKILL.md")]
    candidates = [project / d / f"{a}.md" for d in (".claude/agents", ".opencode/agents", ".agents/agents") for a in agents]
    candidates += [project / d / s for d in (".claude/skills", ".opencode/skills", ".agents/skills") for s in skills]
    candidates += [project / ".claude/skills"] if (project / ".claude/skills").is_symlink() else []
    return [
        f"{_rel(path, project)}: a project copy of a kit agent or skill shadows the shared kit; delete it"
        for path in candidates
        if path.exists() or path.is_symlink()
    ]


NEUTRAL_KEYS = {"name", "description", "subagent_only", "permissions"}


def check_agent_frontmatter(root: Path) -> list[str]:
    """Agent sources use only the neutral frontmatter keys the installer renders."""
    findings = []
    for path in _agent_files(root):
        lines = _read(path)
        if path.name == "README.md" or not lines or lines[0] != "---":
            continue
        for line in lines[1:]:
            if line == "---":
                break
            key = line.split(":", 1)[0]
            if line and not line.startswith(" ") and key not in NEUTRAL_KEYS:
                findings.append(f"{_rel(path, root)}: frontmatter key {key!r} is not in the neutral format")
    return findings


# How a story links its plan: the analyst writes these lines into the story's description, and every agent after it
# reads the plan from there. A reader naming another way would miss the plan.
PLAN_LINK_WRITER = ("kit/agents/analyst.md", ("**Plan:**", "**QA:**"))
PLAN_LINK_READERS = ("kit/agents/developer.md", "kit/agents/reviewer.md", "kit/skills/story/SKILL.md")


def check_plan_link(root: Path) -> list[str]:
    """The analyst writes the `**Plan:**` and `**QA:**` lines; every agent that reads the plan names `**Plan:**`.

    A reader is a file that mentions a plan; a file absent from the kit, or one that never mentions a plan, is not a
    finding.
    """
    findings = []
    writer, lines = PLAN_LINK_WRITER
    if (root / writer).exists():
        text = (root / writer).read_text()
        findings.extend(f"{writer}: never writes the story's {line} line" for line in lines if line not in text)
    for reader in PLAN_LINK_READERS:
        text = (root / reader).read_text() if (root / reader).exists() else ""
        if re.search(r"(?i)\bplan\b", text) and "**Plan:**" not in text:
            findings.append(f"{reader}: reads the plan without naming the story's **Plan:** line")
    return findings


# The QA entry type the code's tests prove. The analyst writes it, and the deployer ticks its checklist items: a writer
# that dropped it would leave every criterion to a person.
QA_COVERED_FILES = ("kit/agents/analyst.md", "kit/playbooks/analyst/qa.md")


def check_qa_covered(root: Path) -> list[str]:
    """The analyst names the `covered` type; a file absent from the kit is not a finding."""
    findings = []
    for name in QA_COVERED_FILES:
        path = root / name
        if path.exists() and "`covered`" not in path.read_text():
            findings.append(f"{name}: never names the `covered` QA type")
    return findings


# A profile value may name an environment variable, `${NAME}` in upper case; the agents read it from the environment
# (kit/README.md, *The profile*). Lower case, `${user}`, is not one of these.
PROFILE_VARIABLE = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")


def _profile_readers(root: Path) -> list[Path]:
    return [p for p in _agent_files(root) + _skill_files(root) + _playbook_files(root) if p.name != "README.md"]


def check_profile_variable_readers(root: Path) -> list[str]:
    """Every agent or skill that reads the profile names the `${NAME}` rule, so none reads a variable as a literal."""
    findings = []
    for path in _profile_readers(root):
        text = path.read_text()
        if PROFILE not in text:
            continue
        if "`${NAME}`" not in text:
            findings.append(f"{_rel(path, root)}: reads the profile without resolving its ${{NAME}} values")
    return findings


def check_profile_variables(root: Path, project: Path) -> list[str]:
    """Every `${NAME}` the profile uses outside a comment is set in the environment this runs in. The obsolete `qa`
    block is skipped: nothing reads it, and `check_obsolete_qa_block` already asks for its removal."""
    findings = []
    seen = set()
    in_qa = False
    for line in _read(project / PROFILE):
        if line[:1] not in ("", " ", "#"):
            in_qa = line.startswith("qa:")
        if in_qa:
            continue
        for name in PROFILE_VARIABLE.findall(line.split("#", 1)[0]):
            if name not in seen and not os.environ.get(name):
                findings.append(f"{PROFILE}: ${{{name}}} is not set in the environment")
            seen.add(name)
    return findings


# The story's `## QA` checklist: the analyst writes its items, the deployer ticks the covered ones by their `AC<n>`
# through qa-checklist.py, and a person ticks the manual ones. A file naming another shape would write items the other cannot find.
QA_CHECKLIST_ITEM = "`- [ ] AC<n> — <title>`"
QA_COVERED_SUFFIX = "` (covered by tests)`"
QA_CHECKLIST_FILES = (
    "kit/agents/analyst.md", "kit/playbooks/analyst/qa.md", "kit/agents/deployer.md", "kit/scripts/qa-checklist.py",
)


def check_qa_checklist(root: Path) -> list[str]:
    """The analyst and the deployer name the same checklist item; a file absent from the kit is not a finding."""
    findings = []
    for name in QA_CHECKLIST_FILES:
        if not (root / name).exists():
            continue
        text = (root / name).read_text()
        if QA_CHECKLIST_ITEM not in text:
            findings.append(f"{name}: never names the QA checklist item {QA_CHECKLIST_ITEM}")
        if QA_COVERED_SUFFIX not in text:
            findings.append(f"{name}: never names the covered checklist suffix {QA_COVERED_SUFFIX}")
    return findings


# The files rewritten in the tight style (one rule per sentence, cases in lists and tables). A file joins this list once
# it is rewritten, and the check keeps it there: no prose sentence over TIGHT_MAX_WORDS, no clause joined by " — ", no
# prose line over TIGHT_MAX_LINE that could be wrapped.
TIGHT_FILES = (
    "kit/agents/analyst.md",
    "kit/playbooks/analyst/bug.md",
    "kit/playbooks/analyst/plan.md",
    "kit/playbooks/analyst/prototype.md",
    "kit/playbooks/analyst/qa.md",
    "kit/playbooks/analyst/revise.md",
    "kit/agents/designer.md",
    "kit/agents/presenter.md",
    "kit/playbooks/presenter/manifest.md",
    "kit/playbooks/presenter/personas.md",
    "kit/playbooks/presenter/publish.md",
    "kit/skills/story/SKILL.md",
    "kit/skills/story/ship.md",
    "kit/skills/story/plan-drift.md",
    "kit/skills/ship-sprint/SKILL.md",
    "kit/skills/ship-sprint/snapshot.md",
    "kit/skills/ship-sprint/adding-a-story.md",
    "kit/skills/ship-sprint/run-file.md",
    "kit/skills/ship-sprint/events-log.md",
    "kit/skills/ship-sprint/unattended-gates.md",
    "kit/agents/developer.md",
    "kit/playbooks/developer/review.md",
    "kit/playbooks/developer/conflict-handoff.md",
    "kit/agents/reviewer.md",
    "kit/playbooks/reviewer/checks.md",
    "kit/playbooks/reviewer/findings.md",
    "kit/playbooks/reviewer/rerun.md",
    "kit/agents/deployer.md",
    "kit/playbooks/deployer/conflict.md",
    "kit/agents/product.md",
    "kit/skills/prd/SKILL.md",
    "kit/skills/slice/SKILL.md",
    "kit/skills/retro-sprint/SKILL.md",
    "kit/skills/ship/SKILL.md",
    "kit/skills/groom/SKILL.md",
    "kit/skills/investigate/SKILL.md",
    "kit/skills/verify/SKILL.md",
    "kit/skills/prd/prd-template.md",
    "kit/skills/README.md",
    "kit/PROFILE.md",
    "kit/references/principles/README.md",
    "kit/references/principles/decision.md",
    "kit/references/principles/evidence.md",
    "kit/references/principles/writes.md",
)
TIGHT_MAX_WORDS = 30
TIGHT_MAX_LINE = 80
# What a wrap never splits: a code span, a link or an image, and a phrase another check matches on one line.
UNBREAKABLE = re.compile(
    r"(?P<ticks>`+)(?!`).*?(?<!`)(?P=ticks)(?!`)"
    r"|!?\[(?:`[^`]*`|[^\]`])*\]\([^)]*\)"
    r"|\b(?:OUTCOME|GATE|NEXT|Conflict-Pass):\s*\S+"
    r"|\bRound\s+\S+\s+—\s+(?:Approved|Changes requested)(?:\s*\(author\))?"
)
# The start of a quote and of a list item, which stay with the text that follows them.
LINE_PREFIX = re.compile(r"\s*(?:>\s?)*\s*(?:(?:[-*+]|\d+[.)])\s+(?:\[[ x]\]\s+)?)?")
# A word that would open a list, a heading, a quote or a table if it started a line.
BLOCK_START = re.compile(r"(?:[-*+]|\d+[.)]|#{1,6}|=+|-{2,})$|[>|]|```|~~~|<!--")


def _prose_sentences(text: str) -> list[tuple[int, str]]:
    """The prose sentences of a markdown file, with their line numbers. Frontmatter, code blocks, tables and headings
    are not prose; inline code counts as one word; each list item is its own sentence."""
    sentences: list[tuple[int, str]] = []
    lines = text.splitlines()
    start = 0
    if lines and lines[0] == "---":
        start = next((i + 1 for i, line in enumerate(lines[1:], 1) if line == "---"), 0)
    fenced = False
    block: list[str] = []
    block_line = 0

    def flush():
        joined = re.sub(r"`[^`]*`", "CODE", " ".join(block))
        for sentence in re.split(r"(?<=[.!?])\s+", joined):
            if sentence.strip():
                sentences.append((block_line, sentence.strip()))
        block.clear()

    for number, line in enumerate(lines[start:], start + 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            flush()
            fenced = not fenced
            continue
        if fenced or not stripped or stripped.startswith(("|", "#")):
            flush()
            continue
        if re.match(r"(?:[-*]|\d+\.)\s", stripped):
            flush()
            stripped = re.sub(r"^(?:[-*]|\d+\.)\s+", "", stripped)
        if not block:
            block_line = number
        block.append(stripped)
    flush()
    return sentences


def _wrap_pieces(text: str) -> list[str]:
    """The pieces of a prose line, without its prefix, that a line break may separate."""
    spans = [m.span() for m in UNBREAKABLE.finditer(text)]
    pieces: list[str] = []
    start = 0
    for space in re.finditer(r"\s+", text):
        following = text[space.end():].split(maxsplit=1)
        if any(a < space.end() and space.start() < b for a, b in spans):
            continue
        if not following or BLOCK_START.match(following[0]):
            continue
        pieces.append(text[start:space.start()])
        start = space.end()
    return [piece for piece in pieces + [text[start:]] if piece.strip()]


def _long_lines(text: str) -> list[tuple[int, int]]:
    """The number and the length of each prose line over TIGHT_MAX_LINE that could be wrapped. Frontmatter, code blocks,
    tables, headings and HTML comments are never wrapped."""
    lines = text.splitlines()
    start = 0
    if lines and lines[0] == "---":
        start = next((i + 1 for i, line in enumerate(lines[1:], 1) if line == "---"), 0)
    found = []
    fence = ""
    comment = False
    for number, line in enumerate(lines[start:], start + 1):
        stripped = line.strip()
        if fence:
            fence = "" if stripped.startswith(fence) else fence
            continue
        if stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            continue
        if comment or stripped.startswith("<!--"):
            comment = "-->" not in stripped
            continue
        if len(line) <= TIGHT_MAX_LINE or stripped.startswith(("|", "#")):
            continue
        if len(_wrap_pieces(line[LINE_PREFIX.match(line).end():])) > 1:
            found.append((number, len(line)))
    return found


def check_tight_style(root: Path) -> list[str]:
    """A file rewritten in the tight style stays in it (TIGHT_FILES); a file absent from the kit is not a finding."""
    findings = []
    for name in TIGHT_FILES:
        path = root / name
        if not path.exists():
            continue
        text = path.read_text()
        for number, length in _long_lines(text):
            findings.append(f"{name}:{number}: a line of {length} characters (at most {TIGHT_MAX_LINE}): wrap it")
        for number, sentence in _prose_sentences(text):
            words = len(sentence.split())
            if words > TIGHT_MAX_WORDS:
                findings.append(f"{name}:{number}: a sentence of {words} words (at most {TIGHT_MAX_WORDS}): "
                                f"{sentence[:60]}…")
            if " — " in sentence:
                findings.append(f"{name}:{number}: a clause joined by ' — ': {sentence[:60]}…")
    return findings


def check_records_setup(root: Path, project: Path) -> list[str]:
    """`.bir/` is ignored: its records reach the repository only on the `bir` branch, through record.py."""
    if not (project / ".git").exists():
        return []
    ignored = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", ".bir/plans/x.md"], capture_output=True)
    if ignored.returncode:
        return [".gitignore: .bir/ is not ignored, so a record (a sprint, a plan, a PRD) could be committed with the "
                "code; run `bir init`"]
    return []


def check_demo_setup(root: Path, project: Path) -> list[str]:
    """A profile with an `environment.sandbox` block: its run folders are ignored, and a plain fetch of this clone
    leaves out the `bir` branch, where the published runs' screenshots live."""
    if "environment.sandbox" not in _profile_keys(project) or not (project / ".git").exists():
        return []
    findings = []
    ignored = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", ".bir/demos/run"], capture_output=True)
    if ignored.returncode:
        findings.append(".gitignore: .bir/ is not ignored, so a demo run could be committed; run `bir init`")
    remote = subprocess.run(["git", "-C", str(project), "remote", "get-url", "origin"], capture_output=True)
    fetch = subprocess.run(["git", "-C", str(project), "config", "--get-all", "remote.origin.fetch"],
                           capture_output=True, text=True).stdout.split()
    if not remote.returncode and "^refs/heads/bir" not in fetch:
        findings.append("git: this clone fetches the bir branch's demo screenshots; run `bir init` to leave it out")
    return findings


# The presenter shows, never verifies: its source names no command that writes the story's description or the board,
# and it pushes only through record.py.
PRESENTER = "kit/agents/presenter.md"
PRESENTER_FORBIDDEN = re.compile(r"^\s*(?:gh issue (?:edit|close|create)|gh project item-edit|git push)\b")


def check_presenter_only_shows(root: Path) -> list[str]:
    lines = _read(root / PRESENTER)
    if not lines:
        return []
    # The frontmatter's denied commands are the point; the body is what the presenter is told to run.
    start = next((n for n, line in enumerate(lines[1:], 2) if line.strip() == "---"), 0) if lines[0] == "---" else 0
    findings = [
        f"{PRESENTER}:{number}: the presenter never runs {line.strip()!r}: a demo ticks, moves and files nothing"
        for number, line in enumerate(lines, 1)
        if number > start and PRESENTER_FORBIDDEN.match(line)
    ]
    for path in sorted(root.glob("kit/playbooks/presenter/*.md")):
        findings.extend(
            f"{_rel(path, root)}:{number}: the presenter never runs {line.strip()!r}: a demo ticks, moves and files nothing"
            for number, line in enumerate(_read(path), 1)
            if PRESENTER_FORBIDDEN.match(line)
        )
    if not any("NEXT: none" in line for line in lines):
        findings.append(f"{PRESENTER}: its report must end the chain with `NEXT: none`")
    return findings


KIT_CHECKS = (
    check_outcomes,
    check_gates,
    check_agent_dispatcher,
    check_retired_keys,
    check_moved_demo_references,
    check_rounds,
    check_conflict_passes,
    check_skill_outcomes,
    check_next_targets,
    check_no_model_in_agents,
    check_no_force_push,
    check_harness_neutral,
    check_agent_frontmatter,
    check_plan_link,
    check_qa_covered,
    check_profile_variable_readers,
    check_qa_checklist,
    check_presenter_only_shows,
    check_rule_sets,
    check_principles,
    check_tight_style,
)
PROJECT_CHECKS = (
    check_obsolete_qa_block,
    check_retired_agents,
    check_retired_profile_keys,
    check_retired_plan_keys,
    check_retired_docs_publish,
    check_retired_demo_keys,
    check_profile_required,
    check_profile_keys,
    check_min_version,
    check_no_shadow,
    check_profile_variables,
    check_records_setup,
    check_demo_setup,
)
BIR = Path(__file__).resolve().parents[2]


def main(project: Path | None = None, root: Path | None = None) -> list[str]:
    """The kit's findings, then the project's when one is given. `root` is the bir checkout (default: this one)."""
    root = Path(root) if root else BIR
    findings: list[str] = []
    for check in KIT_CHECKS:
        findings.extend(check(root))
    if project is not None:
        project = Path(project)
        for check in PROJECT_CHECKS:
            findings.extend(check(root, project))
        findings.extend(check_claude_stubs(project))
    return findings


if __name__ == "__main__":
    problems = main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    for problem in problems:
        print(problem)
    sys.exit(1 if problems else 0)
