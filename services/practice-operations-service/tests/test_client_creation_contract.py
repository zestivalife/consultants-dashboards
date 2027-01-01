from pathlib import Path


MAIN = (Path(__file__).parents[1] / "app" / "main.py").read_text()


def test_client_duplicate_contact_lookup_casts_nullable_parameters_for_postgres():
    create = MAIN[MAIN.index('@app.post("/api/v1/practice-operations/clients", status_code=201)'):]
    assert "CAST(:email AS text) IS NOT NULL" in create
    assert "email_key=CAST(:email AS text)" in create
    assert "CAST(:mobile AS text) IS NOT NULL" in create
    assert "mobile_key=CAST(:mobile AS text)" in create


def test_client_creation_remains_idempotent_and_tenant_scoped():
    create = MAIN[MAIN.index('@app.post("/api/v1/practice-operations/clients", status_code=201)'):]
    assert "Idempotency-Key" in create or "idempotency_key" in create
    assert "WHERE tenant_id=:tenant AND idempotency_key=:key" in create
    assert "CLIENT_ALREADY_EXISTS" in create
