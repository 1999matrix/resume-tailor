import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.documents import SourceDocumentListResponse, SourceDocumentRead
from app.services import documents as doc_svc

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=SourceDocumentListResponse)
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = doc_svc.list_documents(db, user.id)
    return SourceDocumentListResponse(items=items, total=total)


@router.get("/{doc_id}", response_model=SourceDocumentRead)
def get_document(
    doc_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return doc_svc.get_document(db, user.id, doc_id)


@router.post("/upload", response_model=SourceDocumentRead, status_code=201)
def upload_document(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
):
    return doc_svc.upload_document(db, user, file)