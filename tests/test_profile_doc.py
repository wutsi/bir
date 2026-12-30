"""kit/PROFILE.md names every setting of the project profile's schema, so the reference cannot fall behind it."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "kit/project-profile.schema.json"
PAGE = ROOT / "kit/PROFILE.md"
TEMPLATE = ROOT / "templates/project-profile.yaml"


def _resolve(node: dict, schema: dict) -> dict:
    """The node with its `$ref` (`#/$defs/...`) and its `oneOf` / `anyOf` / `allOf` branches merged in."""
    merged = dict(node)
    ref = node.get("$ref")
    if ref:
        target = schema
        for part in ref.lstrip("#/").split("/"):
            target = target[part]
        merged = {**_resolve(target, schema), **{k: v for k, v in node.items() if k != "$ref"}}
    for key in ("oneOf", "anyOf", "allOf"):
        for branch in node.get(key, []):
            branch = _resolve(branch, schema)
            merged.setdefault("properties", {})
            merged["properties"] = {**branch.get("properties", {}), **merged["properties"]}
            if isinstance(branch.get("items"), dict) and "items" not in merged:
                merged["items"] = branch["items"]
            if isinstance(branch.get("additionalProperties"), dict) and "additionalProperties" not in merged:
                merged["additionalProperties"] = branch["additionalProperties"]
    return merged


def _walk(node: dict, path: str, schema: dict, out: set[str]) -> None:
    node = _resolve(node, schema)
    for key, child in (node.get("properties") or {}).items():
        child_path = f"{path}.{key}" if path else key
        out.add(child_path)
        _walk(child, child_path, schema, out)
    items = node.get("items")
    if isinstance(items, dict):
        _walk(items, f"{path}[]", schema, out)
    value = node.get("additionalProperties")
    if isinstance(value, dict):
        if node.get("required") and not node.get("properties"):
            out.update(f"{path}.{key}" for key in node["required"])
        else:
            out.add(f"{path}.<name>")
            _walk(value, f"{path}.<name>", schema, out)


def schema_paths(schema: dict) -> set[str]:
    """Every setting's dotted path: `tracker.statuses.backlog`, `components[].verify`, `environment.<name>.personas.<name>.auth`."""
    out: set[str] = set()
    _walk(schema, "", schema, out)
    return out


def documented(text: str) -> set[str]:
    """Every whole backticked token of the page."""
    return set(re.findall(r"`([^`\n]+)`", text))


class ProfileDocTest(unittest.TestCase):
    def test_schema_paths_follow_the_rules(self):
        schema = {
            "$defs": {"cmds": {"type": "object", "properties": {"full": {"type": "string"}}}},
            "properties": {
                "top": {"type": "string"},
                "verify": {"$ref": "#/$defs/cmds"},
                "list": {"type": "array", "items": {"type": "object", "properties": {"name": {"type": "string"},
                                                                                       "verify": {"oneOf": [{"$ref": "#/$defs/cmds"}, {"type": "string"}]}}}},
                "map": {"type": "object", "additionalProperties": {"type": "object", "properties": {"auth": {"type": "string"}}}},
                "statuses": {"type": "object", "required": ["backlog", "done"], "additionalProperties": {"type": "string"}},
            },
        }
        self.assertEqual(schema_paths(schema), {
            "top", "verify", "verify.full", "list", "list[].name", "list[].verify", "list[].verify.full",
            "map", "map.<name>", "map.<name>.auth", "statuses", "statuses.backlog", "statuses.done",
        })

    def test_whole_tokens_only(self):
        self.assertNotIn("environment.<name>.before", documented("set `environment.<name>.before[].run` first"))
        self.assertIn("environment.<name>.before[].run", documented("set `environment.<name>.before[].run` first"))

    def test_environment_has_only_the_three_named_environments(self):
        schema = json.loads(SCHEMA.read_text())
        self.assertEqual(["viewport", "publish"], list(schema["properties"]["demo"]["properties"]))
        environment = schema["properties"]["environment"]
        self.assertEqual(["sandbox", "test", "production"], environment["propertyNames"]["enum"])
        self.assertIn("environment.<name>.urls", schema_paths(schema))
        self.assertIn("environment.<name>.personas.<name>.auth.type", schema_paths(schema))

    def test_environment_requires_env_is_a_list_of_upper_case_names(self):
        schema = json.loads(SCHEMA.read_text())
        env = schema["$defs"]["environment"]["properties"]["requires"]["properties"]["env"]
        self.assertEqual("array", env["type"])
        self.assertEqual("string", env["items"]["type"])
        pattern = re.compile(env["items"]["pattern"])
        self.assertTrue(pattern.fullmatch("QA_SECRET"))
        self.assertTrue(pattern.fullmatch("INBOX_URL_2"))
        for value in ("qa_secret", "1_TOKEN", "QA-SECRET", "QA SECRET", ""):
            self.assertIsNone(pattern.fullmatch(value), value)
        self.assertIn("environment.<name>.requires", schema_paths(schema))
        self.assertIn("environment.<name>.requires.env", schema_paths(schema))
        self.assertIn("environment.<name>.requires.env", documented(PAGE.read_text()))
        self.assertIn("requires:", TEMPLATE.read_text())

    def test_every_setting_is_documented(self):
        paths = schema_paths(json.loads(SCHEMA.read_text()))
        page = PAGE.read_text() if PAGE.exists() else ""
        missing = sorted(paths - documented(page))
        self.assertEqual(missing, [], f"{PAGE.relative_to(ROOT)} does not name: " + ", ".join(missing))

    def test_verify_accepts_a_tool_or_the_three_commands(self):
        schema = json.loads(SCHEMA.read_text())
        verify = schema["properties"]["verify"]
        self.assertEqual(["maven"], schema["$defs"]["verify"]["properties"]["tool"]["enum"])
        self.assertIn({"required": ["tool"]}, verify["anyOf"])
        self.assertIn({"required": ["full", "fast", "compile"]}, verify["anyOf"])
        self.assertIn("components[].verify.tool", schema_paths(schema))

    def test_verify_maven_options(self):
        schema = json.loads(SCHEMA.read_text())
        verify = schema["$defs"]["verify"]["properties"]["maven"]
        self.assertEqual("object", verify["type"])
        self.assertEqual("string", verify["properties"]["reactor"]["type"])
        self.assertEqual(["spotless", "ktlint"], verify["properties"]["formatter"]["enum"])
        paths = schema_paths(schema)
        self.assertIn("verify.maven", paths)
        self.assertIn("verify.maven.reactor", paths)
        self.assertIn("verify.maven.formatter", paths)
        self.assertIn("components[].verify.maven", paths)
        self.assertIn("components[].verify.maven.reactor", paths)
        self.assertIn("components[].verify.maven.formatter", paths)

    def test_project_documents_are_not_profile_settings(self):
        paths = schema_paths(json.loads(SCHEMA.read_text()))
        for key in ("references", "references.rules", "references.product_doc", "references.design_system",
                    "references.glossary"):
            self.assertNotIn(key, paths)

    def test_template_flow_values_with_special_characters_are_quoted(self):
        text = TEMPLATE.read_text()
        for expected in (
            'auth: { type: form, component: app, login: /login, '
            'username: "${DEMO_ADMIN_USER}", password: "${DEMO_ADMIN_PASSWORD}" }',
            'urls: { app: "${APP_TEST_URL}" }',
            'urls: { app: "https://app.example.com" }',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)


if __name__ == "__main__":
    unittest.main()
