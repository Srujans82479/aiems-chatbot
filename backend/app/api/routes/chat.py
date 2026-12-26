import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.models import ChatInteraction, get_db
from app.schemas.api import ChatRequest, ChatResponse, ChatSourceSchema

router = APIRouter(tags=["chat"])


def _persist_interaction(
    db: Session,
    session_id: str,
    question: str,
    result,
) -> ChatInteraction:
    interaction = ChatInteraction(
        session_id=session_id,
        question=question,
        answer=result.answer,
        mode=result.mode,
        grounded=result.grounded,
        top_score=result.top_score,
        sources_json=json.dumps(result.sources, ensure_ascii=False),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    payload: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ChatResponse:
    question = payload.question.strip()
    if len(question) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a meaningful question.",
        )

    session_id = payload.session_id or str(uuid.uuid4())
    history_dicts = [m.model_dump() for m in payload.history]
    pipeline = request.app.state.rag_pipeline
    pipeline.sync_if_changed(db)
    result = await pipeline.ask(question, history=history_dicts)
    interaction = _persist_interaction(db, session_id, question, result)

    return ChatResponse(
        answer=result.answer,
        sources=[ChatSourceSchema(**s) for s in result.sources],
        mode=result.mode,
        grounded=result.grounded,
        session_id=session_id,
        interaction_id=interaction.id,
        related_questions=result.related_questions,
    )


@router.post("/chat/stream")
async def chat_stream_endpoint(
    payload: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Server-Sent Events (SSE) endpoint streaming metadata, tokens, and completion."""
    question = payload.question.strip()
    if len(question) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a meaningful question.",
        )

    session_id = payload.session_id or str(uuid.uuid4())
    history_dicts = [m.model_dump() for m in payload.history]
    pipeline = request.app.state.rag_pipeline
    pipeline.sync_if_changed(db)
    result = await pipeline.ask(question, history=history_dicts)
    interaction = _persist_interaction(db, session_id, question, result)

    async def event_generator():
        meta_event = {
            "type": "meta",
            "mode": result.mode,
            "grounded": result.grounded,
            "sources": result.sources,
            "session_id": session_id,
            "interaction_id": interaction.id,
            "related_questions": result.related_questions,
        }
        yield f"data: {json.dumps(meta_event, ensure_ascii=False)}\n\n"

        # Stream answer progressively in crisp readable chunks
        words = result.answer.split(" ")
        chunk_size = 6
        for idx in range(0, len(words), chunk_size):
            piece = " ".join(words[idx : idx + chunk_size])
            if idx + chunk_size < len(words):
                piece += " "
            yield f"data: {json.dumps({'type': 'token', 'content': piece}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.008)

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
