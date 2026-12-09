"""Application tracker CRUD (notes stored as plain text)."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppHTTPException
from app.models.entities import ApplicationTracker, JobDescription, ResumeVersion

VALID_STATUSES = frozenset({"saved", "applied", "interview", "offer", "rejected", "withdrawn"})


def _job_for_user(db: Session, user_id: uuid.UUID, job_id: uuid.UUID) -> JobDescription:
    job = db.get(JobDescription, job_id)
    if not job or job.user_id != user_id:
        raise AppHTTPException(404, "Job description not found", "JOB_NOT_FOUND")
    return job


def _resume_for_user(db: Session, user_id: uuid.UUID, resume_id: uuid.UUID | None) -> ResumeVersion | None:
    if resume_id is None:
        return None
    version = db.get(ResumeVersion, resume_id)
    if not version or version.user_id != user_id:
        raise AppHTTPException(404, "Resume version not found", "RESUME_VERSION_NOT_FOUND")
    return version


def list_applications(db: Session, user_id: uuid.UUID) -> tuple[list[ApplicationTracker], int]:
    q = (
        db.query(ApplicationTracker)
        .filter(ApplicationTracker.user_id == user_id)
        .order_by(ApplicationTracker.updated_at.desc())
    )
    items = q.all()
    return items, len(items)


def create_application(
    db: Session,
    user_id: uuid.UUID,
    *,
    job_description_id: uuid.UUID,
    resume_version_id: uuid.UUID | None,
    status: str,
    notes: str | None,
    applied_at,
) -> ApplicationTracker:
    if status not in VALID_STATUSES:
        raise AppHTTPException(422, "Invalid application status", "VALIDATION_ERROR")
    _job_for_user(db, user_id, job_description_id)
    _resume_for_user(db, user_id, resume_version_id)
    row = ApplicationTracker(
        user_id=user_id,
        job_description_id=job_description_id,
        resume_version_id=resume_version_id,
        status=status,
        notes=notes,
        applied_at=applied_at,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_application(db: Session, user_id: uuid.UUID, application_id: uuid.UUID) -> ApplicationTracker:
    row = db.get(ApplicationTracker, application_id)
    if not row or row.user_id != user_id:
        raise AppHTTPException(404, "Application not found", "APPLICATION_NOT_FOUND")
    return row


def update_application_fields(
    db: Session,
    user_id: uuid.UUID,
    application_id: uuid.UUID,
    fields: dict,
) -> ApplicationTracker:
    row = get_application(db, user_id, application_id)
    if "job_description_id" in fields:
        _job_for_user(db, user_id, fields["job_description_id"])
        row.job_description_id = fields["job_description_id"]
    if "resume_version_id" in fields:
        rid = fields["resume_version_id"]
        if rid is not None:
            _resume_for_user(db, user_id, rid)
        row.resume_version_id = rid
    if "status" in fields:
        status = fields["status"]
        if status not in VALID_STATUSES:
            raise AppHTTPException(422, "Invalid application status", "VALIDATION_ERROR")
        row.status = status
    if "notes" in fields:
        row.notes = fields["notes"]
    if "applied_at" in fields:
        row.applied_at = fields["applied_at"]
    db.commit()
    db.refresh(row)
    return row


def delete_application(db: Session, user_id: uuid.UUID, application_id: uuid.UUID) -> None:
    row = get_application(db, user_id, application_id)
    db.delete(row)
    db.commit()