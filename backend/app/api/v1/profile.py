import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.profile import (
    AchievementCreate,
    AchievementRead,
    AchievementUpdate,
    CertificationCreate,
    CertificationRead,
    CertificationUpdate,
    EducationCreate,
    EducationRead,
    EducationUpdate,
    ExperienceBulletCreate,
    ExperienceBulletRead,
    ExperienceBulletUpdate,
    ListResponse,
    ProjectBulletCreate,
    ProjectBulletRead,
    ProjectBulletUpdate,
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
    SkillCreate,
    SkillLinkUpdate,
    SkillRead,
    SkillUpdate,
    UserProfileRead,
    UserProfileUpdate,
    VerifyRequest,
    WorkExperienceCreate,
    WorkExperienceRead,
    WorkExperienceUpdate,
)
from app.services import profile_service as svc

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=UserProfileRead)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_user_profile(db, user.id)


@router.put("", response_model=UserProfileRead)
def put_profile(
    body: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_user_profile(db, user, body)


@router.post("/verify")
def verify_profile(body: VerifyRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    svc.verify_entity(db, user, body.entity_type, body.entity_id, body.verification_status)
    return {"ok": True}


@router.get("/work-experiences", response_model=ListResponse[WorkExperienceRead])
def list_work_experiences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = svc.list_work_experiences(db, user.id)
    return ListResponse(items=items, total=total)


@router.post("/work-experiences", response_model=WorkExperienceRead, status_code=201)
def create_work_experience(
    body: WorkExperienceCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_work_experience(db, user, body)


@router.get("/work-experiences/{exp_id}", response_model=ListResponse[WorkExperienceRead])
def get_work_experience(
    exp_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = svc.get_work_experience(db, user.id, exp_id)
    return ListResponse(items=[row], total=1)


@router.patch("/work-experiences/{exp_id}", response_model=WorkExperienceRead)
def patch_work_experience(
    exp_id: uuid.UUID,
    body: WorkExperienceUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_work_experience(db, user.id, exp_id, body)


@router.delete("/work-experiences/{exp_id}", status_code=204)
def delete_work_experience(
    exp_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_work_experience(db, user.id, exp_id)
    return Response(status_code=204)


@router.get("/work-experiences/{exp_id}/bullets", response_model=ListResponse[ExperienceBulletRead])
def list_experience_bullets(
    exp_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = svc.list_experience_bullets(db, user.id, exp_id)
    return ListResponse(items=items, total=total)


@router.post(
    "/work-experiences/{exp_id}/bullets",
    response_model=ExperienceBulletRead,
    status_code=201,
)
def create_experience_bullet(
    exp_id: uuid.UUID,
    body: ExperienceBulletCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_experience_bullet(db, user, exp_id, body)


@router.patch("/bullets/experience/{bullet_id}", response_model=ExperienceBulletRead)
def patch_experience_bullet(
    bullet_id: uuid.UUID,
    body: ExperienceBulletUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_experience_bullet(db, user.id, bullet_id, body)


@router.delete("/bullets/experience/{bullet_id}", status_code=204)
def delete_experience_bullet(
    bullet_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_experience_bullet(db, user.id, bullet_id)
    return Response(status_code=204)


@router.get("/projects", response_model=ListResponse[ProjectRead])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = svc.list_projects(db, user.id)
    return ListResponse(items=items, total=total)


@router.post("/projects", response_model=ProjectRead, status_code=201)
def create_project(
    body: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_project(db, user, body)


@router.get("/projects/{project_id}", response_model=ListResponse[ProjectRead])
def get_project(
    project_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = svc.get_project(db, user.id, project_id)
    return ListResponse(items=[row], total=1)


@router.patch("/projects/{project_id}", response_model=ProjectRead)
def patch_project(
    project_id: uuid.UUID,
    body: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_project(db, user.id, project_id, body)


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(
    project_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_project(db, user.id, project_id)
    return Response(status_code=204)


@router.get("/projects/{project_id}/bullets", response_model=ListResponse[ProjectBulletRead])
def list_project_bullets(
    project_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = svc.list_project_bullets(db, user.id, project_id)
    return ListResponse(items=items, total=total)


@router.post("/projects/{project_id}/bullets", response_model=ProjectBulletRead, status_code=201)
def create_project_bullet(
    project_id: uuid.UUID,
    body: ProjectBulletCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_project_bullet(db, user, project_id, body)


@router.patch("/bullets/project/{bullet_id}", response_model=ProjectBulletRead)
def patch_project_bullet(
    bullet_id: uuid.UUID,
    body: ProjectBulletUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_project_bullet(db, user.id, bullet_id, body)


@router.delete("/bullets/project/{bullet_id}", status_code=204)
def delete_project_bullet(
    bullet_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_project_bullet(db, user.id, bullet_id)
    return Response(status_code=204)


@router.get("/skills", response_model=ListResponse[SkillRead])
def list_skills(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = svc.list_skills(db, user.id)
    return ListResponse(items=items, total=total)


@router.post("/skills", response_model=SkillRead, status_code=201)
def create_skill(
    body: SkillCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_skill(db, user, body)


@router.get("/skills/{skill_id}", response_model=ListResponse[SkillRead])
def get_skill(
    skill_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = svc.get_skill_read(db, user.id, skill_id)
    return ListResponse(items=[row], total=1)


@router.patch("/skills/{skill_id}", response_model=SkillRead)
def patch_skill(
    skill_id: uuid.UUID,
    body: SkillUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_skill(db, user.id, skill_id, body)


@router.delete("/skills/{skill_id}", status_code=204)
def delete_skill(
    skill_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_skill(db, user.id, skill_id)
    return Response(status_code=204)


@router.put("/skills/{skill_id}/link", response_model=SkillRead)
def link_skill(
    skill_id: uuid.UUID,
    body: SkillLinkUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.link_skill(db, user, skill_id, body)


@router.get("/education", response_model=ListResponse[EducationRead])
def list_education(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = svc.list_education(db, user.id)
    return ListResponse(items=items, total=total)


@router.post("/education", response_model=EducationRead, status_code=201)
def create_education(
    body: EducationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_education(db, user, body)


@router.get("/education/{edu_id}", response_model=ListResponse[EducationRead])
def get_education(
    edu_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = svc.get_education(db, user.id, edu_id)
    return ListResponse(items=[row], total=1)


@router.patch("/education/{edu_id}", response_model=EducationRead)
def patch_education(
    edu_id: uuid.UUID,
    body: EducationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_education(db, user.id, edu_id, body)


@router.delete("/education/{edu_id}", status_code=204)
def delete_education(
    edu_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_education(db, user.id, edu_id)
    return Response(status_code=204)


@router.get("/certifications", response_model=ListResponse[CertificationRead])
def list_certifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = svc.list_certifications(db, user.id)
    return ListResponse(items=items, total=total)


@router.post("/certifications", response_model=CertificationRead, status_code=201)
def create_certification(
    body: CertificationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_certification(db, user, body)


@router.get("/certifications/{cert_id}", response_model=ListResponse[CertificationRead])
def get_certification(
    cert_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = svc.get_certification(db, user.id, cert_id)
    return ListResponse(items=[row], total=1)


@router.patch("/certifications/{cert_id}", response_model=CertificationRead)
def patch_certification(
    cert_id: uuid.UUID,
    body: CertificationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_certification(db, user.id, cert_id, body)


@router.delete("/certifications/{cert_id}", status_code=204)
def delete_certification(
    cert_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_certification(db, user.id, cert_id)
    return Response(status_code=204)


@router.get("/achievements", response_model=ListResponse[AchievementRead])
def list_achievements(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = svc.list_achievements(db, user.id)
    return ListResponse(items=items, total=total)


@router.post("/achievements", response_model=AchievementRead, status_code=201)
def create_achievement(
    body: AchievementCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_achievement(db, user, body)


@router.get("/achievements/{ach_id}", response_model=ListResponse[AchievementRead])
def get_achievement(
    ach_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = svc.get_achievement(db, user.id, ach_id)
    return ListResponse(items=[row], total=1)


@router.patch("/achievements/{ach_id}", response_model=AchievementRead)
def patch_achievement(
    ach_id: uuid.UUID,
    body: AchievementUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.update_achievement(db, user.id, ach_id, body)


@router.delete("/achievements/{ach_id}", status_code=204)
def delete_achievement(
    ach_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc.delete_achievement(db, user.id, ach_id)
    return Response(status_code=204)