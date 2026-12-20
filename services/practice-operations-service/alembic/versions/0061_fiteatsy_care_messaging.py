"""Add governed Care messaging for active Fiteatsy consultant connections."""
from alembic import op

revision = "0061_fiteatsy_care_messaging"
down_revision = "0060_diet_rejection"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE external_fiteatsy_care_conversations (
      id UUID PRIMARY KEY,
      connection_id UUID NOT NULL UNIQUE REFERENCES external_fiteatsy_connections(id) ON DELETE RESTRICT,
      tenant_id VARCHAR(80) NOT NULL,
      consultant_id VARCHAR(120) NOT NULL,
      fiteatsy_user_id VARCHAR(120) NOT NULL,
      status VARCHAR(20) NOT NULL DEFAULT 'OPEN',
      created_at TIMESTAMPTZ NOT NULL,
      updated_at TIMESTAMPTZ NOT NULL,
      CONSTRAINT ck_ext_fit_care_conversation_status CHECK(status IN ('OPEN','CLOSED'))
    )""")
    op.execute("CREATE INDEX ix_ext_fit_care_conversation_owner ON external_fiteatsy_care_conversations(tenant_id,consultant_id,updated_at DESC)")
    op.execute("""CREATE TABLE external_fiteatsy_care_messages (
      id UUID PRIMARY KEY,
      conversation_id UUID NOT NULL REFERENCES external_fiteatsy_care_conversations(id) ON DELETE RESTRICT,
      connection_id UUID NOT NULL REFERENCES external_fiteatsy_connections(id) ON DELETE RESTRICT,
      tenant_id VARCHAR(80) NOT NULL,
      fiteatsy_user_id VARCHAR(120) NOT NULL,
      sender_type VARCHAR(20) NOT NULL,
      sender_id VARCHAR(120),
      body TEXT NOT NULL,
      character_count SMALLINT NOT NULL,
      character_count_method VARCHAR(40) NOT NULL,
      evidence_references JSONB NOT NULL DEFAULT '[]'::jsonb,
      idempotency_key UUID,
      status VARCHAR(20) NOT NULL DEFAULT 'SENT',
      sent_at TIMESTAMPTZ NOT NULL,
      read_at TIMESTAMPTZ,
      CONSTRAINT ck_ext_fit_care_message_sender CHECK(sender_type IN ('CLIENT','CONSULTANT')),
      CONSTRAINT ck_ext_fit_care_message_status CHECK(status IN ('SENT','READ')),
      CONSTRAINT ck_ext_fit_care_message_length CHECK(character_count BETWEEN 1 AND 160),
      CONSTRAINT ck_ext_fit_care_message_count_method CHECK(character_count_method='UNICODE_CODE_POINTS_V1')
    )""")
    op.execute("CREATE UNIQUE INDEX uq_ext_fit_care_client_idempotency ON external_fiteatsy_care_messages(fiteatsy_user_id,idempotency_key) WHERE idempotency_key IS NOT NULL")
    op.execute("CREATE INDEX ix_ext_fit_care_messages_conversation ON external_fiteatsy_care_messages(conversation_id,sent_at ASC)")
    op.execute("""CREATE TABLE external_fiteatsy_care_daily_quota (
      fiteatsy_user_id VARCHAR(120) NOT NULL,
      calendar_day DATE NOT NULL,
      message_count SMALLINT NOT NULL,
      updated_at TIMESTAMPTZ NOT NULL,
      PRIMARY KEY(fiteatsy_user_id,calendar_day),
      CONSTRAINT ck_ext_fit_care_daily_quota CHECK(message_count BETWEEN 0 AND 4)
    )""")
    op.execute("""CREATE TABLE external_fiteatsy_care_message_events (
      id UUID PRIMARY KEY,
      message_id UUID NOT NULL REFERENCES external_fiteatsy_care_messages(id) ON DELETE RESTRICT,
      connection_id UUID NOT NULL REFERENCES external_fiteatsy_connections(id) ON DELETE RESTRICT,
      tenant_id VARCHAR(80) NOT NULL,
      event_type VARCHAR(40) NOT NULL,
      actor_type VARCHAR(20) NOT NULL,
      actor_id VARCHAR(120),
      event_data JSONB NOT NULL DEFAULT '{}'::jsonb,
      created_at TIMESTAMPTZ NOT NULL,
      CONSTRAINT ck_ext_fit_care_event_type CHECK(event_type IN ('MESSAGE_PERSISTED','MESSAGE_READ')),
      CONSTRAINT ck_ext_fit_care_event_actor CHECK(actor_type IN ('CLIENT','CONSULTANT'))
    )""")
    op.execute("CREATE INDEX ix_ext_fit_care_message_events ON external_fiteatsy_care_message_events(connection_id,created_at DESC)")


def downgrade():
    raise RuntimeError("Fiteatsy Care message history is expand-only")
