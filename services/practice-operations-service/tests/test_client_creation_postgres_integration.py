import os
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import uuid4

import asyncpg
import httpx
import pytest
import pytest_asyncio


INTEGRATION_DATABASE_URL = os.getenv("INTEGRATION_DATABASE_URL")
if not INTEGRATION_DATABASE_URL and os.getenv("REQUIRE_INTEGRATION_DATABASE") == "1":
    pytest.fail("INTEGRATION_DATABASE_URL is required for the PostgreSQL client-creation regression")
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


async def seed_client_creation_scope():
    parsed = urlparse(INTEGRATION_DATABASE_URL)
    if parsed.hostname not in {"127.0.0.1", "localhost"} or parsed.path.lstrip("/") != "zestiva_practice_ci":
        raise RuntimeError("Refusing client-creation fixture against a non-disposable PostgreSQL database")
    connection = await asyncpg.connect(INTEGRATION_DATABASE_URL)
    now = datetime.now(timezone.utc)
    try:
        await connection.execute("TRUNCATE external_team_audit_events, external_client_team_assignments, external_practice_clients, external_practice_role_profiles CASCADE")
        await connection.execute("""INSERT INTO external_practice_role_profiles
          (id,tenant_id,user_id,role,status,display_name,profession_code,permission_grants,
           permission_restrictions,practice_wide_client_access,active_from,created_by,created_at,updated_at)
          VALUES($1,'tenant-a','consultant-a','PRACTICE_OWNER','ACTIVE','QA Owner','NUTRITIONIST','[]','[]',TRUE,$2,'fixture',$2,$2)""", uuid4(), now)
        await connection.execute("""INSERT INTO external_practice_role_profiles
          (id,tenant_id,user_id,role,status,display_name,profession_code,permission_grants,
           permission_restrictions,practice_wide_client_access,active_from,created_by,created_at,updated_at)
          VALUES($1,'tenant-b','consultant-b','PRACTICE_OWNER','ACTIVE','QA Owner B','NUTRITIONIST','[]','[]',TRUE,$2,'fixture',$2,$2)""", uuid4(), now)
    finally:
        await connection.close()


def headers(user="consultant-a", tenant="tenant-a"):
    return {"X-User-Id": user, "X-Tenant-Id": tenant, "X-Tenant-Type": "PRACTICE", "X-User-Role": "CONSULTANT"}


@pytest.mark.asyncio
async def test_client_creation_contacts_duplicates_idempotency_and_tenant_isolation():
    await seed_client_creation_scope()
    from app.main import app
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        email_only = await client.post("/api/v1/practice-operations/clients", headers={**headers(), "Idempotency-Key": "email-only"}, json={"first_name": "Email", "last_name": "Only", "email": "email@example.test", "mobile": None})
        mobile_only = await client.post("/api/v1/practice-operations/clients", headers={**headers(), "Idempotency-Key": "mobile-only"}, json={"first_name": "Mobile", "last_name": "Only", "email": None, "mobile": "+919762088888"})
        both = await client.post("/api/v1/practice-operations/clients", headers={**headers(), "Idempotency-Key": "both"}, json={"first_name": "Both", "last_name": "Contacts", "email": "both@example.test", "mobile": "+919700000000"})
        assert [response.status_code for response in (email_only, mobile_only, both)] == [201, 201, 201]

        directory = await client.get("/api/v1/practice-operations/clients?limit=100", headers=headers())
        assert directory.status_code == 200
        rows = {row["clientId"]: row for row in directory.json()["data"]["clients"]}
        for response, expected_name, expected_email, expected_mobile in (
            (email_only, "Email Only", "email@example.test", None),
            (mobile_only, "Mobile Only", None, "919762088888"),
            (both, "Both Contacts", "both@example.test", "919700000000"),
        ):
            row = rows[response.json()["data"]["client"]["id"]]
            assert row["name"] == expected_name
            assert row["email"] == expected_email
            assert row["mobile"] == expected_mobile
            assert row["origin"] == "PRACTICE_CLIENT"
            assert row["healthDataAuthorized"] is False

        duplicate = await client.post("/api/v1/practice-operations/clients", headers={**headers(), "Idempotency-Key": "duplicate"}, json={"first_name": "Duplicate", "last_name": "Email", "email": "email@example.test", "mobile": None})
        assert duplicate.status_code == 409
        replay = await client.post("/api/v1/practice-operations/clients", headers={**headers(), "Idempotency-Key": "email-only"}, json={"first_name": "Changed", "last_name": "Replay", "email": "email@example.test", "mobile": None})
        assert replay.status_code == 201
        assert replay.json()["data"]["client"]["id"] == email_only.json()["data"]["client"]["id"]

        missing_contact = await client.post("/api/v1/practice-operations/clients", headers={**headers(), "Idempotency-Key": "missing"}, json={"first_name": "No", "last_name": "Contact", "email": None, "mobile": None})
        assert missing_contact.status_code == 422
        cross_tenant = await client.post("/api/v1/practice-operations/clients", headers={**headers("consultant-b", "tenant-b"), "Idempotency-Key": "cross-tenant"}, json={"first_name": "Tenant", "last_name": "B", "email": "email@example.test", "mobile": None})
        assert cross_tenant.status_code == 201
        assert cross_tenant.json()["data"]["client"]["id"] != email_only.json()["data"]["client"]["id"]
        unauthorised_scope = await client.post("/api/v1/practice-operations/clients", headers={**headers("consultant-b", "tenant-b"), "X-Tenant-Type": "ZESTIVA_INTERNAL", "Idempotency-Key": "wrong-scope"}, json={"first_name": "Denied", "last_name": "Scope", "email": "denied@example.test", "mobile": None})
        assert unauthorised_scope.status_code == 403
