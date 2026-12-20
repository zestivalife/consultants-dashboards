"""Extend governed Care messages for consultant templates and evidence links."""
from alembic import op

revision = "0062_fiteatsy_care_message_templates"
down_revision = "0061_fiteatsy_care_messaging"
branch_labels = None
depends_on = None


def upgrade():
    # Client messages remain constrained to 160 code points by the application
    # and atomic daily quota. The shared persistence must also accommodate the
    # separately bounded, non-quota consultant communication contract.
    op.execute("ALTER TABLE external_fiteatsy_care_messages DROP CONSTRAINT ck_ext_fit_care_message_length")
    op.execute("ALTER TABLE external_fiteatsy_care_messages ADD CONSTRAINT ck_ext_fit_care_message_length CHECK(character_count BETWEEN 1 AND 4000)")
    op.execute("ALTER TABLE external_fiteatsy_care_messages ADD COLUMN template_id VARCHAR(80)")


def downgrade():
    raise RuntimeError("Fiteatsy Care message history is expand-only")
