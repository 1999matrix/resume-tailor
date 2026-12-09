from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.jobs import (
    AnalyzeRequest,
    AnalyzeResponse,
    JobDescriptionCreate,
    JobDescriptionList,
    JobDescriptionRead,
    JobDescriptionUpdate,
    LlmUsageList,
    MatchRequest,
    MatchResponse,
    OptimizeRequest,
    OptimizeResponse,
    RequirementList,
    RequirementPatch,
    RequirementRead,
    ResumeBulletRead,
    ResumeVersionRead,
    ScoresResponse,
    BulletApproveRequest,
    SubmitApprovalResponse,
)
from app.services import jobs as jobs_service

jd_router = APIRouter(prefix="/job-descriptions", tags=["job-descriptions"])
resume_router = APIRouter(tags=["resume-versions"])
usage_router = APIRouter(prefix="/usage", tags=["usage"])


@jd_router.get("", response_model=JobDescriptionList)
def list_jobs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = jobs_service.list_job_descriptions(db, user.id)
    return {"items": items, "total": total}


@jd_router.post("", response_model=JobDescriptionRead, status_code=201)
def create_job(body: JobDescriptionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = jobs_service.create_job_description(db, user.id, body.model_dump())
    db.commit()
    db.refresh(row)
    return row


@jd_router.get("/{jd_id}", response_model=JobDescriptionRead)
def get_job(jd_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = jobs_service.get_job_description(db, user.id, jd_id)
    return row


@jd_router.patch("/{jd_id}", response_model=JobDescriptionRead)
def patch_job(
    jd_id: UUID,
    body: JobDescriptionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = body.model_dump(exclude_unset=True)
    row = jobs_service.update_job_description(db, user.id, jd_id, data)
    db.commit()
    db.refresh(row)
    return row


@jd_router.delete("/{jd_id}", status_code=204)
def delete_job(jd_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs_service.delete_job_description(db, user.id, jd_id)
    db.commit()
    return Response(status_code=204)


@jd_router.post("/{jd_id}/analyze", response_model=AnalyzeResponse)
def analyze(jd_id: UUID, body: AnalyzeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return jobs_service.analyze_job(db, user.id, jd_id, replace=body.replace)


@jd_router.get("/{jd_id}/requirements", response_model=RequirementList)
def list_reqs(jd_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = jobs_service.list_requirements(db, user.id, jd_id)
    return {"items": items, "total": total}


@jd_router.patch("/{jd_id}/requirements/{req_id}", response_model=RequirementRead)
def patch_req(
    jd_id: UUID,
    req_id: UUID,
    body: RequirementPatch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return jobs_service.patch_requirement(db, user.id, jd_id, req_id, body.model_dump(exclude_unset=True))


@jd_router.delete("/{jd_id}/requirements/{req_id}", status_code=204)
def delete_req(jd_id: UUID, req_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs_service.delete_requirement(db, user.id, jd_id, req_id)
    return Response(status_code=204)


@jd_router.post("/{jd_id}/match", response_model=MatchResponse)
def match(jd_id: UUID, body: MatchRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _ = body
    return jobs_service.run_match(db, user.id, jd_id)


@jd_router.get("/{jd_id}/scores", response_model=ScoresResponse)
def scores(jd_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return jobs_service.get_scores(db, user.id, jd_id)


@jd_router.post("/{jd_id}/optimize", response_model=OptimizeResponse)
def optimize(
    jd_id: UUID,
    body: OptimizeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return jobs_service.optimize_job(
        db,
        user.id,
        jd_id,
        resume_template_id=body.resume_template_id,
        version_label=body.version_label,
    )


@resume_router.get("/resume-versions/{rv_id}", response_model=ResumeVersionRead)
def get_resume_version(rv_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return jobs_service.get_resume_version(db, user.id, rv_id)


@resume_router.post("/resume-versions/{rv_id}/bullets/{bullet_id}/approve", response_model=ResumeBulletRead)
def approve_bullet(
    rv_id: UUID,
    bullet_id: UUID,
    body: BulletApproveRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return jobs_service.approve_bullet(db, user.id, rv_id, bullet_id, body.content)


@resume_router.post("/resume-versions/{rv_id}/bullets/{bullet_id}/reject", response_model=ResumeBulletRead)
def reject_bullet(
    rv_id: UUID,
    bullet_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return jobs_service.reject_bullet(db, user.id, rv_id, bullet_id)


@resume_router.post("/resume-versions/{rv_id}/submit-approval", response_model=SubmitApprovalResponse)
def submit_approval(rv_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rv = jobs_service.submit_approval(db, user.id, rv_id)
    return {"id": rv.id, "status": rv.status, "approved_at": rv.approved_at}


@usage_router.get("/llm", response_model=LlmUsageList)
def llm_usage(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return jobs_service.list_llm_usage(db, user.id)


router = APIRouter()
router.include_router(jd_router)
router.include_router(resume_router)
router.include_router(usage_router)