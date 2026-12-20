"""External Consultant <-> Fiteatsy connection domain.

The mobile-facing endpoints trust only a short-lived asymmetric assertion
issued by Fiteatsy. A caller supplied user id is never treated as identity.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import hmac
import json
import logging
import secrets
import httpx
from uuid import UUID, uuid4

import jwt
from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import Response
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_db

PIN_ALPHABET = "0123456789"
ALLOWED_SCOPES = {"PROFILE", "HEALTH_SUMMARY", "MEASUREMENTS", "BIOMARKERS", "DIET_PLANS", "APPOINTMENTS"}
CARE_MESSAGE_TEMPLATES = {
    "CLIENT": (
        {"id": "CARE_CLIENT_UPDATE_V1", "category": "GENERAL", "version": "v1", "label": "Share an update", "body": "I would like to share an update about my recent Care information."},
        {"id": "CARE_CLIENT_QUESTION_V1", "category": "GENERAL", "version": "v1", "label": "Ask a question", "body": "I have a question about my current Care information."},
        {"id": "CARE_CLIENT_FOLLOW_UP_V1", "category": "GENERAL", "version": "v1", "label": "Request follow-up", "body": "Could we discuss a helpful next step for my Care information?"},
        {"id": "CARE_CLIENT_NUTRITION_V1", "category": "NUTRITION", "version": "v1", "label": "Nutrition update", "body": "I would like to share an update about my nutrition plan."},
        {"id": "CARE_CLIENT_HYDRATION_V1", "category": "HYDRATION", "version": "v1", "label": "Hydration update", "body": "I would like to share an update about my hydration."},
        {"id": "CARE_CLIENT_MEDICATION_V1", "category": "MEDICATION", "version": "v1", "label": "Medication question", "body": "I have a question about my medication record."},
        {"id": "CARE_CLIENT_ACTIVITY_V1", "category": "ACTIVITY", "version": "v1", "label": "Activity update", "body": "I would like to share an update about my activity."},
        {"id": "CARE_CLIENT_SLEEP_V1", "category": "SLEEP", "version": "v1", "label": "Sleep update", "body": "I would like to share an update about my sleep."},
        {"id": "CARE_CLIENT_MIND_V1", "category": "MIND", "version": "v1", "label": "Mind check-in", "body": "I would like to discuss my recent Mind check-in."},
        {"id": "CARE_CLIENT_RECOVERY_V1", "category": "RECOVERY", "version": "v1", "label": "Recovery question", "body": "I have a question about my Recovery information."},
        {"id": "CARE_CLIENT_HEALTH_REPORTS_V1", "category": "HEALTH_REPORTS", "version": "v1", "label": "Health report question", "body": "I have a question about my health report information."},
        {"id": "CARE_CLIENT_CALM_V1", "category": "CALM", "version": "v1", "label": "Calm update", "body": "I would like to share an update about my recent Calm information."},
        {"id": "CARE_CLIENT_STRESS_V1", "category": "STRESS", "version": "v1", "label": "Stress update", "body": "I would like to share an update about my stress information."},
        {"id": "CARE_CLIENT_BODY_V1", "category": "BODY", "version": "v1", "label": "Body measurement question", "body": "I have a question about my body measurement information."},
        {"id": "CARE_CLIENT_LIFESTYLE_V1", "category": "LIFESTYLE", "version": "v1", "label": "Daily lifestyle update", "body": "I would like to share an update about my daily lifestyle information."},
        {"id": "CARE_CLIENT_GENERAL_V1", "category": "GENERAL", "version": "v1", "label": "General question", "body": "I have a question about my current Care information."},
    ),
    "CONSULTANT": (
        {"id": "CARE_CONSULTANT_CHECK_IN_V1", "category": "GENERAL", "version": "v1", "label": "Check in", "body": "Hello, I am checking in about the Care information you chose to share."},
        {"id": "CARE_CONSULTANT_FOLLOW_UP_V1", "category": "GENERAL", "version": "v1", "label": "Follow up", "body": "Thank you for the update. Please let me know if you would like to discuss a next step."},
        {"id": "CARE_CONSULTANT_NUTRITION_V1", "category": "NUTRITION", "version": "v1", "label": "Nutrition follow-up", "body": "I would like to discuss your recent nutrition information."},
        {"id": "CARE_CONSULTANT_MEDICATION_V1", "category": "MEDICATION", "version": "v1", "label": "Medication follow-up", "body": "I would like to discuss the medication information you chose to share."},
        {"id": "CARE_CONSULTANT_ACTIVITY_V1", "category": "ACTIVITY", "version": "v1", "label": "Activity follow-up", "body": "I would like to discuss your recent activity information."},
        {"id": "CARE_CONSULTANT_SLEEP_V1", "category": "SLEEP", "version": "v1", "label": "Sleep follow-up", "body": "I would like to discuss your recent sleep information."},
        {"id": "CARE_CONSULTANT_RECOVERY_V1", "category": "RECOVERY", "version": "v1", "label": "Recovery follow-up", "body": "I would like to discuss your recent Recovery information."},
        {"id": "CARE_CONSULTANT_MIND_V1", "category": "MIND", "version": "v1", "label": "Mind follow-up", "body": "I would like to discuss your recent Mind check-in."},
        {"id": "CARE_CONSULTANT_EVIDENCE_V1", "category": "HEALTH_EVIDENCE", "version": "v1", "label": "Discuss shared evidence", "body": "I would like to discuss the Care evidence attached to this message."},
        {"id": "CARE_CONSULTANT_HEALTH_INFORMATION_V1", "category": "HEALTH_INFORMATION", "version": "v1", "label": "Request health information", "body": "Please share the health information you would like to discuss."},
        {"id": "CARE_CONSULTANT_ASSESSMENT_FOLLOW_UP_V1", "category": "ASSESSMENT", "version": "v1", "label": "Assessment follow-up", "body": "I would like to follow up on your recent assessment information."},
        {"id": "CARE_CONSULTANT_LAB_REPORT_V1", "category": "LAB_REPORT", "version": "v1", "label": "Lab report follow-up", "body": "I would like to discuss the lab report information you chose to share."},
        {"id": "CARE_CONSULTANT_BODY_MEASUREMENT_V1", "category": "BODY_MEASUREMENT", "version": "v1", "label": "Body measurement follow-up", "body": "I would like to discuss your recent body measurement information."},
        {"id": "CARE_CONSULTANT_RECOMMENDATION_FOLLOW_UP_V1", "category": "RECOMMENDATION", "version": "v1", "label": "Recommendation follow-up", "body": "I would like to follow up on your current Care recommendation."},
        {"id": "CARE_CONSULTANT_CONSULTATION_REQUEST_V1", "category": "CONSULTATION", "version": "v1", "label": "Consultation request", "body": "Please let me know a suitable time to discuss your Care information."},
    ),
}
logger = logging.getLogger(__name__)


class CareEvidenceAuthorityError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def generate_connection_pin(length: int = 6) -> str:
    return "".join(secrets.choice(PIN_ALPHABET) for _ in range(length))


def pin_verifier(pin: str, pepper: str) -> str:
    normalized = "".join(pin.upper().split())
    return hmac.new(pepper.encode(), normalized.encode(), sha256).hexdigest()


def verify_pin(pin: str, verifier: str, pepper: str) -> bool:
    return hmac.compare_digest(pin_verifier(pin, pepper), verifier)


def decode_fiteatsy_identity(token: str, public_key: str, issuer: str, audience: str) -> dict:
    claims = jwt.decode(token, public_key, algorithms=["RS256"], issuer=issuer, audience=audience, options={"require": ["exp", "iat", "iss", "aud", "sub"]})
    if claims.get("actor_type") != "FITEATSY_USER":
        raise jwt.InvalidTokenError("unexpected actor type")
    return claims


def create_fiteatsy_delegation(connection, permission: str, purpose: str) -> str:
    settings = get_settings(); now = datetime.now(timezone.utc)
    claims = {
        "iss": settings.external_fiteatsy_outbound_issuer,
        "sub": str(connection["consultant_id"]),
        "aud": settings.external_fiteatsy_outbound_audience,
        "iat": int(now.timestamp()), "exp": int((now + timedelta(seconds=60)).timestamp()), "jti": str(uuid4()),
        "product": "fiteatsy", "permissions": [permission], "purpose": purpose,
        "actor_type": "EXTERNAL_CONSULTANT", "tenant_id": str(connection["tenant_id"]),
        "connection_id": str(connection["id"]), "fiteatsy_user_id": str(connection["fiteatsy_user_id"]),
        "scopes": list(connection["consented_scopes"] or []),
    }
    key = (settings.external_fiteatsy_outbound_private_key or "").replace("\\n", "\n")
    return jwt.encode(claims, key, algorithm="RS256", headers={"typ": "Zestiva-Delegated-Authority", "kid": settings.external_fiteatsy_outbound_key_id})


class InvitationCreate(BaseModel):
    client_id: str | None = Field(default=None, max_length=120)
    expires_in_hours: int = Field(default=72, ge=1, le=168)
    scopes: list[str] = Field(default_factory=lambda: ["PROFILE", "HEALTH_SUMMARY", "DIET_PLANS", "APPOINTMENTS"])


class PinRedeem(BaseModel):
    pin: str = Field(min_length=6, max_length=32)
    consent_version: str = Field(min_length=1, max_length=40)
    accepted_scopes: list[str]


def public_consultant_projection(row):
    if not row:
        return None
    source = dict(row.get("projection") or {})
    return {
        "id": str(row["profile_id"]),
        "slug": row.get("slug"),
        "display_name": source.get("display_name"),
        "headline": source.get("headline"),
        "profession_code": source.get("profession_code"),
        "specialisations": source.get("specialisations") or [],
        "languages": source.get("languages") or [],
        "profile_photo_url": source.get("profile_photo_url"),
        "verified_qualifications": int(row.get("verified_qualifications") or 0),
    }


async def consultant_projection(db, tenant_id, consultant_id, include_contact=False):
    row = (await db.execute(text("""SELECT p.id::text profile_id,p.slug,v.projection,
      COALESCE(q.verified_qualifications,0)::int verified_qualifications,
      CASE WHEN :include_contact THEN cp.phone_e164 ELSE NULL END phone_e164
      FROM external_consultant_public_profiles p
      JOIN external_consultant_public_profile_versions v ON v.profile_id=p.id AND v.version=p.current_published_version
      LEFT JOIN (SELECT profile_id,COUNT(*) FILTER(WHERE verification_status='VERIFIED' AND (expiry_date IS NULL OR expiry_date>=CURRENT_DATE)) verified_qualifications FROM external_consultant_qualifications GROUP BY profile_id) q ON q.profile_id=p.id
      LEFT JOIN external_consultant_contact_profiles cp ON cp.tenant_id=p.tenant_id AND cp.consultant_user_id=p.consultant_user_id
      WHERE p.tenant_id=:tenant AND p.consultant_user_id=:consultant AND p.status='PUBLISHED'
        AND p.approval_valid=TRUE AND p.suspended_at IS NULL"""), {
          "tenant": tenant_id, "consultant": consultant_id, "include_contact": include_contact
      })).mappings().first()
    result = public_consultant_projection(row)
    if result is not None and include_contact:
        result["phone_e164"] = row.get("phone_e164")
    return result


def pin_status_error(request, error, invitation, now):
    if not invitation:
        return error(request, 404, "CONNECTION_PIN_INVALID", "The Connection PIN is invalid")
    if invitation["status"] == "REDEEMED":
        return error(request, 409, "CONNECTION_PIN_ALREADY_USED", "This Connection PIN has already been used")
    if invitation["status"] == "REVOKED":
        return error(request, 410, "CONNECTION_PIN_REVOKED", "This Connection PIN was revoked by the consultant")
    if invitation["status"] == "EXPIRED" or invitation["expires_at"] <= now:
        return error(request, 410, "CONNECTION_PIN_EXPIRED", "This Connection PIN has expired")
    if invitation["attempt_count"] >= invitation["max_attempts"]:
        return error(request, 429, "CONNECTION_PIN_LOCKED", "This Connection PIN is temporarily unavailable")
    return None


class PinPreview(BaseModel):
    pin: str = Field(min_length=6, max_length=32)


class ConnectionAction(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class ProgrammeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=240)
    starts_on: datetime | None = None
    ends_on: datetime | None = None


class ProgrammeAction(BaseModel):
    action: str = Field(pattern="^(INVITE|ACTIVATE|PAUSE|COMPLETE|CANCEL)$")


class PlanPublication(BaseModel):
    plan_id: str = Field(min_length=1, max_length=120)
    plan_version: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=240)
    content: dict
    idempotency_key: str = Field(min_length=8, max_length=120)


class ActivePlanSelection(BaseModel):
    publication_id: str = Field(min_length=1, max_length=120)


class AppointmentPublication(BaseModel):
    appointment_id: str = Field(min_length=1, max_length=120)
    starts_at: datetime
    ends_at: datetime
    title: str = Field(min_length=1, max_length=240)
    idempotency_key: str = Field(min_length=8, max_length=120)


class CareEvidenceReference(BaseModel):
    id: str = Field(min_length=3, max_length=200)
    kind: str = Field(min_length=2, max_length=40)
    scope: str = Field(pattern="^(HEALTH_SUMMARY|MEASUREMENTS|BIOMARKERS|DIET_PLANS|PROFILE)$")


class CareClientMessage(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    character_count: int = Field(ge=1, le=160)
    character_count_method: str = Field(pattern="^UNICODE_CODE_POINTS_V1$")
    evidence_references: list[CareEvidenceReference] = Field(default_factory=list, max_length=5)
    template_id: str | None = Field(default=None, min_length=1, max_length=80)


class CareConsultantMessage(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    evidence_references: list[CareEvidenceReference] = Field(default_factory=list, max_length=5)
    template_id: str | None = Field(default=None, min_length=1, max_length=80)


def build_router(context_dependency, external_only, error):
    router = APIRouter()

    def response(request, data, status_code=200):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=status_code, content=jsonable_encoder({"success": True, "data": data, "error": None, "request_id": getattr(request.state, "correlation_id", None)}))

    def enabled(request):
        if not get_settings().external_fiteatsy_connection_enabled:
            return error(request, 404, "FEATURE_DISABLED", "Fiteatsy connections are not enabled for this environment")

    def clean_scopes(values):
        scopes = {str(value).upper() for value in values}
        if not scopes or not scopes <= ALLOWED_SCOPES:
            raise ValueError("Connection scopes are invalid")
        return sorted(scopes)

    def fiteatsy_identity(request: Request, authorization: str | None):
        if not authorization or not authorization.startswith("Bearer "):
            return None, error(request, 401, "FITEATSY_IDENTITY_REQUIRED", "A verified Fiteatsy identity is required")
        settings = get_settings()
        try:
            return decode_fiteatsy_identity(authorization[7:], settings.external_fiteatsy_inbound_public_key or "", settings.external_fiteatsy_inbound_issuer, settings.external_fiteatsy_inbound_audience), None
        except jwt.PyJWTError:
            return None, error(request, 401, "FITEATSY_IDENTITY_INVALID", "The Fiteatsy identity assertion is invalid or expired")

    def normalize_client_care_text(value: str) -> str:
        text_value = value.strip()
        # Python's len() counts Unicode code points. The mobile gateway uses
        # Array.from(text).length, giving the same documented contract.
        if not text_value or len(text_value) > 160:
            raise ValueError("Care messages must contain 1 to 160 Unicode characters")
        return text_value

    def normalize_consultant_care_text(value: str) -> str:
        text_value = value.strip()
        if not text_value or len(text_value) > 4000:
            raise ValueError("Consultant Care messages must contain 1 to 4000 Unicode characters")
        return text_value

    def care_templates_for(sender_type: str):
        return [dict(template) for template in CARE_MESSAGE_TEMPLATES[sender_type]]

    def valid_care_template(sender_type: str, template_id: str | None) -> bool:
        return template_id is None or any(template["id"] == template_id for template in CARE_MESSAGE_TEMPLATES[sender_type])

    async def active_mobile_connection(connection_id: str, identity: dict, db: AsyncSession):
        return (await db.execute(text("""SELECT id::text,tenant_id,consultant_id,fiteatsy_user_id,consented_scopes
          FROM external_fiteatsy_connections
          WHERE id=:id AND fiteatsy_user_id=:user AND state='ACTIVE'"""), {
            "id": connection_id, "user": identity["sub"]
        })).mappings().first()

    async def ensure_care_conversation(connection, db: AsyncSession):
        now = datetime.now(timezone.utc)
        row = (await db.execute(text("""INSERT INTO external_fiteatsy_care_conversations(
          id,connection_id,tenant_id,consultant_id,fiteatsy_user_id,status,created_at,updated_at)
          VALUES(:id,:connection,:tenant,:consultant,:user,'OPEN',:now,:now)
          ON CONFLICT(connection_id) DO UPDATE SET updated_at=EXCLUDED.updated_at
          RETURNING id::text"""), {
            "id": uuid4(), "connection": connection["id"], "tenant": connection["tenant_id"],
            "consultant": connection["consultant_id"], "user": connection["fiteatsy_user_id"], "now": now
        })).mappings().one()
        return row["id"]

    def care_message_projection(row):
        item = dict(row)
        references = item.get("evidence_references") or []
        if isinstance(references, str):
            try:
                references = json.loads(references)
            except ValueError:
                references = []
        return {
            "id": str(item["id"]), "sender_type": item["sender_type"], "body": item["body"],
            "character_count": int(item["character_count"]), "evidence_references": references,
            "template_id": item.get("template_id"), "status": item["status"], "sent_at": item["sent_at"], "read_at": item.get("read_at")
        }

    async def care_message_bundle(connection, db: AsyncSession, reader_type: str, limit: int = 30, before: str | None = None):
        now = datetime.now(timezone.utc)
        quota = (await db.execute(text("""SELECT message_count FROM external_fiteatsy_care_daily_quota
          WHERE fiteatsy_user_id=:user AND calendar_day=:day"""), {
            "user": connection["fiteatsy_user_id"], "day": now.date()
        })).scalar_one_or_none()
        next_reset_at = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
        client_quota = {
            "limit": 4, "used": int(quota or 0), "remaining": 4-int(quota or 0),
            "day": now.date().isoformat(), "next_reset_at": next_reset_at.isoformat()
        }
        conversation = (await db.execute(text("""SELECT id::text FROM external_fiteatsy_care_conversations
          WHERE connection_id=:connection"""), {"connection": connection["id"]})).mappings().first()
        page = {"limit": limit, "next_cursor": None, "has_more": False}
        if not conversation:
            return {"conversation_id": None, "messages": [], "unread_count": 0, "client_quota": client_quota, "page": page}
        before_cursor = None
        if before:
            try:
                before_cursor = UUID(before)
            except ValueError:
                raise ValueError("Care message cursor is invalid")
        rows = (await db.execute(text("""WITH cursor AS (
            SELECT sent_at,id FROM external_fiteatsy_care_messages
            WHERE conversation_id=:conversation AND id=:before
          )
          SELECT id::text,sender_type,body,character_count,evidence_references,template_id,status,sent_at,read_at
          FROM external_fiteatsy_care_messages
          WHERE conversation_id=:conversation
            AND (:before IS NULL OR (sent_at,id) < (SELECT sent_at,id FROM cursor))
          ORDER BY sent_at DESC,id DESC
          LIMIT :page_size"""), {
            "conversation": conversation["id"], "before": before_cursor, "page_size": limit + 1
        })).mappings().all()
        page["has_more"] = len(rows) > limit
        page_rows = rows[:limit]
        if page["has_more"] and page_rows:
            page["next_cursor"] = str(page_rows[-1]["id"])
        ordered_rows = list(reversed(page_rows))
        unread_count = (await db.execute(text("""SELECT COUNT(*) FROM external_fiteatsy_care_messages
          WHERE conversation_id=:conversation AND sender_type<>:reader AND read_at IS NULL"""), {
            "conversation": conversation["id"], "reader": reader_type
        })).scalar_one()
        return {
            "conversation_id": conversation["id"],
            "messages": [care_message_projection(row) for row in ordered_rows],
            "unread_count": int(unread_count),
            "client_quota": client_quota,
            "page": page
        }

    async def mark_care_messages_read(connection, actor_type: str, actor_id: str, db: AsyncSession):
        now = datetime.now(timezone.utc)
        rows = (await db.execute(text("""UPDATE external_fiteatsy_care_messages m
          SET status='READ',read_at=:now
          FROM external_fiteatsy_care_conversations c
          WHERE m.conversation_id=c.id AND c.connection_id=:connection
            AND m.sender_type<>:actor_type AND m.read_at IS NULL
          RETURNING m.id,m.tenant_id,m.connection_id"""), {
            "now": now, "connection": connection["id"], "actor_type": actor_type
        })).mappings().all()
        for row in rows:
            await db.execute(text("""INSERT INTO external_fiteatsy_care_message_events(
              id,message_id,connection_id,tenant_id,event_type,actor_type,actor_id,event_data,created_at)
              VALUES(:id,:message,:connection,:tenant,'MESSAGE_READ',:actor_type,:actor,CAST(:data AS JSONB),:now)"""), {
                "id": uuid4(), "message": row["id"], "connection": row["connection_id"], "tenant": row["tenant_id"],
                "actor_type": actor_type, "actor": actor_id, "data": json.dumps({}), "now": now
            })
        await db.commit()
        return len(rows)

    async def create_consultant_care_notification(connection, message_id: str, db: AsyncSession) -> bool:
        """Persist a safe, in-app-only consultant notification without rejecting the message on notification failure."""
        try:
            async with db.begin_nested():
                await db.execute(text("""INSERT INTO practice_notifications(id,tenant_id,client_id,event_type,title,payload,created_at)
                  VALUES(:id,:tenant,NULL,'FITEATSY_CARE_MESSAGE','New Fiteatsy Care message',CAST(:payload AS JSONB),:now)"""), {
                    "id": uuid4(), "tenant": connection["tenant_id"],
                    "payload": json.dumps({"connection_id": connection["id"], "message_id": message_id}),
                    "now": datetime.now(timezone.utc)
                })
            return True
        except Exception:
            logger.warning("fiteatsy_care_consultant_notification_persist_failed", extra={"connection_id": str(connection["id"]), "message_id": str(message_id)})
            return False

    @router.post("/api/v1/practice-operations/fiteatsy-connections/invitations")
    async def create_invitation(request: Request, body: InvitationCreate, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        try: scopes = clean_scopes(body.scopes)
        except ValueError as exc: return error(request, 422, "INVALID_CONNECTION_SCOPE", str(exc))
        settings = get_settings(); now = datetime.now(timezone.utc)
        pin = None; invitation_id = None
        # Six numeric digits intentionally have a small keyspace. Let the
        # database's unique verifier constraint arbitrate concurrent issuers
        # and retry without ever exposing a colliding PIN.
        for _ in range(12):
            candidate = generate_connection_pin(); candidate_id = uuid4()
            inserted = (await db.execute(text("""INSERT INTO external_fiteatsy_connection_invitations(id,tenant_id,consultant_id,intended_client_id,pin_verifier,pin_hint,status,attempt_count,max_attempts,expires_at,requested_scopes,created_at,updated_at)
                VALUES(:id,:tenant,:consultant,:client,:verifier,:hint,'PENDING',0,8,:expires,CAST(:scopes AS JSONB),:now,:now)
                ON CONFLICT(pin_verifier) DO NOTHING RETURNING id"""), {"id": candidate_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"], "client": body.client_id, "verifier": pin_verifier(candidate, settings.external_fiteatsy_pin_pepper or ""), "hint": candidate[-2:], "expires": now + timedelta(hours=body.expires_in_hours), "scopes": json.dumps(scopes), "now": now})).scalar_one_or_none()
            if inserted:
                pin = candidate; invitation_id = candidate_id
                break
        if pin is None or invitation_id is None:
            await db.rollback()
            return error(request, 503, "CONNECTION_PIN_UNAVAILABLE", "A unique Connection PIN could not be issued. Please retry.")
        await db.execute(text("INSERT INTO external_fiteatsy_connection_events(id,tenant_id,invitation_id,event_type,actor_type,actor_id,event_data,created_at) VALUES(:id,:tenant,:invitation,'INVITATION_CREATED','CONSULTANT',:actor,CAST(:data AS JSONB),:now)"), {"id": uuid4(), "tenant": ctx["tenant_id"], "invitation": invitation_id, "actor": ctx["user_id"], "data": json.dumps({"scopes": scopes}), "now": now})
        await db.commit()
        return response(request, {"invitation_id": str(invitation_id), "connection_pin": pin, "expires_at": (now + timedelta(hours=body.expires_in_hours)).isoformat(), "scopes": scopes, "display_once": True}, 201)

    @router.get("/api/v1/practice-operations/fiteatsy-connections")
    async def list_connections(request: Request, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        connections = [dict(row) for row in (await db.execute(text("SELECT id::text,consultant_client_id,state,consent_version,consented_scopes,programme_status,connected_at,disconnected_at FROM external_fiteatsy_connections WHERE tenant_id=:tenant AND consultant_id=:consultant ORDER BY connected_at DESC"), {"tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).mappings().all()]
        invitations = [dict(row) for row in (await db.execute(text("SELECT id::text,intended_client_id,pin_hint,status,expires_at,requested_scopes,created_at FROM external_fiteatsy_connection_invitations WHERE tenant_id=:tenant AND consultant_id=:consultant ORDER BY created_at DESC LIMIT 100"), {"tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).mappings().all()]
        return response(request, {"connections": connections, "invitations": invitations})

    @router.get("/api/v1/practice-operations/fiteatsy-connections/{connection_id}")
    async def connection_details(connection_id: str, request: Request, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        row = (await db.execute(text("SELECT id::text,consultant_client_id,state,consent_version,consented_scopes,programme_status,connected_at,disconnected_at FROM external_fiteatsy_connections WHERE id=:id AND tenant_id=:tenant AND consultant_id=:consultant"), {"id": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).mappings().first()
        if not row: return error(request, 404, "CONNECTION_NOT_FOUND", "The Fiteatsy connection could not be found")
        programmes = [dict(item) for item in (await db.execute(text("SELECT id::text,name,status,starts_on,ends_on,created_at,updated_at FROM external_fiteatsy_programmes WHERE connection_id=:id ORDER BY created_at DESC"), {"id": connection_id})).mappings().all()]
        return response(request, {"connection": dict(row), "programmes": programmes})

    @router.post("/api/v1/practice-operations/fiteatsy-connections/invitations/{invitation_id}/revoke")
    async def revoke_invitation(invitation_id: str, request: Request, body: ConnectionAction, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        now = datetime.now(timezone.utc)
        row = (await db.execute(text("UPDATE external_fiteatsy_connection_invitations SET status='REVOKED',updated_at=:now WHERE id=:id AND tenant_id=:tenant AND consultant_id=:consultant AND status='PENDING' RETURNING id"), {"id": invitation_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"], "now": now})).first()
        if not row: return error(request, 404, "INVITATION_NOT_FOUND", "The pending invitation could not be found")
        await db.execute(text("INSERT INTO external_fiteatsy_connection_events(id,tenant_id,invitation_id,event_type,actor_type,actor_id,event_data,created_at) VALUES(:id,:tenant,:invitation,'INVITATION_REVOKED','CONSULTANT',:actor,CAST(:data AS JSONB),:now)"), {"id": uuid4(), "tenant": ctx["tenant_id"], "invitation": invitation_id, "actor": ctx["user_id"], "data": json.dumps({"reason": body.reason}), "now": now})
        await db.commit(); return response(request, {"invitation_id": invitation_id, "status": "REVOKED"})

    @router.post("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/programmes")
    async def create_programme(connection_id: str, request: Request, body: ProgrammeCreate, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        if body.starts_on and body.ends_on and body.ends_on <= body.starts_on: return error(request, 422, "INVALID_PROGRAMME_WINDOW", "Programme end must be after its start")
        connection = (await db.execute(text("SELECT id FROM external_fiteatsy_connections WHERE id=:id AND tenant_id=:tenant AND consultant_id=:consultant AND state='ACTIVE'"), {"id": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).first()
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        now = datetime.now(timezone.utc); programme_id = uuid4()
        await db.execute(text("INSERT INTO external_fiteatsy_programmes(id,connection_id,tenant_id,consultant_id,name,status,starts_on,ends_on,created_at,updated_at) VALUES(:id,:connection,:tenant,:consultant,:name,'DRAFT',:starts,:ends,:now,:now)"), {"id": programme_id, "connection": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"], "name": body.name, "starts": body.starts_on.date() if body.starts_on else None, "ends": body.ends_on.date() if body.ends_on else None, "now": now})
        await db.commit(); return response(request, {"programme_id": str(programme_id), "status": "DRAFT"}, 201)

    @router.post("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/programmes/{programme_id}/action")
    async def programme_action(connection_id: str, programme_id: str, request: Request, body: ProgrammeAction, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        target = {"INVITE":"INVITED","ACTIVATE":"ACTIVE","PAUSE":"PAUSED","COMPLETE":"COMPLETED","CANCEL":"CANCELLED"}[body.action]
        row = (await db.execute(text("UPDATE external_fiteatsy_programmes SET status=:status,updated_at=:now WHERE id=:id AND connection_id=:connection AND tenant_id=:tenant AND consultant_id=:consultant RETURNING id"), {"status": target, "now": datetime.now(timezone.utc), "id": programme_id, "connection": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).first()
        if not row: return error(request, 404, "PROGRAMME_NOT_FOUND", "The programme could not be found")
        await db.execute(text("UPDATE external_fiteatsy_connections SET programme_status=:status,updated_at=:now WHERE id=:id"), {"status": target, "now": datetime.now(timezone.utc), "id": connection_id})
        await db.commit(); return response(request, {"programme_id": programme_id, "status": target})

    @router.post("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/revoke")
    async def revoke_connection(connection_id: str, request: Request, body: ConnectionAction, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        row = (await db.execute(text("UPDATE external_fiteatsy_connections SET state='REVOKED',disconnected_at=:now,updated_at=:now WHERE id=:id AND tenant_id=:tenant AND consultant_id=:consultant AND state='ACTIVE' RETURNING id"), {"id": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"], "now": datetime.now(timezone.utc)})).first()
        if not row: return error(request, 404, "CONNECTION_NOT_FOUND", "The active Fiteatsy connection could not be found")
        await db.execute(text("INSERT INTO external_fiteatsy_connection_events(id,tenant_id,connection_id,event_type,actor_type,actor_id,event_data,created_at) VALUES(:id,:tenant,:connection,'CONNECTION_REVOKED','CONSULTANT',:actor,CAST(:data AS JSONB),:now)"), {"id": uuid4(), "tenant": ctx["tenant_id"], "connection": connection_id, "actor": ctx["user_id"], "data": json.dumps({"reason": body.reason}), "now": datetime.now(timezone.utc)})
        await db.commit(); return response(request, {"connection_id": connection_id, "state": "REVOKED"})

    async def active_health_connection(connection_id, ctx, db):
        return (await db.execute(text("SELECT id::text,tenant_id,consultant_id,fiteatsy_user_id,consented_scopes FROM external_fiteatsy_connections WHERE id=:id AND tenant_id=:tenant AND consultant_id=:consultant AND state='ACTIVE'"), {"id": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).mappings().first()

    async def care_evidence_from_authority(connection):
        settings = get_settings()
        if not settings.external_fiteatsy_health_access_enabled:
            raise CareEvidenceAuthorityError(404, "FEATURE_DISABLED", "Fiteatsy health access is not enabled")
        if not set(connection["consented_scopes"] or []) & {"PROFILE", "HEALTH_SUMMARY", "MEASUREMENTS", "BIOMARKERS", "DIET_PLANS"}:
            raise CareEvidenceAuthorityError(403, "HEALTH_CONSENT_REQUIRED", "The client has not consented to Care evidence access")
        token = create_fiteatsy_delegation(connection, "fiteatsy.external.health.read", "external_consultant_health")
        url = f"{settings.external_fiteatsy_backend_url.rstrip('/')}/v1/internal/external-consultant-access/{connection['fiteatsy_user_id']}/care-evidence?period=7"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                upstream = await client.get(url, headers={"x-zestiva-delegation": token})
        except httpx.RequestError as exc:
            raise CareEvidenceAuthorityError(503, "FITEATSY_UNAVAILABLE", "Fiteatsy Care evidence is temporarily unavailable") from exc
        if upstream.status_code != 200:
            safe = upstream.json() if upstream.headers.get("content-type", "").startswith("application/json") else {}
            raise CareEvidenceAuthorityError(upstream.status_code, safe.get("error", "FITEATSY_REQUEST_FAILED"), safe.get("message", "Fiteatsy Care evidence could not be retrieved"))
        payload = upstream.json()
        return payload if isinstance(payload, dict) else {}

    async def verify_consultant_care_evidence(connection, references: list[CareEvidenceReference]):
        if not references:
            return []
        payload = await care_evidence_from_authority(connection)
        available = {
            (str(item.get("id")), str(item.get("kind")), str(item.get("scope")))
            for item in payload.get("evidence", [])
            if isinstance(item, dict)
        }
        requested = {(item.id, item.kind, item.scope) for item in references}
        if not requested <= available:
            raise CareEvidenceAuthorityError(403, "CARE_EVIDENCE_NOT_AUTHORIZED", "Selected Care evidence is no longer available to this active connection")
        return [{"id": item.id, "kind": item.kind, "scope": item.scope} for item in references]

    async def notify_fiteatsy_care_message(connection, message_id: str) -> None:
        """Best-effort in-app notification after the durable consultant message has committed."""
        try:
            settings = get_settings()
            token = create_fiteatsy_delegation(connection, "fiteatsy.external.care.notify", "external_consultant_care_notification")
            url = f"{settings.external_fiteatsy_backend_url.rstrip('/')}/v1/internal/external-consultant-access/{connection['fiteatsy_user_id']}/care-message-notifications"
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, headers={"x-zestiva-delegation": token}, json={"messageId": str(message_id)})
            if response.status_code not in (200, 201):
                raise RuntimeError(f"unexpected_status_{response.status_code}")
        except Exception:
            logger.warning("fiteatsy_care_mobile_notification_delivery_failed", extra={"connection_id": str(connection["id"]), "message_id": str(message_id)})

    @router.get("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/health-context")
    async def health_context(connection_id: str, request: Request, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        settings = get_settings()
        if not settings.external_fiteatsy_health_access_enabled: return error(request, 404, "FEATURE_DISABLED", "Fiteatsy health access is not enabled")
        connection = await active_health_connection(connection_id, ctx, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        if not set(connection["consented_scopes"] or []) & {"PROFILE", "HEALTH_SUMMARY", "MEASUREMENTS", "BIOMARKERS"}: return error(request, 403, "HEALTH_CONSENT_REQUIRED", "The client has not consented to health access")
        token = create_fiteatsy_delegation(connection, "fiteatsy.external.health.read", "external_consultant_health")
        url = f"{settings.external_fiteatsy_backend_url.rstrip('/')}/v1/internal/external-consultant-access/{connection['fiteatsy_user_id']}/health-context"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client: upstream = await client.get(url, headers={"x-zestiva-delegation": token})
        except httpx.RequestError: return error(request, 503, "FITEATSY_UNAVAILABLE", "Fiteatsy health data is temporarily unavailable")
        if upstream.status_code != 200:
            safe = upstream.json() if upstream.headers.get("content-type", "").startswith("application/json") else {}
            return error(request, upstream.status_code, safe.get("error", "FITEATSY_REQUEST_FAILED"), safe.get("message", "Fiteatsy health data could not be retrieved"))
        data = upstream.json()
        for report in data.get("reports", []):
            report["file_path"] = f"/api/v1/practice-operations/fiteatsy-connections/{connection_id}/reports/{report['id']}/file"
        return response(request, data)

    @router.get("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/reports/{report_id}/file")
    async def health_report_file(connection_id: str, report_id: str, request: Request, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        settings = get_settings()
        if not settings.external_fiteatsy_health_access_enabled: return error(request, 404, "FEATURE_DISABLED", "Fiteatsy health access is not enabled")
        connection = await active_health_connection(connection_id, ctx, db)
        if not connection or "HEALTH_SUMMARY" not in (connection["consented_scopes"] or []): return error(request, 403, "REPORT_ACCESS_DENIED", "An active consented report connection is required")
        token = create_fiteatsy_delegation(connection, "fiteatsy.external.report.read", "external_consultant_report")
        url = f"{settings.external_fiteatsy_backend_url.rstrip('/')}/v1/internal/external-consultant-access/{connection['fiteatsy_user_id']}/reports/{report_id}/file"
        try:
            async with httpx.AsyncClient(timeout=30.0) as client: upstream = await client.get(url, headers={"x-zestiva-delegation": token})
        except httpx.RequestError: return error(request, 503, "FITEATSY_UNAVAILABLE", "The report file is temporarily unavailable")
        if upstream.status_code != 200: return error(request, upstream.status_code, "REPORT_FILE_UNAVAILABLE", "The report file could not be retrieved")
        headers = {key: value for key, value in upstream.headers.items() if key.lower() in {"content-type", "content-length", "content-disposition"}}
        headers["Cache-Control"] = "no-store, private"
        return Response(content=upstream.content, status_code=200, headers=headers)

    @router.post("/api/v1/fiteatsy-connections/redeem")
    async def redeem_invitation(request: Request, body: PinRedeem, authorization: str | None = Header(None), idempotency_key: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        try: accepted = clean_scopes(body.accepted_scopes)
        except ValueError as exc: return error(request, 422, "INVALID_CONNECTION_SCOPE", str(exc))
        verifier = pin_verifier(body.pin, get_settings().external_fiteatsy_pin_pepper or ""); now = datetime.now(timezone.utc)
        invitation = (await db.execute(text("SELECT * FROM external_fiteatsy_connection_invitations WHERE pin_verifier=:verifier FOR UPDATE"), {"verifier": verifier})).mappings().first()
        if invitation and invitation["status"] == "REDEEMED" and idempotency_key and str(invitation.get("redemption_idempotency_key")) == idempotency_key and invitation["redeemed_by_fiteatsy_user_id"] == identity["sub"]:
            existing = (await db.execute(text("SELECT id::text,state,consented_scopes FROM external_fiteatsy_connections WHERE tenant_id=:tenant AND consultant_id=:consultant AND fiteatsy_user_id=:user"), {"tenant": invitation["tenant_id"], "consultant": invitation["consultant_id"], "user": identity["sub"]})).mappings().first()
            if existing: return response(request, dict(existing), 200)
        denied = pin_status_error(request, error, invitation, now)
        if denied: return denied
        if not set(accepted) <= set(invitation["requested_scopes"] or []):
            return error(request, 422, "CONSENT_SCOPE_EXCEEDS_INVITATION", "Accepted consent exceeds the invited access")
        connection_id = uuid4()
        await db.execute(text("""INSERT INTO external_fiteatsy_connections(id,tenant_id,consultant_id,fiteatsy_user_id,consultant_client_id,state,consent_version,consented_scopes,programme_status,connected_at,updated_at)
            VALUES(:id,:tenant,:consultant,:user,:client,'ACTIVE',:version,CAST(:scopes AS JSONB),'NOT_ENROLLED',:now,:now)
            ON CONFLICT(tenant_id,consultant_id,fiteatsy_user_id) DO UPDATE SET state='ACTIVE',consent_version=EXCLUDED.consent_version,consented_scopes=EXCLUDED.consented_scopes,connected_at=EXCLUDED.connected_at,disconnected_at=NULL,updated_at=EXCLUDED.updated_at RETURNING id"""), {"id": connection_id, "tenant": invitation["tenant_id"], "consultant": invitation["consultant_id"], "user": identity["sub"], "client": invitation["intended_client_id"], "version": body.consent_version, "scopes": json.dumps(accepted), "now": now})
        await db.execute(text("UPDATE external_fiteatsy_connection_invitations SET status='REDEEMED',redeemed_by_fiteatsy_user_id=:user,redemption_idempotency_key=CAST(:key AS UUID),redeemed_at=:now,updated_at=:now WHERE id=:id"), {"user": identity["sub"], "key": idempotency_key, "now": now, "id": invitation["id"]})
        actual = (await db.execute(text("SELECT id FROM external_fiteatsy_connections WHERE tenant_id=:tenant AND consultant_id=:consultant AND fiteatsy_user_id=:user"), {"tenant": invitation["tenant_id"], "consultant": invitation["consultant_id"], "user": identity["sub"]})).scalar_one()
        await db.execute(text("INSERT INTO external_fiteatsy_consents(id,connection_id,consent_version,scopes,decision,actor_fiteatsy_user_id,created_at) VALUES(:id,:connection,:version,CAST(:scopes AS JSONB),'GRANTED',:user,:now)"), {"id": uuid4(), "connection": actual, "version": body.consent_version, "scopes": json.dumps(accepted), "user": identity["sub"], "now": now})
        await db.commit(); return response(request, {"connection_id": str(actual), "state": "ACTIVE", "consented_scopes": accepted}, 201)

    @router.post("/api/v1/fiteatsy-connections/preview")
    async def preview_invitation(request: Request, body: PinPreview, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        _, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        verifier = pin_verifier(body.pin, get_settings().external_fiteatsy_pin_pepper or "")
        row = (await db.execute(text("SELECT pin_hint,requested_scopes,expires_at,status,attempt_count,max_attempts,tenant_id,consultant_id FROM external_fiteatsy_connection_invitations WHERE pin_verifier=:verifier"), {"verifier": verifier})).mappings().first()
        denied = pin_status_error(request, error, row, datetime.now(timezone.utc))
        if denied: return denied
        consultant = await consultant_projection(db, row["tenant_id"], row["consultant_id"])
        return response(request, {"pin_hint": row["pin_hint"], "requested_scopes": row["requested_scopes"], "expires_at": row["expires_at"], "consent_required": True, "consultant": consultant})

    @router.get("/api/v1/fiteatsy-connections")
    async def mobile_connections(request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        rows = []
        for row in (await db.execute(text("SELECT id::text,tenant_id,consultant_id,state,consented_scopes,programme_status,connected_at,disconnected_at FROM external_fiteatsy_connections WHERE fiteatsy_user_id=:user ORDER BY connected_at DESC"), {"user": identity["sub"]})).mappings().all():
            item = dict(row); item["consultant"] = await consultant_projection(db, row["tenant_id"], row["consultant_id"], True); item.pop("tenant_id", None); item.pop("consultant_id", None); rows.append(item)
        return response(request, {"connections": rows})

    @router.get("/api/v1/fiteatsy-connections/{connection_id}")
    async def mobile_connection_details(connection_id: str, request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        row = (await db.execute(text("SELECT id::text,tenant_id,consultant_id,state,consented_scopes,programme_status,connected_at,disconnected_at FROM external_fiteatsy_connections WHERE id=:id AND fiteatsy_user_id=:user"), {"id": connection_id, "user": identity["sub"]})).mappings().first()
        if not row: return error(request, 404, "CONNECTION_NOT_FOUND", "The consultant connection could not be found")
        item = dict(row); item["consultant"] = await consultant_projection(db, row["tenant_id"], row["consultant_id"], True); item.pop("tenant_id", None); item.pop("consultant_id", None)
        return response(request, {"connection": item})

    @router.get("/api/v1/fiteatsy-connections/{connection_id}/diet-plans")
    async def mobile_plans(connection_id: str, request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        rows = [dict(item) for item in (await db.execute(text("""SELECT p.id::text,p.plan_id,p.plan_version,p.title,p.content,p.status,p.published_at,
          (selection.publication_id=p.id) AS is_active
          FROM external_fiteatsy_plan_publications p
          JOIN external_fiteatsy_connections c ON c.id=p.connection_id
          LEFT JOIN external_fiteatsy_active_plan_selections selection ON selection.fiteatsy_user_id=c.fiteatsy_user_id
          WHERE c.id=:id AND c.fiteatsy_user_id=:user AND c.state='ACTIVE' AND c.consented_scopes ? 'DIET_PLANS'
          ORDER BY p.published_at DESC"""), {"id": connection_id, "user": identity["sub"]})).mappings().all()]
        return response(request, {"plans": rows})

    @router.put("/api/v1/fiteatsy-connections/{connection_id}/diet-plans/active")
    async def select_mobile_plan(connection_id: str, request: Request, body: ActivePlanSelection, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        publication = (await db.execute(text("""SELECT p.id FROM external_fiteatsy_plan_publications p
          JOIN external_fiteatsy_connections c ON c.id=p.connection_id
          WHERE p.id=:publication AND c.id=:connection AND c.fiteatsy_user_id=:user
            AND c.state='ACTIVE' AND c.consented_scopes ? 'DIET_PLANS' AND p.status='PUBLISHED'"""), {
          "publication": body.publication_id, "connection": connection_id, "user": identity["sub"]
        })).scalar_one_or_none()
        if not publication: return error(request, 404, "DIET_PLAN_NOT_AVAILABLE", "The published diet plan is not available through this active connection")
        now = datetime.now(timezone.utc)
        await db.execute(text("""INSERT INTO external_fiteatsy_active_plan_selections(fiteatsy_user_id,publication_id,selected_at,updated_at)
          VALUES(:user,:publication,:now,:now)
          ON CONFLICT(fiteatsy_user_id) DO UPDATE SET publication_id=EXCLUDED.publication_id,selected_at=EXCLUDED.selected_at,updated_at=EXCLUDED.updated_at"""), {
          "user": identity["sub"], "publication": publication, "now": now
        })
        await db.commit()
        return response(request, {"publication_id": str(publication), "active": True, "selected_at": now})

    @router.get("/api/v1/fiteatsy-connections/{connection_id}/appointments")
    async def mobile_appointments(connection_id: str, request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        rows = [dict(item) for item in (await db.execute(text("SELECT a.id::text,a.appointment_id,a.title,a.starts_at,a.ends_at,a.status,a.created_at FROM external_fiteatsy_appointments a JOIN external_fiteatsy_connections c ON c.id=a.connection_id WHERE c.id=:id AND c.fiteatsy_user_id=:user AND c.state='ACTIVE' AND c.consented_scopes ? 'APPOINTMENTS' ORDER BY a.starts_at"), {"id": connection_id, "user": identity["sub"]})).mappings().all()]
        return response(request, {"appointments": rows})

    @router.delete("/api/v1/fiteatsy-connections/{connection_id}")
    async def mobile_disconnect(connection_id: str, request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        row = (await db.execute(text("UPDATE external_fiteatsy_connections SET state='DISCONNECTED',disconnected_at=:now,updated_at=:now WHERE id=:id AND fiteatsy_user_id=:user AND state='ACTIVE' RETURNING id"), {"id": connection_id, "user": identity["sub"], "now": datetime.now(timezone.utc)})).first()
        if not row: return error(request, 404, "CONNECTION_NOT_FOUND", "The active consultant connection could not be found")
        await db.commit(); return response(request, {"connection_id": connection_id, "state": "DISCONNECTED"})

    @router.get("/api/v1/fiteatsy-connections/{connection_id}/care-messages")
    async def mobile_care_messages(connection_id: str, request: Request, limit: int = Query(30, ge=1, le=50), before: str | None = Query(None, max_length=36), authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        connection = await active_mobile_connection(connection_id, identity, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        try:
            return response(request, await care_message_bundle(connection, db, "CLIENT", limit=limit, before=before))
        except ValueError as exc:
            return error(request, 422, "INVALID_CARE_MESSAGE_HISTORY", str(exc))

    @router.get("/api/v1/fiteatsy-connections/{connection_id}/care-message-templates")
    async def mobile_care_message_templates(connection_id: str, request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        connection = await active_mobile_connection(connection_id, identity, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        return response(request, {"items": care_templates_for("CLIENT")})

    @router.get("/api/v1/fiteatsy-connections/care-unread")
    async def mobile_care_unread(request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        count = (await db.execute(text("""SELECT COUNT(m.id)::int
          FROM external_fiteatsy_care_messages m
          JOIN external_fiteatsy_care_conversations c ON c.id=m.conversation_id
          JOIN external_fiteatsy_connections x ON x.id=c.connection_id
          WHERE x.fiteatsy_user_id=:user AND x.state='ACTIVE' AND m.sender_type='CONSULTANT' AND m.read_at IS NULL"""), {
            "user": identity["sub"]
        })).scalar_one()
        return response(request, {"unread_count": int(count or 0)})

    @router.post("/api/v1/fiteatsy-connections/{connection_id}/care-messages")
    async def send_mobile_care_message(connection_id: str, request: Request, body: CareClientMessage, authorization: str | None = Header(None), idempotency_key: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        try:
            text_value = normalize_client_care_text(body.text)
            if body.character_count != len(text_value): raise ValueError("Care message character count does not match the submitted text")
            idempotency_uuid = UUID(idempotency_key or "")
        except ValueError as exc:
            return error(request, 422, "INVALID_CARE_MESSAGE", str(exc))
        connection = await active_mobile_connection(connection_id, identity, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        if not valid_care_template("CLIENT", body.template_id):
            return error(request, 422, "INVALID_CARE_TEMPLATE", "The selected Care template is unavailable")
        allowed_scopes = set(connection["consented_scopes"] or [])
        if any(reference.scope not in allowed_scopes for reference in body.evidence_references):
            return error(request, 403, "CARE_EVIDENCE_SCOPE_NOT_AUTHORIZED", "A selected Care reference is not covered by this active connection")
        # This lock serialises the identity's quota and idempotency evaluation
        # across devices and all active consultant conversations.
        await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": f"fiteatsy-care:{identity['sub']}"})
        existing = (await db.execute(text("""SELECT id::text,sender_type,body,character_count,evidence_references,template_id,status,sent_at,read_at
          FROM external_fiteatsy_care_messages WHERE fiteatsy_user_id=:user AND idempotency_key=:key"""), {
            "user": identity["sub"], "key": idempotency_uuid
        })).mappings().first()
        if existing:
            await db.commit()
            return response(request, await care_message_bundle(connection, db, "CLIENT"))
        now = datetime.now(timezone.utc)
        quota = (await db.execute(text("""INSERT INTO external_fiteatsy_care_daily_quota(fiteatsy_user_id,calendar_day,message_count,updated_at)
          VALUES(:user,:day,1,:now)
          ON CONFLICT(fiteatsy_user_id,calendar_day) DO UPDATE SET message_count=external_fiteatsy_care_daily_quota.message_count+1,updated_at=EXCLUDED.updated_at
          WHERE external_fiteatsy_care_daily_quota.message_count < 4
          RETURNING message_count"""), {"user": identity["sub"], "day": now.date(), "now": now})).scalar_one_or_none()
        if quota is None:
            await db.rollback()
            return error(request, 429, "CARE_MESSAGE_DAILY_LIMIT_REACHED", "You can send up to four Care messages per calendar day")
        conversation_id = await ensure_care_conversation(connection, db)
        references = [{"id": item.id, "kind": item.kind, "scope": item.scope} for item in body.evidence_references]
        row = (await db.execute(text("""INSERT INTO external_fiteatsy_care_messages(
          id,conversation_id,connection_id,tenant_id,fiteatsy_user_id,sender_type,sender_id,body,character_count,character_count_method,evidence_references,template_id,idempotency_key,status,sent_at)
          VALUES(:id,:conversation,:connection,:tenant,:user,'CLIENT',:user,:body,:count,'UNICODE_CODE_POINTS_V1',CAST(:references AS JSONB),:template_id,:key,'SENT',:now)
          RETURNING id::text,sender_type,body,character_count,evidence_references,template_id,status,sent_at,read_at"""), {
            "id": uuid4(), "conversation": conversation_id, "connection": connection["id"], "tenant": connection["tenant_id"], "user": identity["sub"],
            "body": text_value, "count": len(text_value), "references": json.dumps(references), "template_id": body.template_id, "key": idempotency_uuid, "now": now
        })).mappings().one()
        await db.execute(text("""INSERT INTO external_fiteatsy_care_message_events(
          id,message_id,connection_id,tenant_id,event_type,actor_type,actor_id,event_data,created_at)
          VALUES(:id,:message,:connection,:tenant,'MESSAGE_PERSISTED','CLIENT',:actor,CAST(:data AS JSONB),:now)"""), {
            "id": uuid4(), "message": row["id"], "connection": connection["id"], "tenant": connection["tenant_id"], "actor": identity["sub"],
            "data": json.dumps({"evidence_reference_count": len(references), "character_count": len(text_value), "template_id": body.template_id}), "now": now
        })
        notification_persisted = await create_consultant_care_notification(connection, row["id"], db)
        if not notification_persisted:
            await db.execute(text("""UPDATE external_fiteatsy_care_message_events
              SET event_data=event_data || CAST(:data AS JSONB)
              WHERE message_id=:message AND event_type='MESSAGE_PERSISTED'"""), {
                "message": row["id"], "data": json.dumps({"consultant_notification": "PENDING"})
            })
        await db.commit()
        return response(request, await care_message_bundle(connection, db, "CLIENT"), 201)

    @router.post("/api/v1/fiteatsy-connections/{connection_id}/care-messages/read")
    async def read_mobile_care_messages(connection_id: str, request: Request, authorization: str | None = Header(None), db: AsyncSession=Depends(get_db)):
        denied = enabled(request)
        if denied: return denied
        identity, denied = fiteatsy_identity(request, authorization)
        if denied: return denied
        connection = await active_mobile_connection(connection_id, identity, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        return response(request, {"marked_read": await mark_care_messages_read(connection, "CLIENT", identity["sub"], db)})

    @router.get("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-messages")
    async def professional_care_messages(connection_id: str, request: Request, limit: int = Query(30, ge=1, le=50), before: str | None = Query(None, max_length=36), ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        connection = await active_health_connection(connection_id, ctx, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        try:
            return response(request, await care_message_bundle(connection, db, "CONSULTANT", limit=limit, before=before))
        except ValueError as exc:
            return error(request, 422, "INVALID_CARE_MESSAGE_HISTORY", str(exc))

    @router.get("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-message-templates")
    async def professional_care_message_templates(connection_id: str, request: Request, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        connection = await active_health_connection(connection_id, ctx, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        return response(request, {"items": care_templates_for("CONSULTANT")})

    @router.get("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-evidence")
    async def professional_care_evidence(connection_id: str, request: Request, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        connection = await active_health_connection(connection_id, ctx, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        try:
            payload = await care_evidence_from_authority(connection)
        except CareEvidenceAuthorityError as exc:
            return error(request, exc.status, exc.code, exc.message)
        return response(request, {"range": payload.get("range"), "evidence": payload.get("evidence", [])})

    @router.post("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-messages")
    async def send_professional_care_message(connection_id: str, request: Request, body: CareConsultantMessage, idempotency_key: str | None = Header(None), ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        try:
            text_value = normalize_consultant_care_text(body.text)
            idempotency_uuid = UUID(idempotency_key) if idempotency_key else None
        except ValueError as exc:
            return error(request, 422, "INVALID_CARE_MESSAGE", str(exc))
        connection = await active_health_connection(connection_id, ctx, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        if not valid_care_template("CONSULTANT", body.template_id):
            return error(request, 422, "INVALID_CARE_TEMPLATE", "The selected Care template is unavailable")
        try:
            references = await verify_consultant_care_evidence(connection, body.evidence_references)
        except CareEvidenceAuthorityError as exc:
            return error(request, exc.status, exc.code, exc.message)
        if idempotency_uuid:
            existing = (await db.execute(text("SELECT id::text FROM external_fiteatsy_care_messages WHERE fiteatsy_user_id=:user AND idempotency_key=:key"), {
                "user": connection["fiteatsy_user_id"], "key": idempotency_uuid
            })).mappings().first()
            if existing:
                return response(request, await care_message_bundle(connection, db, "CONSULTANT"))
        now = datetime.now(timezone.utc)
        conversation_id = await ensure_care_conversation(connection, db)
        row = (await db.execute(text("""INSERT INTO external_fiteatsy_care_messages(
          id,conversation_id,connection_id,tenant_id,fiteatsy_user_id,sender_type,sender_id,body,character_count,character_count_method,evidence_references,template_id,idempotency_key,status,sent_at)
          VALUES(:id,:conversation,:connection,:tenant,:user,'CONSULTANT',:sender,:body,:count,'UNICODE_CODE_POINTS_V1',CAST(:references AS JSONB),:template_id,:key,'SENT',:now)
          RETURNING id::text,sender_type,body,character_count,evidence_references,template_id,status,sent_at,read_at"""), {
            "id": uuid4(), "conversation": conversation_id, "connection": connection["id"], "tenant": connection["tenant_id"], "user": connection["fiteatsy_user_id"], "sender": ctx["user_id"], "body": text_value, "count": len(text_value), "references": json.dumps(references), "template_id": body.template_id, "key": idempotency_uuid, "now": now
        })).mappings().one()
        await db.execute(text("""INSERT INTO external_fiteatsy_care_message_events(
          id,message_id,connection_id,tenant_id,event_type,actor_type,actor_id,event_data,created_at)
          VALUES(:id,:message,:connection,:tenant,'MESSAGE_PERSISTED','CONSULTANT',:actor,CAST(:data AS JSONB),:now)"""), {
            "id": uuid4(), "message": row["id"], "connection": connection["id"], "tenant": connection["tenant_id"], "actor": ctx["user_id"], "data": json.dumps({"evidence_reference_count": len(references), "character_count": len(text_value), "template_id": body.template_id}), "now": now
        })
        await db.commit()
        await notify_fiteatsy_care_message(connection, row["id"])
        return response(request, await care_message_bundle(connection, db, "CONSULTANT"), 201)

    @router.post("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/care-messages/read")
    async def read_professional_care_messages(connection_id: str, request: Request, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        connection = await active_health_connection(connection_id, ctx, db)
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active Fiteatsy connection could not be found")
        return response(request, {"marked_read": await mark_care_messages_read(connection, "CONSULTANT", ctx["user_id"], db)})

    @router.post("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/diet-plans")
    async def publish_plan(connection_id: str, request: Request, body: PlanPublication, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        if not get_settings().external_fiteatsy_diet_publish_enabled: return error(request, 404, "FEATURE_DISABLED", "Fiteatsy Diet Plan delivery is not enabled")
        connection = (await db.execute(text("SELECT id FROM external_fiteatsy_connections WHERE id=:id AND tenant_id=:tenant AND consultant_id=:consultant AND state='ACTIVE' AND consented_scopes ? 'DIET_PLANS'"), {"id": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).first()
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active, consented connection could not be found")
        publication_id = uuid4(); now = datetime.now(timezone.utc)
        row = (await db.execute(text("""INSERT INTO external_fiteatsy_plan_publications(id,connection_id,tenant_id,consultant_id,plan_id,plan_version,title,content,idempotency_key,status,published_at)
            VALUES(:id,:connection,:tenant,:consultant,:plan,:version,:title,CAST(:content AS JSONB),:key,'PUBLISHED',:now) ON CONFLICT(connection_id,idempotency_key) DO UPDATE SET id=external_fiteatsy_plan_publications.id RETURNING id,status,published_at"""), {"id": publication_id, "connection": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"], "plan": body.plan_id, "version": body.plan_version, "title": body.title, "content": json.dumps(body.content), "key": body.idempotency_key, "now": now})).mappings().one()
        await db.commit(); return response(request, dict(row), 201)

    @router.post("/api/v1/practice-operations/fiteatsy-connections/{connection_id}/appointments")
    async def publish_appointment(connection_id: str, request: Request, body: AppointmentPublication, ctx=Depends(context_dependency), db: AsyncSession=Depends(get_db)):
        denied = external_only(request, ctx) or enabled(request)
        if denied: return denied
        if not get_settings().external_fiteatsy_scheduling_enabled: return error(request, 404, "FEATURE_DISABLED", "Fiteatsy scheduling is not enabled")
        if body.ends_at <= body.starts_at: return error(request, 422, "INVALID_APPOINTMENT_WINDOW", "Appointment end must be after its start")
        connection = (await db.execute(text("SELECT id FROM external_fiteatsy_connections WHERE id=:id AND tenant_id=:tenant AND consultant_id=:consultant AND state='ACTIVE' AND consented_scopes ? 'APPOINTMENTS'"), {"id": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"]})).first()
        if not connection: return error(request, 404, "CONNECTION_NOT_FOUND", "An active, consented connection could not be found")
        row = (await db.execute(text("""INSERT INTO external_fiteatsy_appointments(id,connection_id,tenant_id,consultant_id,appointment_id,title,starts_at,ends_at,idempotency_key,status,created_at)
            VALUES(:id,:connection,:tenant,:consultant,:appointment,:title,:starts,:ends,:key,'SCHEDULED',:now) ON CONFLICT(connection_id,idempotency_key) DO UPDATE SET id=external_fiteatsy_appointments.id RETURNING id,status,created_at"""), {"id": uuid4(), "connection": connection_id, "tenant": ctx["tenant_id"], "consultant": ctx["user_id"], "appointment": body.appointment_id, "title": body.title, "starts": body.starts_at, "ends": body.ends_at, "key": body.idempotency_key, "now": datetime.now(timezone.utc)})).mappings().one()
        await db.commit(); return response(request, dict(row), 201)

    return router
