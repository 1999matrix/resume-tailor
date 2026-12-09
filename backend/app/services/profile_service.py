import uuid
from typing import Any, Type

from sqlalchemy.orm import Session

from app.core.exceptions import AppHTTPException
from app.models.entities import (
    Achievement,
    Certification,
    Education,
    ExperienceBullet,
    ProfileSkill,
    Project,
    ProjectBullet,
    Skill,
    User,
    UserProfile,
    WorkExperience,
)
from app.schemas.profile import (
    AchievementCreate,
    AchievementUpdate,
    CertificationCreate,
    CertificationUpdate,
    EducationCreate,
    EducationUpdate,
    ExperienceBulletCreate,
    ExperienceBulletUpdate,
    ProjectBulletCreate,
    ProjectBulletUpdate,
    ProjectCreate,
    ProjectUpdate,
    SkillCreate,
    SkillLinkUpdate,
    SkillRead,
    SkillUpdate,
    UserProfileUpdate,
    VerifyEntityType,
    WorkExperienceCreate,
    WorkExperienceUpdate,
)

VERIFY_MODELS: dict[VerifyEntityType, Type[Any]] = {
    "work_experience": WorkExperience,
    "experience_bullet": ExperienceBullet,
    "project": Project,
    "project_bullet": ProjectBullet,
    "skill": Skill,
    "education": Education,
    "certification": Certification,
    "achievement": Achievement,
}


def _not_found() -> AppHTTPException:
    return AppHTTPException(404, "Not found", "NOT_FOUND")


def get_user_profile(db: Session, user_id: uuid.UUID) -> UserProfile:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        raise AppHTTPException(404, "Profile not found", "PROFILE_NOT_FOUND")
    return profile


def update_user_profile(db: Session, user: User, body: UserProfileUpdate) -> UserProfile:
    profile = get_user_profile(db, user.id)
    for key, value in body.model_dump().items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile


def verify_entity(
    db: Session, user: User, entity_type: VerifyEntityType, entity_id: uuid.UUID, status: str
) -> Any:
    model = VERIFY_MODELS[entity_type]
    row = (
        db.query(model)
        .filter(model.id == entity_id, model.user_id == user.id)
        .first()
    )
    if not row:
        raise _not_found()
    row.verification_status = status
    # Scores read verified bullets, and the profile button verifies the job.
    if entity_type == "work_experience":
        db.query(ExperienceBullet).filter(
            ExperienceBullet.work_experience_id == row.id,
            ExperienceBullet.user_id == user.id,
        ).update({ExperienceBullet.verification_status: status}, synchronize_session=False)
    db.commit()
    db.refresh(row)
    return row


def _owned(db: Session, model: Type[Any], user_id: uuid.UUID, entity_id: uuid.UUID) -> Any:
    row = db.query(model).filter(model.id == entity_id, model.user_id == user_id).first()
    if not row:
        raise _not_found()
    return row


def list_work_experiences(db: Session, user_id: uuid.UUID) -> tuple[list[WorkExperience], int]:
    q = db.query(WorkExperience).filter(WorkExperience.user_id == user_id).order_by(
        WorkExperience.sort_order, WorkExperience.start_date.desc()
    )
    items = q.all()
    return items, len(items)


def create_work_experience(db: Session, user: User, body: WorkExperienceCreate) -> WorkExperience:
    row = WorkExperience(user_id=user.id, verification_status="pending", **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_work_experience(db: Session, user_id: uuid.UUID, exp_id: uuid.UUID) -> WorkExperience:
    return _owned(db, WorkExperience, user_id, exp_id)


def update_work_experience(
    db: Session, user_id: uuid.UUID, exp_id: uuid.UUID, body: WorkExperienceUpdate
) -> WorkExperience:
    row = get_work_experience(db, user_id, exp_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete_work_experience(db: Session, user_id: uuid.UUID, exp_id: uuid.UUID) -> None:
    row = get_work_experience(db, user_id, exp_id)
    db.delete(row)
    db.commit()


def list_experience_bullets(
    db: Session, user_id: uuid.UUID, work_experience_id: uuid.UUID
) -> tuple[list[ExperienceBullet], int]:
    get_work_experience(db, user_id, work_experience_id)
    items = (
        db.query(ExperienceBullet)
        .filter(
            ExperienceBullet.user_id == user_id,
            ExperienceBullet.work_experience_id == work_experience_id,
        )
        .order_by(ExperienceBullet.sort_order)
        .all()
    )
    return items, len(items)


def create_experience_bullet(
    db: Session, user: User, work_experience_id: uuid.UUID, body: ExperienceBulletCreate
) -> ExperienceBullet:
    get_work_experience(db, user.id, work_experience_id)
    row = ExperienceBullet(
        user_id=user.id,
        work_experience_id=work_experience_id,
        verification_status="pending",
        **body.model_dump(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_experience_bullet(
    db: Session, user_id: uuid.UUID, bullet_id: uuid.UUID, body: ExperienceBulletUpdate
) -> ExperienceBullet:
    row = _owned(db, ExperienceBullet, user_id, bullet_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete_experience_bullet(db: Session, user_id: uuid.UUID, bullet_id: uuid.UUID) -> None:
    row = _owned(db, ExperienceBullet, user_id, bullet_id)
    db.delete(row)
    db.commit()


def list_projects(db: Session, user_id: uuid.UUID) -> tuple[list[Project], int]:
    items = (
        db.query(Project)
        .filter(Project.user_id == user_id)
        .order_by(Project.sort_order, Project.created_at.desc())
        .all()
    )
    return items, len(items)


def create_project(db: Session, user: User, body: ProjectCreate) -> Project:
    row = Project(user_id=user.id, verification_status="pending", **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_project(db: Session, user_id: uuid.UUID, project_id: uuid.UUID) -> Project:
    return _owned(db, Project, user_id, project_id)


def update_project(
    db: Session, user_id: uuid.UUID, project_id: uuid.UUID, body: ProjectUpdate
) -> Project:
    row = get_project(db, user_id, project_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete_project(db: Session, user_id: uuid.UUID, project_id: uuid.UUID) -> None:
    row = get_project(db, user_id, project_id)
    db.delete(row)
    db.commit()


def list_project_bullets(
    db: Session, user_id: uuid.UUID, project_id: uuid.UUID
) -> tuple[list[ProjectBullet], int]:
    get_project(db, user_id, project_id)
    items = (
        db.query(ProjectBullet)
        .filter(ProjectBullet.user_id == user_id, ProjectBullet.project_id == project_id)
        .order_by(ProjectBullet.sort_order)
        .all()
    )
    return items, len(items)


def create_project_bullet(
    db: Session, user: User, project_id: uuid.UUID, body: ProjectBulletCreate
) -> ProjectBullet:
    get_project(db, user.id, project_id)
    row = ProjectBullet(
        user_id=user.id,
        project_id=project_id,
        verification_status="pending",
        **body.model_dump(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_project_bullet(
    db: Session, user_id: uuid.UUID, bullet_id: uuid.UUID, body: ProjectBulletUpdate
) -> ProjectBullet:
    row = _owned(db, ProjectBullet, user_id, bullet_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete_project_bullet(db: Session, user_id: uuid.UUID, bullet_id: uuid.UUID) -> None:
    row = _owned(db, ProjectBullet, user_id, bullet_id)
    db.delete(row)
    db.commit()


def _skill_to_read(skill: Skill, link: ProfileSkill | None) -> SkillRead:
    return SkillRead(
        id=skill.id,
        name=skill.name,
        category=skill.category,
        verification_status=skill.verification_status,
        proficiency=link.proficiency if link else None,
        years_experience=float(link.years_experience) if link and link.years_experience is not None else None,
        created_at=skill.created_at,
        updated_at=skill.updated_at,
    )


def list_skills(db: Session, user_id: uuid.UUID) -> tuple[list[SkillRead], int]:
    skills = db.query(Skill).filter(Skill.user_id == user_id).order_by(Skill.name).all()
    links = {
        ps.skill_id: ps
        for ps in db.query(ProfileSkill).filter(ProfileSkill.user_id == user_id).all()
    }
    items = [_skill_to_read(s, links.get(s.id)) for s in skills]
    return items, len(items)


def create_skill(db: Session, user: User, body: SkillCreate) -> SkillRead:
    row = Skill(user_id=user.id, verification_status="pending", **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return _skill_to_read(row, None)


def get_skill_read(db: Session, user_id: uuid.UUID, skill_id: uuid.UUID) -> SkillRead:
    skill = _owned(db, Skill, user_id, skill_id)
    link = (
        db.query(ProfileSkill)
        .filter(ProfileSkill.user_id == user_id, ProfileSkill.skill_id == skill_id)
        .first()
    )
    return _skill_to_read(skill, link)


def update_skill(
    db: Session, user_id: uuid.UUID, skill_id: uuid.UUID, body: SkillUpdate
) -> SkillRead:
    skill = _owned(db, Skill, user_id, skill_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(skill, key, value)
    db.commit()
    db.refresh(skill)
    link = (
        db.query(ProfileSkill)
        .filter(ProfileSkill.user_id == user_id, ProfileSkill.skill_id == skill_id)
        .first()
    )
    return _skill_to_read(skill, link)


def delete_skill(db: Session, user_id: uuid.UUID, skill_id: uuid.UUID) -> None:
    row = _owned(db, Skill, user_id, skill_id)
    db.delete(row)
    db.commit()


def link_skill(
    db: Session, user: User, skill_id: uuid.UUID, body: SkillLinkUpdate
) -> SkillRead:
    skill = _owned(db, Skill, user.id, skill_id)
    link = (
        db.query(ProfileSkill)
        .filter(ProfileSkill.user_id == user.id, ProfileSkill.skill_id == skill_id)
        .first()
    )
    if not link:
        link = ProfileSkill(user_id=user.id, skill_id=skill_id)
        db.add(link)
    data = body.model_dump()
    link.proficiency = data["proficiency"]
    link.years_experience = data["years_experience"]
    db.commit()
    db.refresh(skill)
    db.refresh(link)
    return _skill_to_read(skill, link)


def list_education(db: Session, user_id: uuid.UUID) -> tuple[list[Education], int]:
    items = (
        db.query(Education)
        .filter(Education.user_id == user_id)
        .order_by(Education.sort_order, Education.end_date.desc().nullslast())
        .all()
    )
    return items, len(items)


def create_education(db: Session, user: User, body: EducationCreate) -> Education:
    row = Education(user_id=user.id, verification_status="pending", **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_education(db: Session, user_id: uuid.UUID, edu_id: uuid.UUID) -> Education:
    return _owned(db, Education, user_id, edu_id)


def update_education(
    db: Session, user_id: uuid.UUID, edu_id: uuid.UUID, body: EducationUpdate
) -> Education:
    row = get_education(db, user_id, edu_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete_education(db: Session, user_id: uuid.UUID, edu_id: uuid.UUID) -> None:
    row = get_education(db, user_id, edu_id)
    db.delete(row)
    db.commit()


def list_certifications(db: Session, user_id: uuid.UUID) -> tuple[list[Certification], int]:
    items = (
        db.query(Certification)
        .filter(Certification.user_id == user_id)
        .order_by(Certification.issue_date.desc().nullslast())
        .all()
    )
    return items, len(items)


def create_certification(db: Session, user: User, body: CertificationCreate) -> Certification:
    row = Certification(user_id=user.id, verification_status="pending", **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_certification(db: Session, user_id: uuid.UUID, cert_id: uuid.UUID) -> Certification:
    return _owned(db, Certification, user_id, cert_id)


def update_certification(
    db: Session, user_id: uuid.UUID, cert_id: uuid.UUID, body: CertificationUpdate
) -> Certification:
    row = get_certification(db, user_id, cert_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete_certification(db: Session, user_id: uuid.UUID, cert_id: uuid.UUID) -> None:
    row = get_certification(db, user_id, cert_id)
    db.delete(row)
    db.commit()


def list_achievements(db: Session, user_id: uuid.UUID) -> tuple[list[Achievement], int]:
    items = (
        db.query(Achievement)
        .filter(Achievement.user_id == user_id)
        .order_by(Achievement.achievement_date.desc().nullslast())
        .all()
    )
    return items, len(items)


def create_achievement(db: Session, user: User, body: AchievementCreate) -> Achievement:
    row = Achievement(user_id=user.id, verification_status="pending", **body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_achievement(db: Session, user_id: uuid.UUID, ach_id: uuid.UUID) -> Achievement:
    return _owned(db, Achievement, user_id, ach_id)


def update_achievement(
    db: Session, user_id: uuid.UUID, ach_id: uuid.UUID, body: AchievementUpdate
) -> Achievement:
    row = get_achievement(db, user_id, ach_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def delete_achievement(db: Session, user_id: uuid.UUID, ach_id: uuid.UUID) -> None:
    row = get_achievement(db, user_id, ach_id)
    db.delete(row)
    db.commit()