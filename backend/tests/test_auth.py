import uuid

from app.models.entities import AuditLog


def test_register_login_me_profile(client):
    email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 201
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert "refresh_token" not in body
    token = body["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email.lower()
    prof = client.get("/api/v1/profile", headers={"Authorization": f"Bearer {token}"})
    assert prof.status_code == 200
    assert prof.json()["full_name"] == email.split("@")[0].lower()


def test_duplicate_email_case_insensitive(client):
    client.post("/api/v1/auth/register", json={"email": "Case@Example.com", "password": "password123"})
    r = client.post("/api/v1/auth/register", json={"email": "case@example.com", "password": "password123"})
    assert r.status_code == 400
    assert r.json()["code"] == "EMAIL_EXISTS"


def test_bad_password_no_refresh_in_body(client):
    email = f"bad_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "wrongpass"})
    assert r.status_code == 401
    assert r.json()["code"] == "INVALID_CREDENTIALS"
    assert "refresh_token" not in r.json()


def test_refresh_rotates_cookie(client):
    email = f"ref_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    old_cookie = login.cookies.get("refresh_token")
    assert old_cookie
    refresh = client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 200
    assert "refresh_token" not in refresh.json()
    new_cookie = refresh.cookies.get("refresh_token")
    assert new_cookie and new_cookie != old_cookie
    client.cookies.set("refresh_token", old_cookie, path="/api/v1/auth")
    failed = client.post("/api/v1/auth/refresh")
    assert failed.status_code == 401


def test_logout_clears_cookie(client):
    email = f"out_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    out = client.post("/api/v1/auth/logout")
    assert out.status_code == 204
    refresh = client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 401


def test_audit_log_event_data_column(db_session):
    row = AuditLog(entity_type="test", action="login", event_data={"k": 1})
    db_session.add(row)
    db_session.commit()
    assert hasattr(row, "event_data")
    assert not hasattr(row, "metadata")