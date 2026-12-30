"""Tests for verify.py: Maven commands, offline fallback, 429 retries and profile overrides."""

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIR = Path(__file__).resolve().parents[1]
SCRIPT = BIR / "kit/scripts/verify.py"
_spec = importlib.util.spec_from_file_location("verify", SCRIPT)
verify = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verify)

PROFILE = """# profile

locks: {}

verify:
  tool: maven

components:
  - name: api
    path: services/api # the API service
    kind: service
    title_prefix: api
  - name: app
    path: "."
    kind: service
    title_prefix: app
"""

FAKE_MVN = """#!/bin/sh
printf '%s\\n' "$*" >> "$BIR_VERIFY_LOG"
printf '%s\\n' "$0" >> "$BIR_VERIFY_WRAPPER_LOG"
pwd >> "$BIR_VERIFY_CWD_LOG"
case " $* " in
  *" -o "*)
    if [ -n "$BIR_VERIFY_OFFLINE_MISS" ] && [ -f "$BIR_VERIFY_OFFLINE_MISS" ]; then
      echo "[ERROR] Cannot access central in offline mode and the artifact com.acme:lib:jar:1.0 has not been downloaded from it before."
      exit 1
    fi
    ;;
esac
if [ -n "$BIR_VERIFY_FAIL" ] && [ -f "$BIR_VERIFY_FAIL" ]; then
  echo "BUILD FAILURE"
  exit 1
fi
if [ -n "$BIR_VERIFY_429_ONCE" ] && [ -f "$BIR_VERIFY_429_ONCE" ]; then
  rm -f "$BIR_VERIFY_429_ONCE"
  echo "[ERROR] Failed to read artifact: status code: 429, reason phrase: Too Many Requests"
  echo "Retry-After: 0"
  exit 1
fi
if [ -n "$BIR_VERIFY_429_ALWAYS" ] && [ -f "$BIR_VERIFY_429_ALWAYS" ]; then
  echo "[ERROR] Failed to read artifact: status code: 429, reason phrase: Too Many Requests"
  echo "Retry-After: 0"
  exit 1
fi
echo "BUILD SUCCESS"
exit 0
"""


class VerifyTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "project"
        self.root.mkdir()
        self.log = Path(self._tmp.name) / "mvn.log"
        self.cwd = Path(self._tmp.name) / "cwd.log"
        self.wrapper_log = Path(self._tmp.name) / "wrapper.log"
        (self.root / ".agents").mkdir()
        (self.root / ".agents/project-profile.yaml").write_text(PROFILE)
        self.write_wrapper(self.root / "mvnw")

    def tearDown(self):
        self._tmp.cleanup()

    def write_wrapper(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(FAKE_MVN)
        path.chmod(0o755)

    def env(self, **extra):
        env = {**os.environ, "BIR_VERIFY_LOG": str(self.log), "BIR_VERIFY_CWD_LOG": str(self.cwd),
               "BIR_VERIFY_WRAPPER_LOG": str(self.wrapper_log)}
        env.update({key: str(value) for key, value in extra.items()})
        return env

    def wrappers(self):
        return self.wrapper_log.read_text().splitlines() if self.wrapper_log.exists() else []

    def run_verify(self, *args, env=None, cwd=None):
        result = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.root, env=env or self.env(),
                                capture_output=True, text=True)
        return result

    def invocations(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def replace_profile(self, old: str, new: str):
        path = self.root / ".agents/project-profile.yaml"
        path.write_text(path.read_text().replace(old, new))

    def test_full_maps_to_maven_verify_offline_first(self):
        result = self.run_verify("full", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -f services/api/pom.xml verify"], self.invocations())
        self.assertEqual([str(self.root.resolve())], self.cwd.read_text().splitlines())

    def test_compile_maps_to_test_compile_for_the_root_component(self):
        result = self.run_verify("compile", "app")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -Pfast test-compile"], self.invocations())

    def test_fast_turns_touched_test_files_into_surefire_classes(self):
        result = self.run_verify(
            "fast", "api", "--tests", "services/api/src/test/java/com/acme/OrderServiceTest.java",
            "--tests", "services/api/src/test/java/com/acme/OtherTest.java",
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -Pfast -f services/api/pom.xml test -Dtest=OrderServiceTest,OtherTest -DfailIfNoTests=false"],
            self.invocations(),
        )

    def test_fast_strips_the_kt_suffix(self):
        result = self.run_verify(
            "fast", "api", "--tests", "services/api/src/test/kotlin/com/acme/OrderServiceTest.kt",
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -Pfast -f services/api/pom.xml test -Dtest=OrderServiceTest -DfailIfNoTests=false"],
            self.invocations(),
        )

    def test_format_maps_to_spotless_apply(self):
        result = self.run_verify("format", "app")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o spotless:apply"], self.invocations())

    def test_missing_wrapper_uses_mvn_from_the_path(self):
        (self.root / "mvnw").unlink()
        bin_dir = Path(self._tmp.name) / "bin"
        self.write_wrapper(bin_dir / "mvn")
        env = self.env(PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        result = self.run_verify("compile", "app", env=env)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -Pfast test-compile"], self.invocations())
        self.assertEqual([f"{bin_dir}/mvn"], self.wrappers())

    def test_a_component_wrapper_wins_over_the_repository_wrapper(self):
        self.write_wrapper(self.root / "services/api/mvnw")
        result = self.run_verify("compile", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -Pfast -f services/api/pom.xml test-compile"], self.invocations())
        self.assertEqual(["./services/api/mvnw"], self.wrappers())

    def test_an_offline_cache_miss_retries_online(self):
        miss = self.root / "miss"
        miss.write_text("")
        result = self.run_verify("full", "api", env=self.env(BIR_VERIFY_OFFLINE_MISS=miss))
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -f services/api/pom.xml verify", "-B -ntp -f services/api/pom.xml verify"],
            self.invocations(),
        )

    def test_a_real_failure_does_not_retry_online(self):
        fail = self.root / "fail"
        fail.write_text("")
        result = self.run_verify("full", "api", env=self.env(BIR_VERIFY_FAIL=fail))
        self.assertEqual(1, result.returncode)
        self.assertEqual(["-B -ntp -o -f services/api/pom.xml verify"], self.invocations())
        self.assertIn("BUILD FAILURE", result.stdout)

    def test_online_skips_the_offline_attempt(self):
        result = self.run_verify("full", "api", "--online")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -f services/api/pom.xml verify"], self.invocations())

    def test_http_429_retries_then_succeeds(self):
        once = self.root / "429"
        once.write_text("")
        result = self.run_verify("full", "api", "--online", env=self.env(BIR_VERIFY_429_ONCE=once))
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -f services/api/pom.xml verify", "-B -ntp -f services/api/pom.xml verify"],
            self.invocations(),
        )

    def test_http_429_stops_after_three_attempts(self):
        always = self.root / "429"
        always.write_text("")
        result = self.run_verify("full", "api", "--online", env=self.env(BIR_VERIFY_429_ALWAYS=always))
        self.assertEqual(1, result.returncode)
        self.assertEqual(3, len(self.invocations()))

    def test_429_backoff_doubles_without_a_retry_after_header(self):
        self.assertEqual(2, verify.retry_delay("status code: 429", 0))
        self.assertEqual(4, verify.retry_delay("status code: 429", 1))
        self.assertEqual(4, verify.retry_delay("status code: 429", 2))
        self.assertEqual(0, verify.retry_delay("Retry-After: 0", 0))

    def test_a_command_override_runs_with_placeholders(self):
        profile = (self.root / ".agents/project-profile.yaml").read_text().replace(
            "  tool: maven\n",
            "  tool: maven\n"
            "  format: \"printf '%s %s\\\\n' format {path} {tests} >> \\\"$BIR_VERIFY_LOG\\\"\"\n"
            "  fast: \"printf '%s %s\\\\n' fast {tests} >> \\\"$BIR_VERIFY_LOG\\\"\"\n",
        )
        (self.root / ".agents/project-profile.yaml").write_text(profile)
        result = self.run_verify("format", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["format services/api"], self.invocations())
        result = self.run_verify(
            "fast", "api", "--tests", "services/api/src/test/java/com/acme/OrderServiceTest.java"
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["fast OrderServiceTest"], self.invocations()[1:])

    def test_the_component_override_wins_key_by_key(self):
        profile = (self.root / ".agents/project-profile.yaml").read_text().replace(
            "    title_prefix: api\n",
            "    title_prefix: api\n"
            "    verify:\n"
            "      format: \"printf '%s\\\\n' component-format >> \\\"$BIR_VERIFY_LOG\\\"\"\n",
        )
        (self.root / ".agents/project-profile.yaml").write_text(profile)
        self.assertEqual(0, self.run_verify("format", "api").returncode)
        self.assertEqual(["component-format"], self.invocations())
        self.assertEqual(0, self.run_verify("compile", "api").returncode)
        self.assertEqual(["component-format", "-B -ntp -o -Pfast -f services/api/pom.xml test-compile"],
                         self.invocations())

    def test_profile_variables_are_resolved_from_the_environment(self):
        profile = (self.root / ".agents/project-profile.yaml").read_text().replace(
            "    path: services/api # the API service\n", "    path: ${BIR_VERIFY_API_PATH} # the API service\n"
        )
        (self.root / ".agents/project-profile.yaml").write_text(profile)
        result = self.run_verify("compile", "api", env=self.env(BIR_VERIFY_API_PATH="services/api"))
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -Pfast -f services/api/pom.xml test-compile"], self.invocations())

    def test_an_unset_profile_variable_is_an_error(self):
        profile = (self.root / ".agents/project-profile.yaml").read_text().replace(
            "    path: services/api # the API service\n", "    path: ${BIR_VERIFY_UNSET} # the API service\n"
        )
        (self.root / ".agents/project-profile.yaml").write_text(profile)
        env = self.env()
        env.pop("BIR_VERIFY_UNSET", None)
        result = self.run_verify("compile", "api", env=env)
        self.assertEqual(2, result.returncode)
        self.assertIn("BIR_VERIFY_UNSET", result.stderr)

    def test_unknown_component_is_an_error(self):
        result = self.run_verify("compile", "nope")
        self.assertEqual(2, result.returncode)
        self.assertIn("nope", result.stderr)

    def test_fast_without_tests_is_an_error(self):
        result = self.run_verify("fast", "api")
        self.assertEqual(2, result.returncode)
        self.assertIn("--tests", result.stderr)

    def test_unknown_tool_is_an_error(self):
        profile = (self.root / ".agents/project-profile.yaml").read_text().replace("tool: maven", "tool: gradle")
        (self.root / ".agents/project-profile.yaml").write_text(profile)
        result = self.run_verify("compile", "app")
        self.assertEqual(2, result.returncode)
        self.assertIn("gradle", result.stderr)

    def test_an_explicit_command_without_a_tool_still_runs(self):
        profile = (self.root / ".agents/project-profile.yaml").read_text().replace(
            "  tool: maven\n", "  full: \"printf '%s\\\\n' explicit >> \\\"$BIR_VERIFY_LOG\\\"\"\n"
        )
        (self.root / ".agents/project-profile.yaml").write_text(profile)
        result = self.run_verify("full", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["explicit"], self.invocations())

    def test_reactor_commands_take_the_module_from_the_reactor_root(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: \".\"\n"
        )
        result = self.run_verify("full", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -pl services/api -am verify"], self.invocations())

    def test_reactor_compile_adds_pfast(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: \".\"\n"
        )
        result = self.run_verify("compile", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -Pfast -pl services/api -am test-compile"], self.invocations())

    def test_reactor_fast_adds_pfast_and_ignores_modules_without_the_tests(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: \".\"\n"
        )
        result = self.run_verify(
            "fast", "api", "--tests", "services/api/src/test/java/com/acme/OrderServiceTest.java"
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -Pfast -pl services/api -am test -Dtest=OrderServiceTest "
             "-DfailIfNoTests=false -Dsurefire.failIfNoSpecifiedTests=false"],
            self.invocations(),
        )

    def test_reactor_format_runs_without_am(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: \".\"\n"
        )
        result = self.run_verify("format", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -pl services/api spotless:apply"], self.invocations())

    def test_reactor_ktlint_formatter_runs_the_antrun_goal(self):
        self.replace_profile(
            "  tool: maven\n",
            "  tool: maven\n  maven:\n    reactor: \".\"\n    formatter: ktlint\n",
        )
        result = self.run_verify("format", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o -pl services/api antrun:run@ktlint-format"], self.invocations())

    def test_non_reactor_ktlint_formatter_runs_the_antrun_goal(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    formatter: ktlint\n"
        )
        result = self.run_verify("format", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -f services/api/pom.xml antrun:run@ktlint-format"], self.invocations()
        )

    def test_a_component_formatter_override_wins_over_the_profile(self):
        self.replace_profile(
            "    title_prefix: api\n",
            "    title_prefix: api\n"
            "    verify:\n"
            "      maven:\n"
            "        formatter: ktlint\n",
        )
        result = self.run_verify("format", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -f services/api/pom.xml antrun:run@ktlint-format"], self.invocations()
        )

    def test_a_component_maven_override_keeps_the_profile_reactor(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: \".\"\n"
        )
        self.replace_profile(
            "    title_prefix: api\n",
            "    title_prefix: api\n"
            "    verify:\n"
            "      maven:\n"
            "        formatter: ktlint\n",
        )
        result = self.run_verify("format", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -pl services/api antrun:run@ktlint-format"], self.invocations()
        )

    def test_an_explicit_format_command_wins_over_the_formatter(self):
        self.replace_profile(
            "  tool: maven\n",
            "  tool: maven\n"
            "  maven:\n"
            "    formatter: ktlint\n"
            "  format: \"printf '%s\\\\n' explicit-format >> \\\"$BIR_VERIFY_LOG\\\"\"\n",
        )
        result = self.run_verify("format", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["explicit-format"], self.invocations())

    def test_an_unknown_formatter_is_an_error(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    formatter: google\n"
        )
        result = self.run_verify("format", "api")
        self.assertEqual(2, result.returncode)
        self.assertIn("google", result.stderr)
        self.assertIn("ktlint", result.stderr)
        self.assertIn("spotless", result.stderr)

    def test_a_reactor_in_a_subdirectory_uses_its_wrapper_and_pom(self):
        path = self.root / ".agents/project-profile.yaml"
        path.write_text(
            "verify:\n"
            "  tool: maven\n"
            "  maven:\n"
            "    reactor: backend\n\n"
            "components:\n"
            "  - name: api\n"
            "    path: backend/services/api\n"
            "    kind: service\n"
            "    title_prefix: api\n"
        )
        self.write_wrapper(self.root / "backend/mvnw")
        result = self.run_verify("full", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -f backend/pom.xml -pl services/api -am verify"], self.invocations()
        )
        self.assertEqual(["./backend/mvnw"], self.wrappers())

    def test_a_reactor_without_a_wrapper_falls_back_to_the_repository_wrapper(self):
        path = self.root / ".agents/project-profile.yaml"
        path.write_text(
            "verify:\n"
            "  tool: maven\n"
            "  maven:\n"
            "    reactor: backend\n\n"
            "components:\n"
            "  - name: api\n"
            "    path: backend/services/api\n"
            "    kind: service\n"
            "    title_prefix: api\n"
        )
        result = self.run_verify("full", "api")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["./mvnw"], self.wrappers())

    def test_a_component_equal_to_the_reactor_runs_the_whole_reactor(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: \".\"\n"
        )
        result = self.run_verify("full", "app")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(["-B -ntp -o verify"], self.invocations())

    def test_a_component_outside_the_reactor_is_an_error(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: backend\n"
        )
        result = self.run_verify("compile", "api")
        self.assertEqual(2, result.returncode)
        self.assertIn("services/api", result.stderr)
        self.assertIn("reactor", result.stderr)

    def test_a_reactor_offline_cache_miss_retries_online(self):
        self.replace_profile(
            "  tool: maven\n", "  tool: maven\n  maven:\n    reactor: \".\"\n"
        )
        miss = self.root / "miss"
        miss.write_text("")
        result = self.run_verify("full", "api", env=self.env(BIR_VERIFY_OFFLINE_MISS=miss))
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            ["-B -ntp -o -pl services/api -am verify", "-B -ntp -pl services/api -am verify"],
            self.invocations(),
        )


if __name__ == "__main__":
    unittest.main()
