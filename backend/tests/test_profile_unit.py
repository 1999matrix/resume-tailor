from app.schemas.profile import (
    ExperienceBulletCreate,
    SkillCreate,
    WorkExperienceCreate,
)


def test_write_models_exclude_verification_status_field():
    for model in (WorkExperienceCreate, ExperienceBulletCreate, SkillCreate):
        assert "verification_status" not in model.model_fields


def test_extra_verification_status_ignored_on_create():
    payload = {
        "company_name": "Acme",
        "title": "Engineer",
        "start_date": "2020-01-01",
        "verification_status": "verified",
    }
    model = WorkExperienceCreate.model_validate(payload)
    dumped = model.model_dump()
    assert "verification_status" not in dumped
    assert model.company_name == "Acme"