import uuid

from app.api.v1 import documents as documents_api
from app.main import app
from app.models.entities import ExperienceBullet, ProjectBullet

def _documents_routes_mounted() -> bool:
    for route in app.routes:
        path = getattr(route, "path", "") or ""
        if "documents" in path:
            return True
    return False


# Wire documents routes for integration tests (router.py is owned elsewhere).
if not _documents_routes_mounted():
    app.include_router(documents_api.router, prefix="/api/v1")


def _register_and_token(client, prefix: str) -> str:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    return login.json()["access_token"]


def test_upload_txt_does_not_create_bullets(client, db_session, tmp_path, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "storage_root", str(tmp_path))
    token = _register_and_token(client, "doc")
    headers = {"Authorization": f"Bearer {token}"}
    before = db_session.query(ExperienceBullet).count() + db_session.query(ProjectBullet).count()

    files = {"file": ("resume.txt", b"Hello resume text", "text/plain")}
    r = client.post("/api/v1/documents/upload", headers=headers, files=files)
    assert r.status_code == 201
    body = r.json()
    assert body["parse_status"] == "success"
    assert "Hello resume text" in (body["extracted_text"] or "")

    after = db_session.query(ExperienceBullet).count() + db_session.query(ProjectBullet).count()
    assert after == before