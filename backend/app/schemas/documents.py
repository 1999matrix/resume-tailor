import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SourceDocumentRead(BaseModel):
    id: uuid.UUID
    filename: str
    content_type: str
    storage_path: str
    extracted_text: str | None = None
    parse_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SourceDocumentListResponse(BaseModel):
    items: list[SourceDocumentRead]
    total: int