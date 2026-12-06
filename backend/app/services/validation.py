import ast
import os
import re
import shutil
import tempfile
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional
from app.config import settings

def run_syntax_validation(path: str, content: str) -> Dict[str, Any]:
    """Runs compiler/AST syntax validation without executing code on host."""
    ext = Path(path).suffix.lower()
    if ext == ".py":
        try:
            ast.parse(content, filename=path)
            return {
                "status": "passed",
                "message": "Python AST parse succeeded cleanly without syntax defects.",
                "details": "AST compiled without SyntaxError."
            }
        except SyntaxError as e:
            return {
                "status": "failed",
                "message": f"SyntaxError at line {e.lineno}: {e.msg}",
                "details": str(e)
            }
    elif ext in [".json"]:
        import json
        try:
            json.loads(content)
            return {"status": "passed", "message": "Valid JSON format.", "details": "JSON parser succeeded."}
        except Exception as e:
            return {"status": "failed", "message": f"Invalid JSON syntax: {str(e)}", "details": str(e)}
    else:
        # Heuristic / unsupported syntax validator for this extension
        return {
            "status": "skipped",
            "message": f"Dedicated offline AST validator not available for {ext}.",
            "details": "Requires Docker regression check."
        }

def run_docker_sandbox_check(root_dir: Path, language: str) -> Dict[str, Any]:
    """
    Executes tests inside a hardened, isolated Docker container:
    - Non-root user (UID 65534: nobody)
    - Read-only root filesystem and read-only source volume
    - Network disabled (--network=none)
    - Dropped capabilities (--cap-drop=ALL, no-new-privileges)
    - Strict memory (256MB) and CPU (0.5 cores) quotas
    - Isolated tmpfs
    - PIDs limit (64)
    - Short execution timeout (60 seconds)
    """
    if not shutil.which("docker"):
        return {
            "status": "unavailable",
            "exit_code": None,
            "log": "Docker is not available on host system.",
            "error": "Docker binary not found in PATH."
        }

    lang = language.lower()
    if "python" in lang:
        image = settings.PYTHON_TEST_IMAGE
        cmd = ["python", "-m", "unittest", "discover", "-v"]
    elif "javascript" in lang or "typescript" in lang or "node" in lang:
        image = settings.NODE_TEST_IMAGE
        cmd = ["node", "--test"]
    elif "ruby" in lang:
        image = settings.RUBY_TEST_IMAGE
        # Discover Test::Unit/minitest files without assuming Rake or Bundler is
        # available (the sandbox image is dependency-free and offline). If no
        # files exist we emit a zero-test line so the caller records
        # "no tests" instead of a false pass.
        ruby_runner = (
            "files = (Dir.glob('test/**/*_test.rb') + Dir.glob('test/**/test_*.rb')).uniq.sort\n"
            "if files.empty?\n"
            "  puts '0 runs, 0 assertions, 0 failures, 0 errors, 0 skips'\n"
            "  exit 0\n"
            "end\n"
            "files.each { |f| require File.expand_path(f) }"
        )
        cmd = ["ruby", "-Ilib", "-Itest", "-e", ruby_runner]
    else:
        return {
            "status": "skipped",
            "exit_code": None,
            "log": f"Automated test runner not configured for language: {language}",
            "error": "Unsupported test runner"
        }

    container_name = f"reporevive-sandbox-{os.urandom(8).hex()}"
    args = [
        "docker", "run",
        "--name", container_name,
        "--rm",
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=64",
        "--memory=256m",
        "--cpus=0.5",
        "--user=65534:65534",
        "--tmpfs=/tmp:rw,noexec,nosuid,size=32m",
        "-e", "PYTHONDONTWRITEBYTECODE=1",
        "-v", f"{str(root_dir.resolve())}:/work:ro",
        "-w", "/work",
        image,
        *cmd
    ]

    try:
        proc = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=60,
            text=True
        )
        output = proc.stdout[:16000]
        # Check if any tests were actually discovered and run
        no_tests = bool(re.search(
            r'Ran 0 tests|# tests 0|0 passing|0 runs, 0 assertions|0 tests, 0 assertions|NO TESTS RAN',
            output, re.IGNORECASE
        ))
        # The Docker CLI failing to reach the daemon is an environment problem,
        # not a test failure. Report it as unavailable so the caller keeps the
        # export locked with the correct reason instead of blaming the repo.
        daemon_unreachable = bool(re.search(
            r'failed to connect to the docker API|Cannot connect to the Docker daemon|error during connect|Is the docker daemon running',
            output,
            re.IGNORECASE
        ))
        if daemon_unreachable:
            return {
                "status": "unavailable",
                "exit_code": proc.returncode,
                "log": output,
                "error": "Docker daemon unreachable"
            }
        # Python 3.12+ makes unittest exit with code 5 when discovery finds no
        # tests. That is "no tests", not a failing suite, so it must not be
        # classified as baseline_failed (which would permanently lock export).
        if proc.returncode == 0 or (no_tests and proc.returncode == 5):
            if no_tests:
                status = "passed_no_tests"
            else:
                status = "passed"
        else:
            status = "failed"

        return {
            "status": status,
            "exit_code": proc.returncode,
            "log": output,
            "error": None
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "failed",
            "exit_code": -1,
            "log": "Execution timed out after 60 seconds (protection against infinite loops).",
            "error": "Timeout"
        }
    except Exception as e:
        return {
            "status": "unavailable",
            "exit_code": -1,
            "log": f"Failed to launch Docker container: {str(e)}",
            "error": str(e)
        }
    finally:
        try:
            subprocess.run(["docker", "rm", "-f", container_name], capture_output=True, timeout=5)
        except Exception:
            pass

def classify_regression_status(baseline_status: str, changed_status: str) -> str:
    """Map a baseline/changed sandbox result pair to an overall verdict.

    Kept as a pure function so the fail-closed rules are easy to reason about
    and test independently of Docker.
    """
    if baseline_status == "unavailable" or changed_status == "unavailable":
        return "docker_unavailable"
    if baseline_status == "skipped" or changed_status == "skipped":
        return "unsupported_language"
    if baseline_status == "failed":
        # The repository's own suite already fails before the change, so the
        # failure cannot be attributed to the enhancement.
        return "baseline_failed"
    if baseline_status == "passed" and changed_status == "passed":
        return "verified"
    if changed_status == "failed" and baseline_status == "passed":
        return "regression_failed"
    if baseline_status == "passed_no_tests" or changed_status == "passed_no_tests":
        return "verified_no_tests"
    return "regression_failed"


def execute_regression_suite(
    repo_root: Path,
    target_path: str,
    replacement: str,
    primary_language: str
) -> Dict[str, Any]:
    """
    Creates isolated before-and-after copies to verify that changes
    do not cause regressions in baseline tests.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        before_dir = tmp_path / "baseline"
        after_dir = tmp_path / "enhanced"

        shutil.copytree(repo_root, before_dir)
        shutil.copytree(repo_root, after_dir)

        # Apply enhancement to after_dir
        enhanced_file = after_dir / target_path
        enhanced_file.parent.mkdir(parents=True, exist_ok=True)
        enhanced_file.write_text(replacement, encoding="utf-8")

        baseline_res = run_docker_sandbox_check(before_dir, primary_language)
        changed_res = run_docker_sandbox_check(after_dir, primary_language)

        # Determine overall verification status (fail closed)
        overall_status = classify_regression_status(
            baseline_res["status"], changed_res["status"]
        )

        return {
            "overall_status": overall_status,
            "baseline": baseline_res,
            "changed": changed_res
        }
