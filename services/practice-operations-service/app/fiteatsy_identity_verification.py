from datetime import datetime, timezone
from typing import Any
import jwt
from fastapi import Depends, Header, HTTPException
from app.config import get_settings
from app.db import get_db
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

PERMISSION = "practice.client.identity.verify"
PURPOSE = "external_client_identity_verification"

async def require_fiteatsy_identity_verification(
    x_fiteatsy_identity_verification: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    if not x_fiteatsy_identity_verification or not settings.fiteatsy_identity_verify_public_key or not settings.fiteatsy_identity_verify_key_id:
        raise HTTPException(401, "Signed Fiteatsy identity verification is required.")
    try:
        header = jwt.get_unverified_header(x_fiteatsy_identity_verification)
        if header.get("kid") != settings.fiteatsy_identity_verify_key_id:
            raise HTTPException(401, "Signed Fiteatsy identity verification is invalid.")
        payload = jwt.decode(
            x_fiteatsy_identity_verification,
            settings.fiteatsy_identity_verify_public_key.replace("\\n", "\n"),
            algorithms=["RS256"], issuer=settings.fiteatsy_identity_verify_issuer,
            audience=settings.fiteatsy_identity_verify_audience,
            options={"require": ["iss", "aud", "sub", "iat", "exp", "jti", "permission", "purpose", "tenant_id", "actor_id", "source_client_id", "nonce"]},
            leeway=5,
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Signed Fiteatsy identity verification is invalid.") from exc
    now = int(datetime.now(timezone.utc).timestamp())
    if payload.get("permission") != PERMISSION or payload.get("purpose") != PURPOSE or int(payload["exp"]) - int(payload["iat"]) > 60 or int(payload["iat"]) > now + 5:
        raise HTTPException(401, "Signed Fiteatsy identity verification is not valid for this operation.")
    if db is None:
        raise HTTPException(503, "Identity verification replay protection is unavailable.")
    try:
        claimed = (await db.execute(text("INSERT INTO fiteatsy_identity_verification_replays(jti,expires_at) VALUES (:jti,to_timestamp(:expires)) ON CONFLICT DO NOTHING RETURNING jti"), {"jti": payload["jti"], "expires": int(payload["exp"])})).scalar_one_or_none()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(503, "Identity verification replay protection is unavailable.") from exc
    if not claimed:
        raise HTTPException(401, "Signed Fiteatsy identity verification has already been used.")
    await db.commit()
    return payload
