"""Record server-controlled provenance for newly created practice clients."""
from alembic import op

revision = "0066_client_identity_provenance"
down_revision = "0065_fiteatsy_identity_verification_replay"
branch_labels = None
depends_on = None

def upgrade():
    op.execute("ALTER TABLE external_practice_clients ADD COLUMN IF NOT EXISTS source_system VARCHAR(40)")
    op.execute("ALTER TABLE external_practice_clients ADD COLUMN IF NOT EXISTS identity_provenance VARCHAR(32)")
    op.execute("ALTER TABLE external_practice_clients ADD COLUMN IF NOT EXISTS provenance_event_id VARCHAR(160)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_external_practice_clients_identity_provenance ON external_practice_clients(tenant_id,identity_provenance)")

def downgrade():
    op.execute("DROP INDEX IF EXISTS ix_external_practice_clients_identity_provenance")
    op.execute("ALTER TABLE external_practice_clients DROP COLUMN IF EXISTS provenance_event_id")
    op.execute("ALTER TABLE external_practice_clients DROP COLUMN IF EXISTS identity_provenance")
    op.execute("ALTER TABLE external_practice_clients DROP COLUMN IF EXISTS source_system")
