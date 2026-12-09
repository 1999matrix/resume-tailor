import uuid
from datetime import date

from app.api.v1.jobs import router as jobs_router
from app.main import app
from app.models.entities import ExperienceBullet, ResumeTemplate, Skill, WorkExperience

# Mount jobs routes for integration tests (router.py not owned here).
if not getattr(app.state, "jobs_router_mounted", False):
    app.include_router(jobs_router, prefix="/api/v1")
    app.state.jobs_router_mounted = True


def _register_login(client, email="jobs@test.example", password="secretpass123"):
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_jobs_flow_match_excludes_unverified(client, db_session):
    headers = _register_login(client)
    user_id = None
    from app.models.entities import User

    user_id = db_session.query(User).filter(User.email == "jobs@test.example").one().id

    skill = Skill(user_id=user_id, name="Python", verification_status="verified")
    db_session.add(skill)

    we = WorkExperience(
        user_id=user_id,
        company_name="Acme",
        title="Engineer",
        start_date=date(2020, 1, 1),
        verification_status="verified",
    )
    db_session.add(we)
    db_session.flush()

    verified = ExperienceBullet(
        user_id=user_id,
        work_experience_id=we.id,
        content="Built Python APIs for internal tools",
        technologies=["Python"],
        verification_status="verified",
    )
    unverified = ExperienceBullet(
        user_id=user_id,
        work_experience_id=we.id,
        content="Secret unverified kubernetes cluster work",
        technologies=["kubernetes"],
        verification_status="pending",
    )
    db_session.add_all([verified, unverified])

    tpl = ResumeTemplate(
        user_id=None,
        name="Basic",
        slug=f"basic-{uuid.uuid4().hex[:8]}",
        jinja_path="templates/basic.tex",
        engine="latex",
        is_active=True,
    )
    db_session.add(tpl)
    db_session.commit()

    jd_text = "Must have Python experience\nRequired teamwork skills"
    c = client.post(
        "/api/v1/job-descriptions",
        headers=headers,
        json={"title": "Role", "company": "Co", "raw_text": jd_text},
    )
    assert c.status_code == 201
    jd_id = c.json()["id"]

    a = client.post(f"/api/v1/job-descriptions/{jd_id}/analyze", headers=headers, json={"replace": False})
    assert a.status_code == 200

    m = client.post(f"/api/v1/job-descriptions/{jd_id}/match", headers=headers, json={})
    assert m.status_code == 200
    for match in m.json()["matches"]:
        for ev in match["evidence"]:
            assert str(ev["evidence_id"]) != str(unverified.id)

    opt = client.post(
        f"/api/v1/job-descriptions/{jd_id}/optimize",
        headers=headers,
        json={"resume_template_id": str(tpl.id)},
    )
    assert opt.status_code == 200
    assert opt.json()["bullets_created"] >= 1


def test_analyze_mock_no_socket(client, monkeypatch):
    import socket

    def boom(*_a, **_k):
        raise AssertionError("socket used during mock analyze")

    monkeypatch.setattr(socket, "socket", boom)
    headers = _register_login(client, email="mock@test.example")
    c = client.post(
        "/api/v1/job-descriptions",
        headers=headers,
        json={"raw_text": "Line one\nLine two"},
    )
    jd_id = c.json()["id"]
    r = client.post(f"/api/v1/job-descriptions/{jd_id}/analyze", headers=headers, json={})
    assert r.status_code == 200