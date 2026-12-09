from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class JobDescriptionCreate(BaseModel):
    title: str | None = None
    company: str | None = None
    source_url: str | None = None
    raw_text: str = Field(min_length=1)
    source_document_id: UUID | None = None


class JobDescriptionUpdate(BaseModel):
    title: str | None = None
    company: str | None = None
    source_url: str | None = None
    raw_text: str | None = None
    source_document_id: UUID | None = None


class JobDescriptionRead(BaseModel):
    id: UUID
    title: str | None
    company: str | None
    source_url: str | None
    raw_text: str
    source_document_id: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobDescriptionList(BaseModel):
    items: list[JobDescriptionRead]
    total: int


class AnalyzeRequest(BaseModel):
    replace: bool = False


class AnalyzeResponse(BaseModel):
    job_description_id: UUID
    requirements_count: int


class RequirementRead(BaseModel):
    id: UUID
    requirement_text: str
    category: str | None
    importance: str
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class RequirementList(BaseModel):
    items: list[RequirementRead]
    total: int


class RequirementPatch(BaseModel):
    requirement_text: str | None = None
    category: str | None = None
    importance: str | None = None


class MatchRequest(BaseModel):
    pass


class EvidenceRef(BaseModel):
    evidence_type: str
    evidence_id: UUID
    relevance_score: float


class MatchItem(BaseModel):
    job_requirement_id: UUID
    match_category: str
    match_score: float
    explanation: str
    missing: bool
    evidence: list[EvidenceRef]


class MatchResponse(BaseModel):
    matches: list[MatchItem]


class ScoreBlock(BaseModel):
    value: int | None
    breakdown: dict


class ScoresResponse(BaseModel):
    scores: dict[str, ScoreBlock]
    disclaimer: str


class OptimizeRequest(BaseModel):
    resume_template_id: UUID
    version_label: str | None = None


class OptimizeResponse(BaseModel):
    resume_version_id: UUID
    optimization_run_id: UUID
    bullets_created: int


class BulletApproveRequest(BaseModel):
    content: str | None = None


class ResumeBulletRead(BaseModel):
    id: UUID
    content: str
    source_content: str
    change_reason: str
    keywords: list[str]
    validation_status: str
    approval_status: str
    evidence_ids: list[UUID]
    sort_order: int

    model_config = {"from_attributes": True}


class ResumeSectionRead(BaseModel):
    id: UUID
    section_key: str
    title: str
    sort_order: int
    bullets: list[ResumeBulletRead]


class ResumeVersionRead(BaseModel):
    id: UUID
    job_description_id: UUID
    status: str
    version_label: str | None
    sections: list[ResumeSectionRead]


class SubmitApprovalResponse(BaseModel):
    id: UUID
    status: str
    approved_at: datetime | None


class LlmUsageItem(BaseModel):
    id: UUID
    provider: str
    operation: str
    model: str | None
    prompt_version: str
    total_tokens: int | None
    cost_usd: float | None
    created_at: datetime


class LlmUsageList(BaseModel):
    items: list[LlmUsageItem]
    total: int
    summary: dict