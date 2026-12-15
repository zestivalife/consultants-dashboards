"""Bind connection PINs to the selected Fiteatsy client (additive)."""
from alembic import op

revision = "0061_selected_client_pin_handoff"
down_revision = "0060_diet_rejection"
branch_labels = None
depends_on = None

def upgrade():
    op.execute("ALTER TABLE external_fiteatsy_connection_invitations ADD COLUMN recipient_fiteatsy_user_id VARCHAR(120)")
    op.execute("ALTER TABLE external_fiteatsy_connection_invitations ADD COLUMN encrypted_pin TEXT")
    op.execute("CREATE INDEX ix_ext_fit_pending_recipient ON external_fiteatsy_connection_invitations(recipient_fiteatsy_user_id,status,expires_at)")
    op.execute("CREATE UNIQUE INDEX uq_ext_fit_pending_client ON external_fiteatsy_connection_invitations(tenant_id,consultant_id,intended_client_id) WHERE status='PENDING'")

def downgrade():
    raise RuntimeError("Selected-client PIN handoff is expand-only")
