from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat


class _Result:
    def scalar_one_or_none(self):
        return "jti-1"


class _Db:
    def __init__(self):
        self.commits = 0
        self.rollbacks = 0
        self.calls = 0

    async def execute(self, *_args, **_kwargs):
        self.calls += 1
        result = _Result() if self.calls == 1 else _Result()
        result.scalar_one_or_none = lambda: "jti-1" if self.calls == 1 else None
        return result

    async def commit(self):
        self.commits += 1

    async def rollback(self):
        self.rollbacks += 1


@pytest.mark.asyncio
async def test_signed_identity_verification_requires_key_id_and_replay_claim(monkeypatch):
    from app import fiteatsy_identity_verification as verifier

    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
    public_pem = private.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()
    now = datetime.now(timezone.utc)
    token = jwt.encode({
        "iss": "fiteatsy-backend", "aud": "practice-operations-service", "sub": "actor-1",
        "iat": int(now.timestamp()), "exp": int((now + timedelta(seconds=30)).timestamp()),
        "jti": "jti-1", "permission": verifier.PERMISSION,
        "purpose": verifier.PURPOSE, "tenant_id": "tenant-1", "actor_id": "actor-1",
        "source_client_id": "pc-1", "nonce": "nonce-1",
    }, private_pem, algorithm="RS256", headers={"kid": "identity-key-1"})
    monkeypatch.setattr(verifier, "get_settings", lambda: SimpleNamespace(
        fiteatsy_identity_verify_public_key=public_pem,
        fiteatsy_identity_verify_key_id="identity-key-1",
        fiteatsy_identity_verify_issuer="fiteatsy-backend",
        fiteatsy_identity_verify_audience="practice-operations-service",
    ))

    db = _Db()
    claims = await verifier.require_fiteatsy_identity_verification(token, db)
    assert claims["source_client_id"] == "pc-1"
    assert db.commits == 1

    with pytest.raises(Exception):
        await verifier.require_fiteatsy_identity_verification(token, db)

    missing_nonce = jwt.encode({
        "iss": "fiteatsy-backend", "aud": "practice-operations-service", "sub": "actor-1",
        "iat": int(now.timestamp()), "exp": int((now + timedelta(seconds=30)).timestamp()),
        "jti": "jti-missing-nonce", "permission": verifier.PERMISSION,
        "purpose": verifier.PURPOSE, "tenant_id": "tenant-1", "actor_id": "actor-1",
        "source_client_id": "pc-1",
    }, private_pem, algorithm="RS256", headers={"kid": "identity-key-1"})
    with pytest.raises(Exception):
        await verifier.require_fiteatsy_identity_verification(missing_nonce, db)


@pytest.mark.asyncio
async def test_signed_identity_verification_rejects_wrong_key_id(monkeypatch):
    from app import fiteatsy_identity_verification as verifier

    monkeypatch.setattr(verifier, "get_settings", lambda: SimpleNamespace(
        fiteatsy_identity_verify_public_key="not-used",
        fiteatsy_identity_verify_key_id="expected-key",
        fiteatsy_identity_verify_issuer="fiteatsy-backend",
        fiteatsy_identity_verify_audience="practice-operations-service",
    ))
    with pytest.raises(Exception):
        await verifier.require_fiteatsy_identity_verification("eyJhbGciOiJSUzI1NiIsImtpZCI6Indyb25nIn0.x.y", _Db())
