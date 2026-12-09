import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ApplicationStatus = Literal["saved", "applied", "interview", "offer", "rejected", "withdrawn"]


class ApplicationCreate(BaseModel):
    job_description_id: uuid.UUID
    resume_version_id: uuid.UUID | None = None
    status: ApplicationStatus = "saved"
    notes: str | None = None
    applied_at: datetime | None = None


class ApplicationUpdate(BaseModel):
    job_description_id: uuid.UUID | None = None
    resume_version_id: uuid.UUID | None = None
    status: ApplicationStatus | None = None
    notes: str | None = None
    applied_at: datetime | None = None


class ApplicationRead(BaseModel):
    id: uuid.UUID
    job_description_id: uuid.UUID
    resume_version_id: uuid.UUID | None
    status: str
    notes: str | None
    applied_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApplicationListResponse(BaseModel):
    items: list[ApplicationRead]
    total: int = Field(ge=0)