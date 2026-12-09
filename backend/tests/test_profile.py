import uuid


def _register_and_token(client, prefix: str) -> tuple[str, str]:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    token = login.json()["access_token"]
    return email, token


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_create_work_experience_and_bullet(client):
    _, token = _register_and_token(client, "work")
    headers = _auth(token)
    exp = client.post(
        "/api/v1/profile/work-experiences",
        headers=headers,
        json={
            "company_name": "Acme Corp",
            "title": "Software Engineer",
            "experience_type": "full_time",
            "start_date": "2021-06-01",
            "is_current": True,
        },
    )
    assert exp.status_code == 201
    exp_id = exp.json()["id"]
    assert exp.json()["verification_status"] == "pending"

    bullet = client.post(
        f"/api/v1/profile/work-experiences/{exp_id}/bullets",
        headers=headers,
        json={"content": "Shipped a feature", "technologies": ["Python", "FastAPI"]},
    )
    assert bullet.status_code == 201
    assert bullet.json()["verification_status"] == "pending"
    assert bullet.json()["technologies"] == ["Python", "FastAPI"]


def test_client_verification_status_still_stored_pending(client):
    _, token = _register_and_token(client, "pending")
    headers = _auth(token)
    exp = client.post(
        "/api/v1/profile/work-experiences",
        headers=headers,
        json={
            "company_name": "Beta LLC",
            "title": "Lead",
            "start_date": "2019-01-01",
            "verification_status": "verified",
        },
    )
    assert exp.status_code == 201
    assert exp.json()["verification_status"] == "pending"


def test_verify_endpoint_sets_verified(client):
    _, token = _register_and_token(client, "verify")
    headers = _auth(token)
    exp = client.post(
        "/api/v1/profile/work-experiences",
        headers=headers,
        json={"company_name": "Gamma", "title": "Dev", "start_date": "2018-01-01"},
    )
    exp_id = exp.json()["id"]
    bullet = client.post(
        f"/api/v1/profile/work-experiences/{exp_id}/bullets",
        headers=headers,
        json={"content": "Shipped Python services", "technologies": []},
    )
    bullet_id = bullet.json()["id"]
    v = client.post(
        "/api/v1/profile/verify",
        headers=headers,
        json={
            "entity_type": "work_experience",
            "entity_id": exp_id,
            "verification_status": "verified",
        },
    )
    assert v.status_code == 200
    got = client.get(f"/api/v1/profile/work-experiences/{exp_id}", headers=headers)
    assert got.json()["items"][0]["verification_status"] == "verified"
    bullets = client.get(f"/api/v1/profile/work-experiences/{exp_id}/bullets", headers=headers)
    match = next(b for b in bullets.json()["items"] if b["id"] == bullet_id)
    assert match["verification_status"] == "verified"


def test_other_user_gets_404_on_foreign_experience(client):
    _, token_a = _register_and_token(client, "usera")
    _, token_b = _register_and_token(client, "userb")
    exp = client.post(
        "/api/v1/profile/work-experiences",
        headers=_auth(token_a),
        json={"company_name": "Secret Co", "title": "Role", "start_date": "2020-01-01"},
    )
    exp_id = exp.json()["id"]
    foreign = client.get(f"/api/v1/profile/work-experiences/{exp_id}", headers=_auth(token_b))
    assert foreign.status_code == 404
    assert foreign.json()["code"] == "NOT_FOUND"