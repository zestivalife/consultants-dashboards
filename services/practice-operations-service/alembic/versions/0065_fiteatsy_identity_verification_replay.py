"""Replay protection for the Fiteatsy identity verification contract."""
from alembic import op

revision = "0065_fiteatsy_identity_verification_replay"
down_revision = "0064_external_practice_clients"
branch_labels = None
depends_on = None

def upgrade():
    op.execute("""CREATE TABLE fiteatsy_identity_verification_replays (
      jti VARCHAR(120) PRIMARY KEY, expires_at TIMESTAMPTZ NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""")

def downgrade():
    op.execute("DROP TABLE IF EXISTS fiteatsy_identity_verification_replays")
