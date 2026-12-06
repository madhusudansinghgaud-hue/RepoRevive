import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings

client = TestClient(app)

def test_health_endpoints():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    res_v1 = client.get("/api/v1/health")
    assert res_v1.status_code == 200

def test_auth_registration_and_login():
    email = f"dev_{os.urandom(4).hex()}@example.com"
    pwd = "secure-password-12345"

    # Register
    reg_res = client.post("/api/v1/auth/register", json={"email": email, "password": pwd})
    assert reg_res.status_code == 201
    assert reg_res.json()["email"] == email

    # Duplicate registration conflict
    dup_res = client.post("/api/v1/auth/register", json={"email": email, "password": pwd})
    assert dup_res.status_code == 409

    # Login
    login_res = client.post("/api/v1/auth/login", json={"email": email, "password": pwd})
    assert login_res.status_code == 200
    tokens = login_res.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Protected me endpoint
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email

    # Unauthorized access check
    unauth_res = client.get("/api/v1/repositories")
    assert unauth_res.status_code == 401

def test_user_isolation():
    u1_email = f"user1_{os.urandom(4).hex()}@example.com"
    u2_email = f"user2_{os.urandom(4).hex()}@example.com"
    pwd = "password-for-isolation-test"

    client.post("/api/v1/auth/register", json={"email": u1_email, "password": pwd})
    t1 = client.post("/api/v1/auth/login", json={"email": u1_email, "password": pwd}).json()["access_token"]

    client.post("/api/v1/auth/register", json={"email": u2_email, "password": pwd})
    t2 = client.post("/api/v1/auth/login", json={"email": u2_email, "password": pwd}).json()["access_token"]

    h1 = {"Authorization": f"Bearer {t1}"}
    h2 = {"Authorization": f"Bearer {t2}"}

    # User 1 lists repositories (initially empty)
    r1 = client.get("/api/v1/repositories", headers=h1)
    assert r1.status_code == 200
    assert len(r1.json()) == 0

    # User 1 dashboard
    dash1 = client.get("/api/v1/dashboard", headers=h1)
    assert dash1.status_code == 200
    assert dash1.json()["total_repositories"] == 0

def test_settings_endpoint():
    email = f"settings_{os.urandom(4).hex()}@example.com"
    pwd = "secure-password-12345"
    client.post("/api/v1/auth/register", json={"email": email, "password": pwd})
    t = client.post("/api/v1/auth/login", json={"email": email, "password": pwd}).json()["access_token"]
    h = {"Authorization": f"Bearer {t}"}

    res = client.get("/api/v1/settings", headers=h)
    assert res.status_code == 200
    data = res.json()
    assert "ai_provider_active" in data
    assert "embedding_dimension" in data
