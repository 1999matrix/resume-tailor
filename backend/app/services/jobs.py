"""Job descriptions, analyze, match, optimize, resume approval."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.ai.base import PROMPT_VERSION
from app.ai.mock_provider import extract_requirements_from_jd
from app.ai.registry import get_provider
from app.core.exceptions import AppHTTPException
from app.models.entities import (
    Achievement,
    Certification,
    Education,
    EvidenceMapping,
    ExperienceBullet,
    JobDescription,
    JobRequirement,
    LlmUsageLog,
    OptimizationRun,
    ProjectBullet,
    RequirementMatch,
    ResumeBullet,
    ResumeSection,
    ResumeTemplate,
    ResumeVersion,
    Skill,
    WorkExperience,
)
from app.services.matching import EvidenceItem, match_requirement, tokenize
from app.services.optimize import (
    assert_evidence_ids_allowed,
    compute_validation_status,
    has_new_numbers,
    pick_keywords_from_text,
    validate_keywords_fail,
)
from app.services.scores import build_scores_payload

VERIFIED = "verified"


def _jd_or_404(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID) -> JobDescription:
    row = (
        db.query(JobDescription)
        .filter(JobDescription.id == jd_id, JobDescription.user_id == user_id)
        .first()
    )
    if not row:
        raise AppHTTPException(404, "Job description not found", "JOB_NOT_FOUND")
    return row


def _rv_or_404(db: Session, user_id: uuid.UUID, rv_id: uuid.UUID) -> ResumeVersion:
    row = (
        db.query(ResumeVersion)
        .filter(ResumeVersion.id == rv_id, ResumeVersion.user_id == user_id)
        .first()
    )
    if not row:
        raise AppHTTPException(404, "Resume version not found", "RESUME_NOT_FOUND")
    return row


def _skill_tokens(db: Session, user_id: uuid.UUID) -> set[str]:
    techs: set[str] = set()
    for (name,) in (
        db.query(Skill.name)
        .filter(Skill.user_id == user_id, Skill.verification_status == VERIFIED)
        .all()
    ):
        techs.add(name)
    for b in (
        db.query(ExperienceBullet)
        .filter(ExperienceBullet.user_id == user_id, ExperienceBullet.verification_status == VERIFIED)
        .all()
    ):
        techs.update(b.technologies or [])
    for b in (
        db.query(ProjectBullet)
        .filter(ProjectBullet.user_id == user_id, ProjectBullet.verification_status == VERIFIED)
        .all()
    ):
        techs.update(b.technologies or [])
    return techs


def get_job_description(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID) -> JobDescription:
    return _jd_or_404(db, user_id, jd_id)


def list_job_descriptions(db: Session, user_id: uuid.UUID) -> tuple[list[JobDescription], int]:
    q = db.query(JobDescription).filter(JobDescription.user_id == user_id).order_by(JobDescription.created_at.desc())
    items = q.all()
    return items, len(items)


def create_job_description(db: Session, user_id: uuid.UUID, data: dict) -> JobDescription:
    row = JobDescription(user_id=user_id, **data)
    db.add(row)
    db.flush()
    return row


def update_job_description(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID, data: dict) -> JobDescription:
    row = _jd_or_404(db, user_id, jd_id)
    for k, v in data.items():
        setattr(row, k, v)
    db.flush()
    return row


def delete_job_description(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID) -> None:
    row = _jd_or_404(db, user_id, jd_id)
    db.delete(row)


def analyze_job(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID, *, replace: bool) -> dict:
    jd = _jd_or_404(db, user_id, jd_id)
    existing = (
        db.query(JobRequirement).filter(JobRequirement.job_description_id == jd_id).count()
    )
    if existing and not replace:
        raise AppHTTPException(409, "Requirements already exist", "REQUIREMENTS_EXIST")

    if existing and replace:
        req_ids = [
            r.id
            for r in db.query(JobRequirement.id).filter(JobRequirement.job_description_id == jd_id).all()
        ]
        if req_ids:
            match_ids = [
                m.id
                for m in db.query(RequirementMatch.id)
                .filter(RequirementMatch.job_requirement_id.in_(req_ids))
                .all()
            ]
            if match_ids:
                db.execute(delete(EvidenceMapping).where(EvidenceMapping.requirement_match_id.in_(match_ids)))
                db.execute(delete(RequirementMatch).where(RequirementMatch.id.in_(match_ids)))
        db.execute(delete(JobRequirement).where(JobRequirement.job_description_id == jd_id))

    provider = get_provider().bind(db, user_id)
    provider.structured("analyze", jd.raw_text[:8000], schema_hint="requirements")
    tokens = _skill_tokens(db, user_id)
    extracted = extract_requirements_from_jd(jd.raw_text, tokens)
    for i, item in enumerate(extracted):
        db.add(
            JobRequirement(
                user_id=user_id,
                job_description_id=jd_id,
                requirement_text=item["requirement_text"],
                category=item["category"],
                importance=item["importance"],
                sort_order=i,
            )
        )
    db.commit()
    count = db.query(JobRequirement).filter(JobRequirement.job_description_id == jd_id).count()
    return {"job_description_id": jd_id, "requirements_count": count}


def list_requirements(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID) -> tuple[list[JobRequirement], int]:
    _jd_or_404(db, user_id, jd_id)
    items = (
        db.query(JobRequirement)
        .filter(JobRequirement.job_description_id == jd_id, JobRequirement.user_id == user_id)
        .order_by(JobRequirement.sort_order)
        .all()
    )
    return items, len(items)


def patch_requirement(
    db: Session, user_id: uuid.UUID, jd_id: uuid.UUID, req_id: uuid.UUID, data: dict
) -> JobRequirement:
    _jd_or_404(db, user_id, jd_id)
    row = (
        db.query(JobRequirement)
        .filter(
            JobRequirement.id == req_id,
            JobRequirement.job_description_id == jd_id,
            JobRequirement.user_id == user_id,
        )
        .first()
    )
    if not row:
        raise AppHTTPException(404, "Requirement not found", "REQUIREMENT_NOT_FOUND")
    for k, v in data.items():
        if v is not None:
            setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


def delete_requirement(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID, req_id: uuid.UUID) -> None:
    _jd_or_404(db, user_id, jd_id)
    row = (
        db.query(JobRequirement)
        .filter(
            JobRequirement.id == req_id,
            JobRequirement.job_description_id == jd_id,
            JobRequirement.user_id == user_id,
        )
        .first()
    )
    if not row:
        raise AppHTTPException(404, "Requirement not found", "REQUIREMENT_NOT_FOUND")
    db.delete(row)
    db.commit()


def _load_verified_evidence(db: Session, user_id: uuid.UUID) -> list[EvidenceItem]:
    out: list[EvidenceItem] = []
    bullets = (
        db.query(ExperienceBullet, WorkExperience.company_name)
        .join(WorkExperience, WorkExperience.id == ExperienceBullet.work_experience_id)
        .filter(ExperienceBullet.user_id == user_id, ExperienceBullet.verification_status == VERIFIED)
        .all()
    )
    for b, company in bullets:
        tech = {t.lower() for t in (b.technologies or [])}
        out.append(
            EvidenceItem(
                evidence_type="experience_bullet",
                evidence_id=b.id,
                label=company[:80],
                text=b.content,
                skill_tech_tokens=tech,
            )
        )
    for b in (
        db.query(ProjectBullet)
        .filter(ProjectBullet.user_id == user_id, ProjectBullet.verification_status == VERIFIED)
        .all()
    ):
        tech = {t.lower() for t in (b.technologies or [])}
        out.append(
            EvidenceItem(
                evidence_type="project_bullet",
                evidence_id=b.id,
                label="project",
                text=b.content,
                skill_tech_tokens=tech,
            )
        )
    for a in (
        db.query(Achievement).filter(Achievement.user_id == user_id, Achievement.verification_status == VERIFIED).all()
    ):
        out.append(
            EvidenceItem(
                evidence_type="achievement",
                evidence_id=a.id,
                label=a.title[:80],
                text=a.content,
                skill_tech_tokens=set(),
            )
        )
    for s in db.query(Skill).filter(Skill.user_id == user_id, Skill.verification_status == VERIFIED).all():
        out.append(
            EvidenceItem(
                evidence_type="skill",
                evidence_id=s.id,
                label=s.name,
                text=s.name,
                skill_tech_tokens={s.name.lower()},
            )
        )
    for e in db.query(Education).filter(Education.user_id == user_id, Education.verification_status == VERIFIED).all():
        text = " ".join(filter(None, [e.institution, e.degree, e.field_of_study]))
        out.append(
            EvidenceItem(
                evidence_type="education",
                evidence_id=e.id,
                label=e.institution[:80],
                text=text,
                skill_tech_tokens=set(),
            )
        )
    for c in (
        db.query(Certification).filter(Certification.user_id == user_id, Certification.verification_status == VERIFIED).all()
    ):
        out.append(
            EvidenceItem(
                evidence_type="certification",
                evidence_id=c.id,
                label=c.name[:80],
                text=c.name,
                skill_tech_tokens=set(),
            )
        )
    return out


def _fk_for_evidence(ev: EvidenceItem) -> dict:
    return {
        "experience_bullet_id": ev.evidence_id if ev.evidence_type == "experience_bullet" else None,
        "project_bullet_id": ev.evidence_id if ev.evidence_type == "project_bullet" else None,
        "achievement_id": ev.evidence_id if ev.evidence_type == "achievement" else None,
        "skill_id": ev.evidence_id if ev.evidence_type == "skill" else None,
        "education_id": ev.evidence_id if ev.evidence_type == "education" else None,
        "certification_id": ev.evidence_id if ev.evidence_type == "certification" else None,
    }


def run_match(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID) -> dict:
    _jd_or_404(db, user_id, jd_id)
    reqs = (
        db.query(JobRequirement)
        .filter(JobRequirement.job_description_id == jd_id, JobRequirement.user_id == user_id)
        .order_by(JobRequirement.sort_order)
        .all()
    )
    evidences = _load_verified_evidence(db, user_id)
    provider = get_provider().bind(db, user_id)
    provider.complete_text("match", "token-overlap", model=None)

    matches_out: list[dict] = []
    for req in reqs:
        old = db.query(RequirementMatch).filter(RequirementMatch.job_requirement_id == req.id).first()
        if old:
            db.execute(delete(EvidenceMapping).where(EvidenceMapping.requirement_match_id == old.id))
            db.delete(old)
            db.flush()

        result = match_requirement(req.requirement_text, evidences)
        rm = RequirementMatch(
            user_id=user_id,
            job_requirement_id=req.id,
            match_category=result.match_category,
            match_score=result.match_score,
            match_method="token_overlap",
            explanation=result.explanation,
        )
        db.add(rm)
        db.flush()

        evidence_json: list[dict] = []
        for ev, rel in result.evidence_hits:
            db.add(
                EvidenceMapping(
                    user_id=user_id,
                    requirement_match_id=rm.id,
                    evidence_type=ev.evidence_type,
                    relevance_score=rel,
                    **_fk_for_evidence(ev),
                )
            )
            evidence_json.append(
                {
                    "evidence_type": ev.evidence_type,
                    "evidence_id": ev.evidence_id,
                    "relevance_score": rel,
                }
            )
        matches_out.append(
            {
                "job_requirement_id": req.id,
                "match_category": result.match_category,
                "match_score": float(result.match_score),
                "explanation": result.explanation,
                "missing": result.missing,
                "evidence": evidence_json,
            }
        )
    db.commit()
    return {"matches": matches_out}


def get_scores(db: Session, user_id: uuid.UUID, jd_id: uuid.UUID) -> dict:
    _jd_or_404(db, user_id, jd_id)
    reqs = (
        db.query(JobRequirement)
        .filter(JobRequirement.job_description_id == jd_id, JobRequirement.user_id == user_id)
        .all()
    )
    req_ids = [r.id for r in reqs]
    rm_by_req: dict[uuid.UUID, RequirementMatch] = {}
    if req_ids:
        for m in db.query(RequirementMatch).filter(RequirementMatch.job_requirement_id.in_(req_ids)).all():
            rm_by_req[m.job_requirement_id] = m
    rows: list[tuple[str, str]] = []
    for r in reqs:
        m = rm_by_req.get(r.id)
        cat = m.match_category if m else "none"
        rows.append((r.importance, cat))

    rv = (
        db.query(ResumeVersion)
        .filter(ResumeVersion.job_description_id == jd_id, ResumeVersion.user_id == user_id)
        .order_by(ResumeVersion.created_at.desc())
        .first()
    )
    pdf_path = rv.pdf_storage_path if rv else None
    return build_scores_payload(rows, pdf_path)


def _evidence_source(
    db: Session, user_id: uuid.UUID, ev: EvidenceItem
) -> tuple[str, list[str]]:
    if ev.evidence_type == "experience_bullet":
        b = db.get(ExperienceBullet, ev.evidence_id)
        if not b or b.user_id != user_id:
            raise AppHTTPException(404, "Evidence not found", "EVIDENCE_NOT_FOUND")
        return b.content, list(b.technologies or [])
    if ev.evidence_type == "project_bullet":
        b = db.get(ProjectBullet, ev.evidence_id)
        if not b or b.user_id != user_id:
            raise AppHTTPException(404, "Evidence not found", "EVIDENCE_NOT_FOUND")
        return b.content, list(b.technologies or [])
    if ev.evidence_type == "achievement":
        b = db.get(Achievement, ev.evidence_id)
        if not b or b.user_id != user_id:
            raise AppHTTPException(404, "Evidence not found", "EVIDENCE_NOT_FOUND")
        return b.content, []
    if ev.evidence_type == "skill":
        b = db.get(Skill, ev.evidence_id)
        if not b or b.user_id != user_id:
            raise AppHTTPException(404, "Evidence not found", "EVIDENCE_NOT_FOUND")
        return b.name, [b.name]
    if ev.evidence_type == "education":
        b = db.get(Education, ev.evidence_id)
        if not b or b.user_id != user_id:
            raise AppHTTPException(404, "Evidence not found", "EVIDENCE_NOT_FOUND")
        return b.institution, []
    if ev.evidence_type == "certification":
        b = db.get(Certification, ev.evidence_id)
        if not b or b.user_id != user_id:
            raise AppHTTPException(404, "Evidence not found", "EVIDENCE_NOT_FOUND")
        return b.name, []
    raise AppHTTPException(404, "Evidence not found", "EVIDENCE_NOT_FOUND")


def optimize_job(
    db: Session,
    user_id: uuid.UUID,
    jd_id: uuid.UUID,
    *,
    resume_template_id: uuid.UUID,
    version_label: str | None,
) -> dict:
    _jd_or_404(db, user_id, jd_id)
    tpl_count = db.query(ResumeTemplate).count()
    if tpl_count == 0:
        raise AppHTTPException(422, "No resume template configured", "NO_TEMPLATE")
    tpl = db.get(ResumeTemplate, resume_template_id)
    if not tpl:
        raise AppHTTPException(404, "Resume template not found", "TEMPLATE_NOT_FOUND")

    reqs = (
        db.query(JobRequirement)
        .filter(JobRequirement.job_description_id == jd_id, JobRequirement.user_id == user_id)
        .all()
    )
    if not reqs:
        raise AppHTTPException(422, "Analyze requirements first", "NO_REQUIREMENTS")

    req_ids = [r.id for r in reqs]
    matches = db.query(RequirementMatch).filter(RequirementMatch.job_requirement_id.in_(req_ids)).all()
    if len(matches) != len(reqs):
        raise AppHTTPException(422, "Run match before optimize", "NO_MATCHES")

    evidences = _load_verified_evidence(db, user_id)
    allowed_ids = {e.evidence_id for e in evidences}
    req_terms: set[str] = set()
    for r in reqs:
        req_terms |= tokenize(r.requirement_text)

    run = OptimizationRun(
        user_id=user_id,
        job_description_id=jd_id,
        status="completed",
        model_profile=get_provider().name,
        prompt_version=PROMPT_VERSION,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    provider = get_provider().bind(db, user_id)
    provider.structured("optimize", "build resume bullets", schema_hint="bullets")

    rv = ResumeVersion(
        user_id=user_id,
        job_description_id=jd_id,
        optimization_run_id=run.id,
        resume_template_id=resume_template_id,
        version_label=version_label,
        status="draft",
    )
    db.add(rv)
    db.flush()

    section = ResumeSection(
        user_id=user_id,
        resume_version_id=rv.id,
        section_key="experience",
        title="Relevant experience",
        sort_order=0,
    )
    db.add(section)
    db.flush()

    seen_evidence: set[uuid.UUID] = set()
    sort_i = 0
    for m in matches:
        if m.match_category not in ("direct", "transferable", "partial"):
            continue
        maps = db.query(EvidenceMapping).filter(EvidenceMapping.requirement_match_id == m.id).all()
        for em in maps:
            eid = (
                em.experience_bullet_id
                or em.project_bullet_id
                or em.achievement_id
                or em.skill_id
                or em.education_id
                or em.certification_id
            )
            if not eid or eid in seen_evidence:
                continue
            seen_evidence.add(eid)
            try:
                assert_evidence_ids_allowed([eid], allowed_ids)
            except ValueError as exc:
                raise AppHTTPException(422, str(exc), "EVIDENCE_NOT_ALLOWED") from exc

            ev_item = next((e for e in evidences if e.evidence_id == eid), None)
            if not ev_item:
                continue
            source_content, technologies = _evidence_source(db, user_id, ev_item)
            content = source_content
            keywords = pick_keywords_from_text(req_terms, source_content, technologies)
            validation_status = compute_validation_status(content, source_content, keywords, technologies)
            db.add(
                ResumeBullet(
                    user_id=user_id,
                    resume_section_id=section.id,
                    content=content,
                    source_content=source_content,
                    change_reason="Aligned verified evidence to job requirements",
                    keywords=keywords,
                    validation_status=validation_status,
                    approval_status="pending",
                    evidence_ids=[eid],
                    sort_order=sort_i,
                )
            )
            sort_i += 1

    db.commit()
    return {"resume_version_id": rv.id, "optimization_run_id": run.id, "bullets_created": sort_i}


def get_resume_version(db: Session, user_id: uuid.UUID, rv_id: uuid.UUID) -> dict:
    rv = _rv_or_404(db, user_id, rv_id)
    sections = (
        db.query(ResumeSection)
        .filter(ResumeSection.resume_version_id == rv_id, ResumeSection.user_id == user_id)
        .order_by(ResumeSection.sort_order)
        .all()
    )
    sec_ids = [s.id for s in sections]
    bullets_by_sec: dict[uuid.UUID, list] = {s.id: [] for s in sections}
    if sec_ids:
        for b in (
            db.query(ResumeBullet)
            .filter(ResumeBullet.resume_section_id.in_(sec_ids), ResumeBullet.user_id == user_id)
            .order_by(ResumeBullet.sort_order)
            .all()
        ):
            bullets_by_sec[b.resume_section_id].append(b)
    return {
        "id": rv.id,
        "job_description_id": rv.job_description_id,
        "status": rv.status,
        "version_label": rv.version_label,
        "sections": [
            {
                "id": s.id,
                "section_key": s.section_key,
                "title": s.title,
                "sort_order": s.sort_order,
                "bullets": [
                    {
                        "id": b.id,
                        "content": b.content,
                        "source_content": b.source_content,
                        "change_reason": b.change_reason,
                        "keywords": b.keywords,
                        "validation_status": b.validation_status,
                        "approval_status": b.approval_status,
                        "evidence_ids": b.evidence_ids,
                        "sort_order": b.sort_order,
                    }
                    for b in bullets_by_sec[s.id]
                ],
            }
            for s in sections
        ],
    }


def _technologies_for_evidence(db: Session, user_id: uuid.UUID, eid: uuid.UUID) -> list[str]:
    eb = db.get(ExperienceBullet, eid)
    if eb and eb.user_id == user_id:
        return list(eb.technologies or [])
    pb = db.get(ProjectBullet, eid)
    if pb and pb.user_id == user_id:
        return list(pb.technologies or [])
    sk = db.get(Skill, eid)
    if sk and sk.user_id == user_id:
        return [sk.name]
    return []


def approve_bullet(
    db: Session, user_id: uuid.UUID, rv_id: uuid.UUID, bullet_id: uuid.UUID, content: str | None
) -> ResumeBullet:
    _rv_or_404(db, user_id, rv_id)
    b = (
        db.query(ResumeBullet)
        .join(ResumeSection, ResumeSection.id == ResumeBullet.resume_section_id)
        .filter(
            ResumeBullet.id == bullet_id,
            ResumeBullet.user_id == user_id,
            ResumeSection.resume_version_id == rv_id,
        )
        .first()
    )
    if not b:
        raise AppHTTPException(404, "Bullet not found", "BULLET_NOT_FOUND")
    if b.validation_status == "failed":
        raise AppHTTPException(422, "Bullet validation failed", "VALIDATION_FAILED")
    new_content = content if content is not None else b.content
    techs = _technologies_for_evidence(db, user_id, b.evidence_ids[0]) if b.evidence_ids else []
    if has_new_numbers(new_content, b.source_content):
        raise AppHTTPException(422, "New numbers not allowed in edited content", "VALIDATION_FAILED")
    b.content = new_content
    vstatus = compute_validation_status(new_content, b.source_content, b.keywords, techs)
    if vstatus == "failed":
        raise AppHTTPException(422, "Bullet validation failed", "VALIDATION_FAILED")
    b.validation_status = vstatus
    b.approval_status = "approved"
    db.commit()
    db.refresh(b)
    return b


def reject_bullet(db: Session, user_id: uuid.UUID, rv_id: uuid.UUID, bullet_id: uuid.UUID) -> ResumeBullet:
    _rv_or_404(db, user_id, rv_id)
    b = (
        db.query(ResumeBullet)
        .join(ResumeSection, ResumeSection.id == ResumeBullet.resume_section_id)
        .filter(
            ResumeBullet.id == bullet_id,
            ResumeBullet.user_id == user_id,
            ResumeSection.resume_version_id == rv_id,
        )
        .first()
    )
    if not b:
        raise AppHTTPException(404, "Bullet not found", "BULLET_NOT_FOUND")
    b.approval_status = "rejected"
    db.commit()
    db.refresh(b)
    return b


def submit_approval(db: Session, user_id: uuid.UUID, rv_id: uuid.UUID) -> ResumeVersion:
    rv = _rv_or_404(db, user_id, rv_id)
    sec_ids = [
        s.id
        for s in db.query(ResumeSection.id).filter(ResumeSection.resume_version_id == rv_id).all()
    ]
    if sec_ids:
        pending = (
            db.query(ResumeBullet)
            .filter(ResumeBullet.resume_section_id.in_(sec_ids), ResumeBullet.approval_status == "pending")
            .count()
        )
        if pending:
            raise AppHTTPException(409, "Bullets still pending approval", "PENDING_BULLETS")
        failed = (
            db.query(ResumeBullet)
            .filter(ResumeBullet.resume_section_id.in_(sec_ids), ResumeBullet.validation_status == "failed")
            .count()
        )
        if failed:
            raise AppHTTPException(422, "Bullets failed validation", "VALIDATION_FAILED")
    rv.status = "approved"
    rv.approved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(rv)
    return rv


def list_llm_usage(db: Session, user_id: uuid.UUID) -> dict:
    rows = (
        db.query(LlmUsageLog)
        .filter(LlmUsageLog.user_id == user_id)
        .order_by(LlmUsageLog.created_at.desc())
        .all()
    )
    total_tokens = sum(r.total_tokens or 0 for r in rows)
    by_op: dict[str, int] = {}
    for r in rows:
        by_op[r.operation] = by_op.get(r.operation, 0) + (r.total_tokens or 0)
    items = [
        {
            "id": r.id,
            "provider": r.provider,
            "operation": r.operation,
            "model": r.model,
            "prompt_version": r.prompt_version,
            "total_tokens": r.total_tokens,
            "cost_usd": float(r.cost_usd) if r.cost_usd is not None else None,
            "created_at": r.created_at,
        }
        for r in rows
    ]
    return {
        "items": items,
        "total": len(items),
        "summary": {"total_tokens": total_tokens, "by_operation": by_op},
    }