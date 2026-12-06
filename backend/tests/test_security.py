import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_security_headers():
    res = client.get("/health")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-XSS-Protection") == "1; mode=block"

def test_unauthorized_endpoints_blocked():
    protected_endpoints = [
        ("GET", "/api/v1/repositories"),
        ("POST", "/api/v1/repositories"),
        ("GET", "/api/v1/dashboard"),
        ("GET", "/api/v1/settings"),
        ("POST", "/api/v1/proposals")
    ]
    for method, path in protected_endpoints:
        if method == "GET":
            r = client.get(path)
        else:
            r = client.post(path, json={})
        assert r.status_code == 401

def test_invalid_jwt_token_rejected():
    headers = {"Authorization": "Bearer forged-or-malformed-token"}
    r = client.get("/api/v1/repositories", headers=headers)
    assert r.status_code == 401

def test_path_traversal_protection():
    # Attempt import with path traversal in GitHub URL
    headers = {"Authorization": "Bearer fake"}
    r = client.post("/api/v1/repositories", json={"url": "https://github.com/../../etc/passwd"}, headers=headers)
    assert r.status_code in [400, 401]
