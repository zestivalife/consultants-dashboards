import json
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import asyncpg
import httpx
import jwt
import pytest
import pytest_asyncio
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


INTEGRATION_DATABASE_URL = os.getenv("INTEGRATION_DATABASE_URL")
pytestmark = pytest.mark.skipif(not INTEGRATION_DATABASE_URL, reason="isolated PostgreSQL integration database is required")


@pytest_asyncio.fixture(autouse=True)
async def isolated_application_pool():
    import app.db as database
    if database._engine is not None:
        await database._engine.dispose()
    database._engine = None
    database._factory = None
    yield
    if database._engine is not None:
        await database._engine.dispose()
    database._engine = None
    database._factory = None


def professional_headers(user: str = "care-consultant", tenant: str = "care-tenant") -> dict[str, str]:
    return {"X-User-Id": user, "X-Tenant-Id": tenant, "X-Tenant-Type": "PRACTICE", "X-User-Role": "CONSULTANT"}


def mobile_assertion(key, user_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": user_id, "actor_type": "FITEATSY_USER", "iss": "fiteatsy-care-test", "aud": "nuetra-care-test",
        "iat": now, "exp": now + timedelta(minutes=5)
    }, key, algorithm="RS256")


async def seed_connection() -> tuple[str, str]:
    connection = await asyncpg.connect(INTEGRATION_DATABASE_URL)
    connection_id, now = str(uuid4()), datetime.now(timezone.utc)
    try:
        await connection.execute("""TRUNCATE external_fiteatsy_care_message_events, external_fiteatsy_care_daily_quota,
          external_fiteatsy_care_messages, external_fiteatsy_care_conversations, external_fiteatsy_connections,
          external_practice_role_profiles, practice_tenant_configuration CASCADE""")
        await connection.execute("""INSERT INTO practice_tenant_configuration
          (tenant_id,profession,capabilities,terminology,profile,version,updated_by,updated_at)
          VALUES('care-tenant','WELLNESS_CONSULTANT','["CLIENT_CRM"]','{}','{}',1,'fixture',$1)""", now)
        await connection.execute("""INSERT INTO external_practice_role_profiles
          (id,tenant_id,user_id,role,status,profession_code,permission_grants,permission_restrictions,
           practice_wide_client_access,active_from,created_by,created_at,updated_at)
          VALUES($1,'care-tenant','care-consultant','PRACTITIONER','ACTIVE','WELLNESS_CONSULTANT','[]','[]',FALSE,$2,'fixture',$2,$2)""", uuid4(), now)
        await connection.execute("""INSERT INTO external_fiteatsy_connections
          (id,tenant_id,consultant_id,fiteatsy_user_id,consultant_client_id,state,consent_version,
           consented_scopes,programme_status,connected_at,updated_at)
          VALUES($1,'care-tenant','care-consultant','care-mobile-user','care-client','ACTIVE','v1',
           '["HEALTH_SUMMARY","MEASUREMENTS"]','ACTIVE',$2,$2)""", connection_id, now)
    finally:
        await connection.close()
    return connection_id, "care-mobile-user"


@pytest.mark.asyncio
async def test_care_messages_enforce_connection_scope_unicode_quota_idempotency_and_client360_readback():
    connection_id, user_id = await seed_connection()
    from app.config import get_settings
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    settings = get_settings()
    settings.external_fiteatsy_connection_enabled = True
    settings.external_fiteatsy_inbound_issuer = "fiteatsy-care-test"
    settings.external_fiteatsy_inbound_audience = "nuetra-care-test"
    settings.external_fiteatsy_inbound_public_key = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    from app.main import app
    mobile_headers = {"Authorization": f"Bearer {mobile_assertion(key, user_id)}", "Idempotency-Key": str(uuid4())}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        body = {
            "text": "🙂" * 160, "character_count": 160, "character_count_method": "UNICODE_CODE_POINTS_V1",
            "evidence_references": [{"id": "score:fixture", "kind": "score", "scope": "HEALTH_SUMMARY"}]
        }
        sent = await client.post(f"/api/v1/fiteatsy-connections/{connection_id}/care-messages", headers=mobile_headers, json=body)
        assert sent.status_code == 201, sent.text
        sent_data = sent.json()["data"]
        assert sent_data["messages"][0]["body"] == "🙂" * 160
        assert {key: sent_data["client_quota"][key] for key in ("limit", "used", "remaining", "day")} == {
            "limit": 4, "used": 1, "remaining": 3, "day": datetime.now(timezone.utc).date().isoformat()
        }
        assert datetime.fromisoformat(sent_data["client_quota"]["next_reset_at"]).tzinfo is not None

        duplicate = await client.post(f"/api/v1/fiteatsy-connections/{connection_id}/care-messages", headers=mobile_headers, json=body)
        assert duplicate.status_code == 200, duplicate.text
        assert duplicate.json()["data"]["client_quota"]["used"] == 1

        scope_denied = await client.post(f"/api/v1/fiteatsy-connections/{connection_id}/care-messages", headers={**mobile_headers, "Idempotency-Key": str(uuid4())}, json={
            **body, "text": "Scope check", "character_count": 11,
            "evidence_references": [{"id": "biomarker:fixture", "kind": "biomarker", "scope": "BIOMARKERS"}]
        })
        assert scope_denied.status_code == 403

        for index in range(2, 5):
            reply = await client.post(f"/api/v1/fiteatsy-connections/{connection_id}/care-messages", headers={**mobile_headers, "Idempotency-Key": str(uuid4())}, json={
                **body, "text": f"Message {index}", "character_count": len(f"Message {index}"), "evidence_references": []
            })
            assert reply.status_code == 201, reply.text
        limited = await client.post(f"/api/v1/fiteatsy-connections/{connection_id}/care-messages", headers={**mobile_headers, "Idempotency-Key": str(uuid4())}, json={
            **body, "text": "The fifth message", "character_count": 17, "evidence_references": []
        })
        assert limited.status_code == 429

        templates = await client.get(f"/api/v1/fiteatsy-connections/{connection_id}/care-message-templates", headers=mobile_headers)
        assert templates.status_code == 200, templates.text
        assert {item["category"] for item in templates.json()["data"]["items"]} >= {
            "NUTRITION", "HYDRATION", "MEDICATION", "ACTIVITY", "SLEEP", "MIND", "RECOVERY",
            "HEALTH_REPORTS", "CALM", "STRESS", "BODY", "LIFESTYLE", "GENERAL",
        }
        assert all(item["version"] == "v1" for item in templates.json()["data"]["items"])

        latest_window = await client.get(f"/api/v1/fiteatsy-connections/{connection_id}/care-messages?limit=2", headers=mobile_headers)
        assert latest_window.status_code == 200, latest_window.text
        latest_data = latest_window.json()["data"]
        assert len(latest_data["messages"]) == 2
        assert latest_data["page"]["has_more"] is True
        assert latest_data["page"]["next_cursor"]
        earlier_window = await client.get(
            f"/api/v1/fiteatsy-connections/{connection_id}/care-messages?limit=2&before={latest_data['page']['next_cursor']}",
            headers=mobile_headers,
        )
        assert earlier_window.status_code == 200, earlier_window.text
        assert len(earlier_window.json()["data"]["messages"]) == 2
        assert earlier_window.json()["data"]["page"]["has_more"] is False

        professional = await client.get(f"/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-messages", headers=professional_headers())
        assert professional.status_code == 200, professional.text
        assert len(professional.json()["data"]["messages"]) == 4
        professional_templates = await client.get(
            f"/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-message-templates",
            headers=professional_headers(),
        )
        assert professional_templates.status_code == 200, professional_templates.text
        assert {item["category"] for item in professional_templates.json()["data"]["items"]} >= {
            "NUTRITION", "MEDICATION", "ACTIVITY", "SLEEP", "RECOVERY", "MIND", "HEALTH_EVIDENCE",
            "HEALTH_INFORMATION", "ASSESSMENT", "LAB_REPORT", "BODY_MEASUREMENT", "RECOMMENDATION", "CONSULTATION",
        }
        consultant_text = "Thank you. I have received your message. " + ("x" * 400)
        consultant_reply = await client.post(
            f"/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-messages",
            headers={**professional_headers(), "Idempotency-Key": str(uuid4())},
            json={"text": consultant_text, "template_id": "CARE_CONSULTANT_FOLLOW_UP_V1", "evidence_references": []},
        )
        assert consultant_reply.status_code == 201, consultant_reply.text
        consultant_data = consultant_reply.json()["data"]
        assert consultant_data["client_quota"]["used"] == 4
        assert any(message["body"] == consultant_text and message["template_id"] == "CARE_CONSULTANT_FOLLOW_UP_V1" for message in consultant_data["messages"])
        reread = await client.post(f"/api/v1/fiteatsy-connections/{connection_id}/care-messages/read", headers=mobile_headers)
        assert reread.status_code == 200, reread.text

    database = await asyncpg.connect(INTEGRATION_DATABASE_URL)
    try:
        event_data = await database.fetchval("SELECT event_data FROM external_fiteatsy_care_message_events WHERE event_type='MESSAGE_PERSISTED' LIMIT 1")
        assert "🙂" not in json.dumps(event_data)
        assert await database.fetchval("SELECT COUNT(*) FROM external_fiteatsy_care_messages") == 5
        assert await database.fetchval("SELECT COUNT(*) FROM external_fiteatsy_care_message_events WHERE event_type='MESSAGE_READ'") >= 1
    finally:
        await database.close()
