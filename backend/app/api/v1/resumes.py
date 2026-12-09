"""Resume LaTeX render, downloads, and ATS report routes."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.exceptions import AppHTTPException
from app.db.session import get_db
from app.models.entities import (
    EvaluationReport,
    JobDescription,
    ResumeBullet,
    ResumeSection,
    ResumeTemplate,
    ResumeVersion,
    User,
    UserProfile,
)
from app.resume.ats import (
    SCORE_TYPE_ATS,
    build_ats_report,
    run_pdftotext,
    score_for_storage,
)
from app.resume.render import (
    CLASSIC_JINJA_PATH,
    CLASSIC_SLUG,
    build_render_context,
    compile_pdflatex,
    find_binary,
    render_tex,
    user_storage_dir,
)

router = APIRouter(prefix="/resume-versions", tags=["resumes"])


def _version_for_user(db: Session, user_id: uuid.UUID, version_id: uuid.UUID) -> ResumeVersion:
    version = db.get(ResumeVersion, version_id)
    if not version or version.user_id != user_id:
        raise AppHTTPException(404, "Resume version not found", "RESUME_VERSION_NOT_FOUND")
    return version


def ensure_classic_template(db: Session) -> ResumeTemplate:
    # intent: seed system classic template on first render, not via alembic
    row = (
        db.query(ResumeTemplate)
        .filter(ResumeTemplate.slug == CLASSIC_SLUG, ResumeTemplate.user_id.is_(None))
        .first()
    )
    if row:
        return row
    row = ResumeTemplate(
        name="Classic",
        slug=CLASSIC_SLUG,
        jinja_path=CLASSIC_JINJA_PATH,
        engine="pdflatex",
        user_id=None,
        is_active=True,
    )
    db.add(row)
    db.flush()
    return row


def _approved_sections(db: Session, user_id: uuid.UUID, version_id: uuid.UUID):
    sections = (
        db.query(ResumeSection)
        .filter(ResumeSection.resume_version_id == version_id, ResumeSection.user_id == user_id)
        .order_by(ResumeSection.sort_order.asc())
        .all()
    )
    out: list[tuple[str, list[str]]] = []
    for section in sections:
        bullets = (
            db.query(ResumeBullet)
            .filter(
                ResumeBullet.resume_section_id == section.id,
                ResumeBullet.user_id == user_id,
                ResumeBullet.approval_status == "approved",
                ResumeBullet.validation_status == "passed",
            )
            .order_by(ResumeBullet.sort_order.asc())
            .all()
        )
        if bullets:
            out.append((section.title, [b.content for b in bullets]))
    return out


def _upsert_ats_report(db: Session, user_id: uuid.UUID, version_id: uuid.UUID, report: dict) -> None:
    score = score_for_storage(report)
    breakdown = {}
    block = report.get("ats_compatibility")
    if block and isinstance(block, dict):
        breakdown = block.get("breakdown") or {}
    existing = (
        db.query(EvaluationReport)
        .filter(
            EvaluationReport.resume_version_id == version_id,
            EvaluationReport.score_type == SCORE_TYPE_ATS,
        )
        .first()
    )
    if existing:
        existing.score_value = score
        existing.breakdown = breakdown
    else:
        db.add(
            EvaluationReport(
                user_id=user_id,
                resume_version_id=version_id,
                score_type=SCORE_TYPE_ATS,
                score_value=score,
                breakdown=breakdown,
            )
        )


@router.post("/{version_id}/render")
def render_resume_version(
    version_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = _version_for_user(db, user.id, version_id)
    if version.status != "approved":
        raise AppHTTPException(409, "Resume version is not approved", "NOT_APPROVED")

    template = db.get(ResumeTemplate, version.resume_template_id)
    if not template:
        template = ensure_classic_template(db)
        version.resume_template_id = template.id

    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    full_name = profile.full_name if profile else user.email.split("@")[0]
    headline = profile.headline if profile else None
    summary = profile.summary if profile else None
    contact: list[str] = []
    if user.email:
        contact.append(user.email)
    if profile:
        if profile.phone:
            contact.append(profile.phone)
        if profile.location:
            contact.append(profile.location)

    sections = _approved_sections(db, user.id, version_id)
    context = build_render_context(
        full_name=full_name,
        headline=headline,
        summary=summary,
        contact_parts=contact,
        sections=sections,
    )
    jinja_path = template.jinja_path
    tex_content = render_tex(jinja_path, context)

    storage_dir = user_storage_dir(settings.storage_root, user.id)
    storage_dir.mkdir(parents=True, exist_ok=True)
    tex_name = f"resume_{version_id}.tex"
    pdf_name = f"resume_{version_id}.pdf"
    tex_path = storage_dir / tex_name
    pdf_path = storage_dir / pdf_name
    tex_path.write_text(tex_content, encoding="utf-8")
    version.tex_storage_path = str(tex_path)
    db.commit()

    pdflatex = find_binary("pdflatex")
    if not pdflatex:
        raise AppHTTPException(
            503,
            "pdflatex is not installed or not on PATH",
            "RENDER_UNAVAILABLE",
        )

    try:
        compile_pdflatex(tex_path, pdf_path)
    except FileNotFoundError:
        raise AppHTTPException(
            503,
            "pdflatex is not installed or not on PATH",
            "RENDER_UNAVAILABLE",
        )
    except RuntimeError as exc:
        raise AppHTTPException(503, str(exc), "RENDER_TIMEOUT")

    version.pdf_storage_path = str(pdf_path)
    db.commit()

    return {
        "tex_ready": True,
        "pdf_ready": True,
        "tex_storage_path": version.tex_storage_path,
        "pdf_storage_path": version.pdf_storage_path,
    }


@router.get("/{version_id}/download/tex")
def download_tex(
    version_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = _version_for_user(db, user.id, version_id)
    if not version.tex_storage_path:
        raise AppHTTPException(404, "TeX artifact not found", "ARTIFACT_NOT_FOUND")
    path = Path(version.tex_storage_path)
    if not path.is_file():
        raise AppHTTPException(404, "TeX artifact not found", "ARTIFACT_NOT_FOUND")
    return FileResponse(path, media_type="application/x-tex", filename=path.name)


@router.get("/{version_id}/download/pdf")
def download_pdf(
    version_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = _version_for_user(db, user.id, version_id)
    if not version.pdf_storage_path:
        raise AppHTTPException(404, "PDF artifact not found", "ARTIFACT_NOT_FOUND")
    path = Path(version.pdf_storage_path)
    if not path.is_file():
        raise AppHTTPException(404, "PDF artifact not found", "ARTIFACT_NOT_FOUND")
    return FileResponse(path, media_type="application/pdf", filename=path.name)


@router.get("/{version_id}/ats-report")
def ats_report(
    version_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = _version_for_user(db, user.id, version_id)
    job = db.get(JobDescription, version.job_description_id)

    has_pdf = bool(
        version.pdf_storage_path and Path(version.pdf_storage_path).is_file()
    )
    warnings: list[str] = []
    extracted: str | None = None
    if has_pdf:
        extracted = run_pdftotext(Path(version.pdf_storage_path))
        if extracted is None:
            from app.resume.ats import find_pdftotext

            if not find_pdftotext():
                warnings.append("pdftotext not installed")

    report = build_ats_report(
        has_pdf=has_pdf,
        extracted_text=extracted,
        email=user.email,
        job_text=job.raw_text if job else None,
        warnings=warnings,
    )
    _upsert_ats_report(db, user.id, version_id, report)
    db.commit()
    return report