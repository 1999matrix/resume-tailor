import uuid
from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

ExperienceType = Literal["full_time", "part_time", "contract", "internship", "freelance"]
VerificationStatus = Literal["verified", "rejected"]
VerifyEntityType = Literal[
    "work_experience",
    "experience_bullet",
    "project",
    "project_bullet",
    "skill",
    "education",
    "certification",
    "achievement",
]

T = TypeVar("T")


class ListResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int


class UserProfileRead(BaseModel):
    id: uuid.UUID
    full_name: str
    headline: str | None = None
    summary: str | None = None
    location: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    website_url: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    full_name: str
    headline: str | None = None
    summary: str | None = None
    location: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    website_url: str | None = None


class VerifyRequest(BaseModel):
    entity_type: VerifyEntityType
    entity_id: uuid.UUID
    verification_status: VerificationStatus


class WorkExperienceCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    company_name: str
    title: str
    experience_type: ExperienceType = "full_time"
    location: str | None = None
    start_date: date
    end_date: date | None = None
    is_current: bool = False
    sort_order: int = 0
    source_document_id: uuid.UUID | None = None


class WorkExperienceUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    company_name: str | None = None
    title: str | None = None
    experience_type: ExperienceType | None = None
    location: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None
    sort_order: int | None = None
    source_document_id: uuid.UUID | None = None


class WorkExperienceRead(BaseModel):
    id: uuid.UUID
    company_name: str
    title: str
    experience_type: str
    location: str | None = None
    start_date: date
    end_date: date | None = None
    is_current: bool
    verification_status: str
    source_document_id: uuid.UUID | None = None
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExperienceBulletCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    content: str
    technologies: list[str] = Field(default_factory=list)
    sort_order: int = 0


class ExperienceBulletUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    content: str | None = None
    technologies: list[str] | None = None
    sort_order: int | None = None


class ExperienceBulletRead(BaseModel):
    id: uuid.UUID
    work_experience_id: uuid.UUID
    content: str
    technologies: list[str]
    verification_status: str
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    role: str | None = None
    url: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    description: str | None = None
    sort_order: int = 0


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    role: str | None = None
    url: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    description: str | None = None
    sort_order: int | None = None


class ProjectRead(BaseModel):
    id: uuid.UUID
    name: str
    role: str | None = None
    url: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    description: str | None = None
    verification_status: str
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectBulletCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    content: str
    technologies: list[str] = Field(default_factory=list)
    sort_order: int = 0


class ProjectBulletUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    content: str | None = None
    technologies: list[str] | None = None
    sort_order: int | None = None


class ProjectBulletRead(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    content: str
    technologies: list[str]
    verification_status: str
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SkillCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    category: str | None = None


class SkillUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    category: str | None = None


class SkillLinkUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    proficiency: int | None = None
    years_experience: float | None = None


class SkillRead(BaseModel):
    id: uuid.UUID
    name: str
    category: str | None = None
    verification_status: str
    proficiency: int | None = None
    years_experience: float | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EducationCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    institution: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    gpa: str | None = None
    sort_order: int = 0


class EducationUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    gpa: str | None = None
    sort_order: int | None = None


class EducationRead(BaseModel):
    id: uuid.UUID
    institution: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    gpa: str | None = None
    verification_status: str
    sort_order: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CertificationCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    issuer: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    credential_id: str | None = None


class CertificationUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    issuer: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    credential_id: str | None = None


class CertificationRead(BaseModel):
    id: uuid.UUID
    name: str
    issuer: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    credential_id: str | None = None
    verification_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AchievementCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    content: str
    achievement_date: date | None = None


class AchievementUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str | None = None
    content: str | None = None
    achievement_date: date | None = None


class AchievementRead(BaseModel):
    id: uuid.UUID
    title: str
    content: str
    achievement_date: date | None = None
    verification_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)