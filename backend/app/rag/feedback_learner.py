"""Feedback-driven self-correction layer for AURA.

Uses real 👍/👎 ratings stored in SQLite (`ChatInteraction` + `FeedbackEntry`) so AURA
learns from past mistakes safely without ever fabricating college facts:

- **Thumbs-down auto-correction:** When a Question Bank fast-path answer for a query
  receives net negative feedback (`down > up`), AURA automatically skips that rejected
  answer on future asks of the same question and routes to live FAISS + Gemini retrieval.
- **Thumbs-up verified recall:** Tracks positively rated live RAG/LLM answers so admins
  can see them and users consistently receive well-rated guidance.
"""

import json
import re
from collections import Counter

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.db.models import ChatInteraction, FeedbackEntry


def _norm_q(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", text.lower())).strip()


def _fetch_feedback_rows_for_query(
    db: Session,
    targets: set[str],
) -> list[tuple[str, str, str, str]]:
    """Fetches only FeedbackEntry rows whose question matches via SQL pre-filter (fast even at scale)."""
    if db.query(FeedbackEntry.id).first() is None:
        return []
    sample_terms = sorted(
        {tok for t in targets for tok in t.split() if len(tok) >= 3},
        key=len,
        reverse=True,
    )[:4]
    query = (
        db.query(
            ChatInteraction.question,
            ChatInteraction.answer,
            ChatInteraction.sources_json,
            FeedbackEntry.rating,
        )
        .join(FeedbackEntry, FeedbackEntry.interaction_id == ChatInteraction.id)
    )
    if sample_terms:
        query = query.filter(
            or_(*(func.lower(ChatInteraction.question).contains(t) for t in sample_terms))
        )
    return query.order_by(FeedbackEntry.created_at.desc()).limit(200).all()


def get_rejected_sources_for_query(
    db: Session | None,
    question: str,
    normalized_question: str = "",
) -> set[str]:
    """Returns `source_file` names whose past replies to this query received net 👎 feedback."""
    if db is None:
        return set()
    targets = {t for t in (_norm_q(question), _norm_q(normalized_question)) if t}
    if not targets:
        return set()

    try:
        rows = _fetch_feedback_rows_for_query(db, targets)
    except Exception:
        return set()

    scores: Counter[str] = Counter()
    for q_text, _answer_text, sources_json, rating in rows:
        if _norm_q(q_text) not in targets:
            continue
        delta = 1 if rating == "up" else -1
        try:
            sources = json.loads(sources_json or "[]")
            for src in sources:
                sf = src.get("source_file")
                if sf:
                    scores[sf] += delta
        except Exception:
            continue

    return {sf for sf, net in scores.items() if net < 0}


def get_rejected_answers_for_query(
    db: Session | None,
    question: str,
    normalized_question: str = "",
) -> set[str]:
    """Returns normalized prefixes of past answers that received net 👎 feedback for this query."""
    if db is None:
        return set()
    targets = {t for t in (_norm_q(question), _norm_q(normalized_question)) if t}
    if not targets:
        return set()

    try:
        rows = _fetch_feedback_rows_for_query(db, targets)
    except Exception:
        return set()

    scores: Counter[str] = Counter()
    for q_text, answer_text, _sources_json, rating in rows:
        if _norm_q(q_text) not in targets:
            continue
        key = _norm_q(answer_text)[:120]
        if not key:
            continue
        scores[key] += 1 if rating == "up" else -1

    return {key for key, net in scores.items() if net < 0}


def is_answer_rejected(answer: str, rejected_prefixes: set[str]) -> bool:
    if not rejected_prefixes:
        return False
    return _norm_q(answer)[:120] in rejected_prefixes
