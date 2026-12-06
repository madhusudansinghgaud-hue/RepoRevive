import pytest
from app.services.github import calculate_maintenance_risk, GitHubService

def test_risk_calculation_recent_healthy():
    meta = {
        "pushed_at": "2026-11-20T00:00:00Z",
        "archived": False,
        "open_issues_count": 2,
        "stargazers_count": 500,
        "license": {"spdx_id": "MIT"}
    }
    risk = calculate_maintenance_risk(meta)
    assert risk["score"] < 25
    assert risk["category"] == "Healthy"

def test_risk_calculation_abandoned():
    meta = {
        "pushed_at": "2020-01-01T00:00:00Z",
        "archived": True,
        "open_issues_count": 120,
        "stargazers_count": 2,
        "license": None
    }
    risk = calculate_maintenance_risk(meta)
    assert risk["score"] >= 70
    assert risk["is_archived"] is True
    assert "Critical / Abandoned" in risk["category"]
    assert len(risk["evidence"]) >= 3

def test_github_service_headers():
    svc_no_token = GitHubService(token=None)
    headers = svc_no_token._headers()
    assert "Accept" in headers
    assert "Authorization" not in headers

    svc_token = GitHubService(token="my-token-123")
    headers_token = svc_token._headers()
    assert headers_token["Authorization"] == "Bearer my-token-123"
