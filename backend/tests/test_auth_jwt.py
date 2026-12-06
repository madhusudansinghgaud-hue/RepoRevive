import pytest
from app.auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    rate_limiter
)
from jose import jwt
from app.config import settings

def test_password_hashing():
    pwd = "super-secret-password-123"
    hashed = hash_password(pwd)
    assert hashed != pwd
    assert verify_password(pwd, hashed) is True
    assert verify_password("wrong-password", hashed) is False

def test_scrypt_backward_compatibility():
    import hashlib
    salt = "deadbeefdeadbeef"
    pwd = "legacy-password-test"
    scrypt_hash = hashlib.scrypt(pwd.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    legacy_format = f"{salt}:{scrypt_hash}"
    
    assert verify_password(pwd, legacy_format) is True
    assert verify_password("wrong", legacy_format) is False

def test_jwt_token_claims():
    data = {"sub": "user-uuid-123", "email": "test@reporevive.org"}
    token = create_access_token(data)
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    
    assert payload["sub"] == "user-uuid-123"
    assert payload["email"] == "test@reporevive.org"
    assert payload["type"] == "access"
    assert "exp" in payload

def test_refresh_token_generation():
    raw, token_hash, expires_at = create_refresh_token("user-uuid-123")
    assert len(raw) > 30
    assert len(token_hash) == 64
    assert expires_at is not None

def test_rate_limiter():
    client_id = "test-client-ip"
    # Should allow first 10 calls
    for _ in range(10):
        assert rate_limiter.is_allowed(client_id) is True
