"""Bind connection PINs to the selected Fiteatsy client (additive)."""
from alembic import op
revision = "0058_selected_client_pin_handoff"
down_revision = "0057_fit_redeem_idempotency"
branch_labels = None
depends_on = None
def upgrade():
    op.execute("ALTER TABLE external_fiteatsy_connection_invitations ADD COLUMN recipient_fiteatsy_user_id VARCHAR(120)")
    op.execute("ALTER TABLE external_fiteatsy_connection_invitations ADD COLUMN encrypted_pin TEXT")
    op.execute("CREATE INDEX ix_ext_fit_pending_recipient ON external_fiteatsy_connection_invitations(recipient_fiteatsy_user_id,status,expires_at)")
def downgrade():
    raise RuntimeError("Selected-client PIN handoff is expand-only")
