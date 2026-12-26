from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import DocumentRecord, get_db
from app.schemas.api import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request, db: Session = Depends(get_db)) -> HealthResponse:
    settings = getattr(request.app.state, "settings", None) or get_settings()
    pipeline = request.app.state.rag_pipeline
    pipeline.sync_if_changed(db, force=True)
    docs_count = db.query(DocumentRecord).count()
    return HealthResponse(
        status="ok",
        llm_provider=settings.llm_provider,
        embedding_model=settings.embedding_model,
        indexed_chunks=pipeline.indexed_chunks,
        documents_count=docs_count,
    )
