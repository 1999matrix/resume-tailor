import uuid

from fastapi.testclient import TestClient

from app.api.v1.applications import router as applications_router
from app.main import app
from app.models.entities import ApplicationTracker, JobDescription


def _ensure_applications_routes():
    paths = {getattr(r, "path", "") for r in app.routes}
    if not any(p.startswith("/api/v1/applications") for p in paths):
        app.include_router(applications_router, prefix="/api/v1")


_ensure_applications_routes()


def _auth_headers(client: TestClient) -> dict:
    email = f"app_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, email


def test_applications_crud(client, db_session):
    headers, email = _auth_headers(client)
    user_id = db_session.execute(
        __import__("sqlalchemy").text("SELECT id FROM users WHERE email = :e"),
        {"e": email.lower()},
    ).scalar_one()
    job = JobDescription(user_id=user_id, raw_text="Backend engineer role with Python.")
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    created = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"job_description_id": str(job.id), "status": "saved", "notes": "Watch list"},
    )
    assert created.status_code == 201
    app_id = created.json()["id"]

    listing = client.get("/api/v1/applications", headers=headers)
    assert listing.status_code == 200
    body = listing.json()
    assert body["total"] >= 1
    assert any(item["id"] == app_id for item in body["items"])

    patched = client.patch(
        f"/api/v1/applications/{app_id}",
        headers=headers,
        json={"status": "applied", "notes": "Submitted portal"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "applied"

    deleted = client.delete(f"/api/v1/applications/{app_id}", headers=headers)
    assert deleted.status_code == 204
    assert db_session.get(ApplicationTracker, uuid.UUID(app_id)) is None


def test_application_rejects_foreign_job(client, db_session):
    headers, _email = _auth_headers(client)
    other_email = f"other_{uuid.uuid4().hex[:8]}@example.com"
    reg = client.post("/api/v1/auth/register", json={"email": other_email, "password": "password123"})
    other_user_id = reg.json()["id"]
    other_job = JobDescription(user_id=uuid.UUID(str(other_user_id)), raw_text="Other user job")
    db_session.add(other_job)
    db_session.commit()
    db_session.refresh(other_job)

    r = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"job_description_id": str(other_job.id), "status": "saved"},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "JOB_NOT_FOUND"