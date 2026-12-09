import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.applications import (
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationRead,
    ApplicationUpdate,
)
from app.services import applications as application_service

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=ApplicationListResponse)
def list_applications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = application_service.list_applications(db, user.id)
    return ApplicationListResponse(items=items, total=total)


@router.post("", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
def create_application(
    body: ApplicationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return application_service.create_application(
        db,
        user.id,
        job_description_id=body.job_description_id,
        resume_version_id=body.resume_version_id,
        status=body.status,
        notes=body.notes,
        applied_at=body.applied_at,
    )


@router.patch("/{application_id}", response_model=ApplicationRead)
def update_application(
    application_id: uuid.UUID,
    body: ApplicationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fields = body.model_dump(exclude_unset=True)
    return application_service.update_application_fields(db, user.id, application_id, fields)


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    application_service.delete_application(db, user.id, application_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)