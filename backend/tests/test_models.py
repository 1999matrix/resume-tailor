from sqlalchemy import inspect

from app.models.entities import AuditLog


def test_audit_logs_has_event_data_not_metadata():
    cols = {c.key for c in inspect(AuditLog).columns}
    assert "event_data" in cols
    assert "metadata" not in cols