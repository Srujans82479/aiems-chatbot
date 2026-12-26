import re
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_admin_token, verify_admin_key
from app.db.models import DocumentRecord, get_db
from app.rag.loader import load_document
from app.schemas.api import (
    AdminLoginRequest,
    AdminLoginResponse,
    DocumentDetailResponse,
    DocumentNoteRequest,
    DocumentResponse,
    OfficialSiteSyncResponse,
    ReindexResponse,
)

# Public login route (no prior token required)
auth_router = APIRouter(prefix="/admin", tags=["admin-auth"])

# Protected CRUD & reindex routes
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(verify_admin_key)])

ALLOWED_EXTENSIONS = {".txt", ".pdf"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def _safe_filename(raw_name: str, default_ext: str = ".txt") -> str:
    stem = Path(raw_name).stem
    suffix = Path(raw_name).suffix.lower() or default_ext
    cleaned_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_").lower() or "document"
    return f"{cleaned_stem}{suffix}"


def _resolve_kb_file(kb_dir: Path, filename: str) -> Path:
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename.")
    target = (kb_dir / filename).resolve()
    if kb_dir.resolve() not in target.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file path.")
    return target


def _format_txt_document(title: str, category: str, source_url: str | None, content: str) -> str:
    lines = [
        f"TITLE: {title.strip()}",
        f"CATEGORY: {category.strip() or 'General'}",
    ]
    if source_url and source_url.strip():
        lines.append(f"SOURCE_URL: {source_url.strip()}")
    lines.extend(["", content.strip(), ""])
    return "\n".join(lines)


@auth_router.post("/login", response_model=AdminLoginResponse)
def admin_login(payload: AdminLoginRequest, request: Request) -> AdminLoginResponse:
    settings = getattr(request.app.state, "settings", None) or get_settings()
    user_ok = secrets.compare_digest(payload.username.strip(), settings.admin_username)
    pass_ok = secrets.compare_digest(payload.password, settings.admin_api_key)
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect admin username or password.",
        )
    token, expires_at = create_admin_token(settings.admin_username, settings)
    return AdminLoginResponse(
        token=token,
        username=settings.admin_username,
        expires_at=expires_at,
    )


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents(db: Session = Depends(get_db)) -> list[DocumentResponse]:
    records = db.query(DocumentRecord).order_by(DocumentRecord.filename.asc()).all()
    return [
        DocumentResponse(
            id=r.id,
            filename=r.filename,
            title=r.title,
            category=r.category,
            source_url=r.source_url,
            chunk_count=r.chunk_count,
            updated_at=r.updated_at,
        )
        for r in records
    ]


@router.get("/documents/{filename}", response_model=DocumentDetailResponse)
def read_document_detail(filename: str, request: Request) -> DocumentDetailResponse:
    pipeline = request.app.state.rag_pipeline
    target = _resolve_kb_file(pipeline.kb_dir, filename)
    if not target.exists() or target.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    doc = load_document(target)
    return DocumentDetailResponse(
        filename=doc.filename,
        title=doc.title,
        category=doc.category,
        source_url=doc.source_url,
        content=doc.text,
        editable=target.suffix.lower() == ".txt",
    )


@router.post("/notes", response_model=ReindexResponse)
def create_note(
    payload: DocumentNoteRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ReindexResponse:
    pipeline = request.app.state.rag_pipeline
    pipeline.kb_dir.mkdir(parents=True, exist_ok=True)
    base_name = payload.filename or payload.title
    safe_name = _safe_filename(base_name, default_ext=".txt")
    if not safe_name.endswith(".txt"):
        safe_name = f"{Path(safe_name).stem}.txt"

    destination = _resolve_kb_file(pipeline.kb_dir, safe_name)
    formatted = _format_txt_document(
        title=payload.title,
        category=payload.category,
        source_url=payload.source_url,
        content=payload.content,
    )
    destination.write_text(formatted, encoding="utf-8")

    docs_count, chunks_count = pipeline.reindex_all(db)
    return ReindexResponse(
        status="saved_and_indexed",
        documents_indexed=docs_count,
        chunks_indexed=chunks_count,
    )


@router.put("/documents/{filename}", response_model=ReindexResponse)
def update_document(
    filename: str,
    payload: DocumentNoteRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ReindexResponse:
    pipeline = request.app.state.rag_pipeline
    target = _resolve_kb_file(pipeline.kb_dir, filename)
    if target.suffix.lower() != ".txt":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .txt knowledge documents can be edited inline. Upload a new PDF to replace a PDF.",
        )
    formatted = _format_txt_document(
        title=payload.title,
        category=payload.category,
        source_url=payload.source_url,
        content=payload.content,
    )
    target.write_text(formatted, encoding="utf-8")

    docs_count, chunks_count = pipeline.reindex_all(db)
    return ReindexResponse(
        status="updated_and_indexed",
        documents_indexed=docs_count,
        chunks_indexed=chunks_count,
    )


@router.delete("/documents/{filename}", response_model=ReindexResponse)
def delete_document(
    filename: str,
    request: Request,
    db: Session = Depends(get_db),
) -> ReindexResponse:
    pipeline = request.app.state.rag_pipeline
    target = _resolve_kb_file(pipeline.kb_dir, filename)
    if not target.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    target.unlink()

    docs_count, chunks_count = pipeline.reindex_all(db)
    return ReindexResponse(
        status="deleted_and_indexed",
        documents_indexed=docs_count,
        chunks_indexed=chunks_count,
    )


@router.post("/documents", response_model=ReindexResponse)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ReindexResponse:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing filename.")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .txt and .pdf documents are allowed.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file uploaded.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 10 MB limit.",
        )

    pipeline = request.app.state.rag_pipeline
    safe_name = _safe_filename(file.filename)
    pipeline.kb_dir.mkdir(parents=True, exist_ok=True)
    destination = pipeline.kb_dir / safe_name
    destination.write_bytes(content)

    docs_count, chunks_count = pipeline.reindex_all(db)
    return ReindexResponse(
        status="uploaded_and_indexed",
        documents_indexed=docs_count,
        chunks_indexed=chunks_count,
    )


@router.post("/reindex", response_model=ReindexResponse)
def reindex_knowledge_base(
    request: Request,
    db: Session = Depends(get_db),
) -> ReindexResponse:
    pipeline = request.app.state.rag_pipeline
    docs_count, chunks_count = pipeline.reindex_all(db)
    return ReindexResponse(
        status="reindexed",
        documents_indexed=docs_count,
        chunks_indexed=chunks_count,
    )


@router.post("/sync-website", response_model=OfficialSiteSyncResponse)
def sync_official_website(
    request: Request,
    db: Session = Depends(get_db),
) -> OfficialSiteSyncResponse:
    """Fetches updated public text from https://aiems.edu.in/ and re-indexes if changed."""
    pipeline = request.app.state.rag_pipeline
    result, docs_count, chunks_count = pipeline.sync_official_site(db)
    if result.pages_fetched == 0:
        status_label = "unreachable"
    elif result.changed:
        status_label = "updated_and_indexed"
    else:
        status_label = "up_to_date"
    return OfficialSiteSyncResponse(
        status=status_label,
        changed=result.changed,
        pages_checked=result.pages_checked,
        pages_fetched=result.pages_fetched,
        synced_at=result.synced_at,
        documents_indexed=docs_count,
        chunks_indexed=chunks_count,
        errors=result.errors,
    )
