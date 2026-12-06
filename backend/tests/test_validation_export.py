import io
import json
import zipfile
import pytest
from pathlib import Path
import app.services.validation as validation
from app.services.validation import run_syntax_validation
from app.services.export import (
    verify_license_allows_export,
    build_json_report,
    build_html_report,
    build_enhanced_repository_zip
)
from app.models import Repository, EnhancementProposal, AnalysisJob

def test_syntax_validation():
    valid_py = "def add(a: int, b: int) -> int:\n    return a + b\n"
    res_valid = run_syntax_validation("calc.py", valid_py)
    assert res_valid["status"] == "passed"

    invalid_py = "def broken(:\n    pass\n"
    res_invalid = run_syntax_validation("broken.py", invalid_py)
    assert res_invalid["status"] == "failed"

def test_license_verification():
    r_mit = Repository(license="MIT", name="user/repo", sha="abc", url="https://github.com/user/repo")
    assert verify_license_allows_export(r_mit) is True

    r_apache = Repository(license="Apache-2.0", name="user/repo", sha="abc", url="https://github.com/user/repo")
    assert verify_license_allows_export(r_apache) is True

    r_none = Repository(license=None, name="user/repo", sha="abc", url="https://github.com/user/repo")
    assert verify_license_allows_export(r_none) is False

    r_custom = Repository(license="Proprietary-Commercial", name="user/repo", sha="abc", url="https://github.com/user/repo")
    assert verify_license_allows_export(r_custom) is False

def test_report_generation():
    repo = Repository(
        id="repo-1",
        name="test/project",
        url="https://github.com/test/project",
        sha="1234567890abcdef",
        license="MIT",
        risk_score=45,
        risk_details={"category": "Moderate", "evidence": ["Inactive commits"]}
    )
    proposal = EnhancementProposal(
        id="prop-1",
        repository_id="repo-1",
        user_id="user-1",
        path="main.py",
        instruction="Fix bare except",
        replacement="def main(): pass",
        diff="--- a/main.py\n+++ b/main.py\n",
        patch_hash="patch123",
        status="verified",
        ai_provider="test_ai"
    )
    analysis = AnalysisJob(
        id="job-1",
        paths=["main.py", "README.md"],
        languages={"Python": 1, "Markdown": 1},
        findings=[]
    )

    json_rep = build_json_report(repo, proposal, analysis)
    assert json_rep["repository"]["name"] == "test/project"
    assert json_rep["enhancement_proposal"]["patch_hash"] == "patch123"

    html_rep = build_html_report(repo, proposal, analysis)
    assert "<!DOCTYPE html>" in html_rep
    assert "test/project" in html_rep

def test_manual_verification_eligibility():
    from app.routers.proposals import manual_verification_eligible

    # No tests / no runner can be signed off by a human.
    assert manual_verification_eligible("verification_incomplete", "verified_no_tests") is True
    assert manual_verification_eligible("verification_incomplete", "unsupported_language") is True

    # A repo whose own tests fail must never be manually unlocked.
    assert manual_verification_eligible("verification_incomplete", "baseline_failed") is False
    assert manual_verification_eligible("verified", "verified_no_tests") is False
    assert manual_verification_eligible("regression_failed", "regression_failed") is False


class _FakeCompletedProcess:
    def __init__(self, returncode: int, stdout: str):
        self.returncode = returncode
        self.stdout = stdout


def _patch_sandbox(monkeypatch, returncode: int, stdout: str):
    monkeypatch.setattr(validation.shutil, "which", lambda name: "docker")

    def fake_run(*args, **kwargs):
        return _FakeCompletedProcess(returncode, stdout)

    monkeypatch.setattr(validation.subprocess, "run", fake_run)


def test_docker_sandbox_python312_no_tests_is_not_a_failure(tmp_path, monkeypatch):
    # Python 3.12+ unittest exits 5 when discovery finds no tests. That must be
    # reported as "no tests" so manual human sign-off stays reachable.
    _patch_sandbox(
        monkeypatch,
        5,
        "----------------------------------------------------------------------\n"
        "Ran 0 tests in 0.000s\n\nNO TESTS RAN\n",
    )
    result = validation.run_docker_sandbox_check(tmp_path, "Python")
    assert result["status"] == "passed_no_tests"


def test_docker_sandbox_failed_tests_still_fail(tmp_path, monkeypatch):
    _patch_sandbox(
        monkeypatch,
        1,
        "Ran 1 test in 0.001s\n\nFAILED (failures=1)\n",
    )
    result = validation.run_docker_sandbox_check(tmp_path, "Python")
    assert result["status"] == "failed"


def test_docker_sandbox_passing_tests(tmp_path, monkeypatch):
    _patch_sandbox(monkeypatch, 0, "Ran 1 test in 0.001s\n\nOK\n")
    result = validation.run_docker_sandbox_check(tmp_path, "Python")
    assert result["status"] == "passed"


def test_docker_daemon_unreachable_is_unavailable(tmp_path, monkeypatch):
    _patch_sandbox(
        monkeypatch,
        1,
        "failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; "
        "check if the path is correct and if the daemon is running\n",
    )
    result = validation.run_docker_sandbox_check(tmp_path, "Python")
    assert result["status"] == "unavailable"


def test_report_records_manual_verification_mode():
    repo = Repository(
        id="repo-m",
        name="test/manual",
        url="https://github.com/test/manual",
        sha="abcdef1234",
        license="MIT",
    )
    proposal = EnhancementProposal(
        id="prop-m",
        repository_id="repo-m",
        user_id="user-1",
        path="main.py",
        instruction="cleanup",
        replacement="x = 1",
        diff="diff",
        patch_hash="h",
        status="verified_manual",
        ai_provider="manual",
    )
    report = build_json_report(repo, proposal, AnalysisJob(id="job-m"))
    assert report["enhancement_proposal"]["verification_mode"] == "manual_human_signoff"
    assert report["enhancement_proposal"]["status"] == "verified_manual"


def test_archive_generation(tmp_path):
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / "main.py").write_text("old content")
    (repo_root / "README.md").write_text("# Readme")

    proposal = EnhancementProposal(
        path="main.py",
        replacement="new enhanced content",
        diff="diff here"
    )
    buf = build_enhanced_repository_zip(repo_root, proposal, {"test": "report"})
    
    with zipfile.ZipFile(buf, "r") as z:
        names = z.namelist()
        assert "main.py" in names
        assert "README.md" in names
        assert "REPOREVIVE_AUDIT_REPORT.json" in names
        assert "REPOREVIVE.patch" in names
        assert z.read("main.py").decode("utf-8") == "new enhanced content"
