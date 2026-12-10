from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_current_user, normalize_role
from app.db.session import get_db
from app.models.document import Document, DocumentChunk
from app.models.user import User
from app.schemas.document import DocumentResponse, DocumentSearchResult
from app.services.document_service import extract_document, validate_document


router = APIRouter(prefix="/documents", tags=["Documents"])


def can_view_document(user: User, document: Document) -> bool:
    role = normalize_role(user.role)
    return role in {"Admin", "Recruiter"} or document.uploader_id == user.id


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    content = await file.read()
    try:
        extension = validate_document(file.filename or "", file.content_type or "", len(content))
        extracted_chunks = extract_document(content, file.filename or "document", extension)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    extracted_text = "\n".join(chunk["text"] for chunk in extracted_chunks)
    document = Document(
        uploader_id=current_user.id,
        filename=(file.filename or "document")[:255],
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        extracted_text=extracted_text,
    )
    db.add(document)
    db.flush()

    for index, chunk in enumerate(extracted_chunks, start=1):
        db.add(DocumentChunk(
            document_id=document.id,
            chunk_index=index,
            reference=chunk["reference"],
            text=chunk["text"],
        ))

    db.commit()
    db.refresh(document)
    return document


@router.get("", response_model=list[DocumentResponse])
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    role = normalize_role(current_user.role)
    query = db.query(Document)
    if role not in {"Admin", "Recruiter"}:
        query = query.filter(Document.uploader_id == current_user.id)
    return query.order_by(Document.created_at.desc()).all()


@router.get("/search", response_model=list[DocumentSearchResult])
def search_documents(
    q: str = Query(min_length=2, max_length=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = normalize_role(current_user.role)
    query = db.query(DocumentChunk, Document).join(Document, DocumentChunk.document_id == Document.id)
    if role not in {"Admin", "Recruiter"}:
        query = query.filter(Document.uploader_id == current_user.id)
    query = query.filter(func.lower(DocumentChunk.text).contains(q.lower().strip()))

    matches = query.limit(20).all()
    results = []
    for chunk, document in matches:
        excerpt = chunk.text
        if len(excerpt) > 500:
            excerpt = excerpt[:500].rsplit(" ", 1)[0] + "..."
        results.append(DocumentSearchResult(
            document_id=document.id,
            filename=document.filename,
            reference=chunk.reference,
            excerpt=excerpt,
        ))
    return results


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not can_view_document(current_user, document):
        raise HTTPException(status_code=403, detail="You do not have permission to access this document")
    return document
