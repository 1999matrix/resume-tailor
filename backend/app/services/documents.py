import uuid
from io import BytesIO
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppHTTPException
from app.models.entities import SourceDocument, User

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

ALLOWED_EXT = {".pdf", ".docx", ".txt"}
EXT_CONTENT_TYPE = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


def _ext(filename: str) -> str:
    return Path(filename).suffix.lower()


def _validate_magic(ext: str, data: bytes) -> bool:
    if ext == ".pdf":
        return data.startswith(b"%PDF")
    if ext == ".docx":
        return data.startswith(b"PK")
    if ext == ".txt":
        try:
            data.decode("utf-8")
            return True
        except UnicodeDecodeError:
            return False
    return False


def _extract_text(ext: str, data: bytes) -> tuple[str | None, str | None]:
    """Returns (text, failure_reason)."""
    if ext == ".txt":
        try:
            return data.decode("utf-8"), None
        except UnicodeDecodeError:
            return None, "Invalid UTF-8 text"

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            return None, "pypdf not installed"
        try:
            reader = PdfReader(BytesIO(data))
            parts = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(parts).strip() or None, None
        except Exception as exc:
            return None, str(exc)

    if ext == ".docx":
        try:
            from docx import Document
        except ImportError:
            return None, "python-docx not installed"
        try:
            doc = Document(BytesIO(data))
            return "\n".join(p.text for p in doc.paragraphs).strip() or None, None
        except Exception as exc:
            return None, str(exc)

    return None, "Unsupported type"


def list_documents(db: Session, user_id: uuid.UUID) -> tuple[list[SourceDocument], int]:
    items = (
        db.query(SourceDocument)
        .filter(SourceDocument.user_id == user_id)
        .order_by(SourceDocument.created_at.desc())
        .all()
    )
    return items, len(items)


def get_document(db: Session, user_id: uuid.UUID, doc_id: uuid.UUID) -> SourceDocument:
    row = (
        db.query(SourceDocument)
        .filter(SourceDocument.id == doc_id, SourceDocument.user_id == user_id)
        .first()
    )
    if not row:
        raise AppHTTPException(404, "Not found", "NOT_FOUND")
    return row


def upload_document(db: Session, user: User, file: UploadFile) -> SourceDocument:
    data = file.file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise AppHTTPException(413, "File exceeds 10 MB limit", "FILE_TOO_LARGE")

    raw_name = file.filename or "upload"
    ext = _ext(raw_name)
    if ext not in ALLOWED_EXT:
        raise AppHTTPException(415, "Unsupported file type", "UNSUPPORTED_MEDIA_TYPE")
    if not _validate_magic(ext, data):
        raise AppHTTPException(415, "File content does not match extension", "UNSUPPORTED_MEDIA_TYPE")

    stored_name = f"{uuid.uuid4()}{ext}"
    user_dir = Path(settings.storage_root) / str(user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    full_path = user_dir / stored_name
    full_path.write_bytes(data)

    text, fail = _extract_text(ext, data)
    parse_status = "success" if fail is None and text is not None else "failed"
    if fail and text is None:
        extracted = fail
    else:
        extracted = text

    row = SourceDocument(
        user_id=user.id,
        filename=raw_name,
        content_type=EXT_CONTENT_TYPE.get(ext, file.content_type or "application/octet-stream"),
        storage_path=str(full_path),
        extracted_text=extracted,
        parse_status=parse_status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row