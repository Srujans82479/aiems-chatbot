import asyncio
import json
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.rate_limit import enforce_rate_limit
from app.db.models import ChatInteraction, get_db
from app.rag.llm import build_retrieval_only_answer
from app.rag.pipeline import RAGAnswer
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
    enforce_rate_limit(request, "chat")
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
    result = await pipeline.ask(
        question, history=history_dicts, db=db, language=payload.language
    )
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
    """Server-Sent Events (SSE) endpoint with true Gemini token streaming on live RAG queries."""
    enforce_rate_limit(request, "chat")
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

    fast_result, stream_ctx = await pipeline.prepare_stream(
        question, history=history_dicts, db=db, language=payload.language
    )

    if fast_result is not None or stream_ctx is None:
        result = fast_result
        interaction = _persist_interaction(db, session_id, question, result)

        async def fast_generator():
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
            # Smooth word-by-word streaming while losslessly preserving every space & newline
            tokens = re.findall(r"[ \t]*\S+[ \t]*|[ \t]+|\n+", result.answer)
            # Keep total typing time snappy for very long lists (e.g. 23 faculty rows ~3s)
            delay = 0.045 if len(tokens) <= 60 else max(0.014, 2.8 / len(tokens))
            for idx, piece in enumerate(tokens):
                yield f"data: {json.dumps({'type': 'token', 'content': piece}, ensure_ascii=False)}\n\n"
                if idx + 1 < len(tokens) and piece.strip():
                    await asyncio.sleep(delay)
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        return StreamingResponse(
            fast_generator(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def live_gemini_generator():
        # Create DB row first so meta includes interaction_id immediately for feedback/copy
        placeholder = RAGAnswer(
            answer="",
            sources=stream_ctx["sources"],
            mode="llm",
            grounded=True,
            top_score=stream_ctx["top_score"],
            related_questions=stream_ctx["related_questions"],
        )
        interaction = _persist_interaction(db, session_id, question, placeholder)
        meta_event = {
            "type": "meta",
            "mode": "llm",
            "grounded": True,
            "sources": stream_ctx["sources"],
            "session_id": session_id,
            "interaction_id": interaction.id,
            "related_questions": stream_ctx["related_questions"],
        }
        yield f"data: {json.dumps(meta_event, ensure_ascii=False)}\n\n"

        collected: list[str] = []
        mode_used = "llm"
        try:
            async for chunk in stream_ctx["stream_fn"]():
                # Pace incoming Gemini blocks word-by-word while preserving leading/standalone spaces
                words = re.findall(r"[ \t]*\S+[ \t]*|[ \t]+|\n+", chunk)
                for idx, piece in enumerate(words):
                    collected.append(piece)
                    yield f"data: {json.dumps({'type': 'token', 'content': piece}, ensure_ascii=False)}\n\n"
                    if idx + 1 < len(words) and piece.strip():
                        await asyncio.sleep(0.025)
        except Exception:
            if not collected:
                mode_used = "retrieval_only"
                fallback_text = build_retrieval_only_answer(
                    stream_ctx["effective_question"], stream_ctx["hits"]
                )
                collected.append(fallback_text)
                yield f"data: {json.dumps({'type': 'token', 'content': fallback_text}, ensure_ascii=False)}\n\n"

        final_text = "".join(collected).strip()
        try:
            interaction.answer = final_text
            interaction.mode = mode_used
            db.commit()
        except Exception:
            db.rollback()
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        live_gemini_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
