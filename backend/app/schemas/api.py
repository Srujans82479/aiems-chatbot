from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ChatSourceSchema(BaseModel):
    title: str
    source_file: str
    source_url: str | None = None
    category: str | None = None
    excerpt: str
    score: float = Field(ge=0.0, le=1.0)


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=2000)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)
    session_id: str | None = Field(default=None, max_length=128)
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=12)
    language: Literal["auto", "en", "kn", "both"] = "auto"


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSourceSchema]
    mode: Literal["retrieval_only", "llm", "fallback"]
    grounded: bool
    session_id: str
    interaction_id: int
    related_questions: list[str] = Field(default_factory=list)


class FeedbackRequest(BaseModel):
    interaction_id: int = Field(..., ge=1)
    rating: Literal["up", "down"]
    comment: str | None = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    status: str
    feedback_id: int


class DocumentResponse(BaseModel):
    id: int
    filename: str
    title: str
    category: str
    source_url: str | None = None
    chunk_count: int
    updated_at: datetime


class ReindexResponse(BaseModel):
    status: str
    documents_indexed: int
    chunks_indexed: int


class OfficialSiteSyncResponse(BaseModel):
    status: str
    changed: bool
    pages_checked: int
    pages_fetched: int
    synced_at: str
    documents_indexed: int
    chunks_indexed: int
    errors: list[str] = Field(default_factory=list)


class AdminLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class AdminLoginResponse(BaseModel):
    token: str
    username: str
    expires_at: int


class DocumentDetailResponse(BaseModel):
    filename: str
    title: str
    category: str
    source_url: str | None = None
    content: str
    editable: bool


class DocumentNoteRequest(BaseModel):
    filename: str | None = Field(default=None, max_length=120)
    title: str = Field(..., min_length=2, max_length=180)
    category: str = Field(default="General", min_length=1, max_length=80)
    source_url: str | None = Field(default=None, max_length=500)
    content: str = Field(..., min_length=10, max_length=50000)


class HealthResponse(BaseModel):
    status: str
    llm_provider: str
    embedding_model: str
    indexed_chunks: int
    documents_count: int


class CustomQARequest(BaseModel):
    question_triggers: str = Field(..., min_length=2, max_length=2000)
    answer: str = Field(..., min_length=2, max_length=5000)
    category: str = Field(default="General", min_length=1, max_length=80)
    source_url: str | None = Field(default=None, max_length=500)
    auto_format: bool = True


class PolishQARequest(BaseModel):
    question_triggers: str = Field(default="", max_length=2000)
    answer: str = Field(..., min_length=2, max_length=5000)


class PolishQAResponse(BaseModel):
    polished_answer: str
    used_ai: bool


class CustomQAResponse(BaseModel):
    id: int
    question_triggers: str
    answer: str
    category: str
    source_url: str | None = None
    updated_at: datetime


class AnalyticsCountItem(BaseModel):
    question: str
    count: int


class FeedbackNoteItem(BaseModel):
    question: str
    comment: str | None = None
    created_at: datetime


class AdminAnalyticsResponse(BaseModel):
    total_chats: int
    grounded_count: int
    fallback_count: int
    feedback_up: int
    feedback_down: int
    custom_qa_count: int
    top_questions: list[AnalyticsCountItem] = Field(default_factory=list)
    unanswered_questions: list[AnalyticsCountItem] = Field(default_factory=list)
    recent_feedback: list[FeedbackNoteItem] = Field(default_factory=list)


class AdmissionEnquiryRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=7, max_length=25)
    question: str | None = Field(default=None, max_length=500)
    session_id: str | None = Field(default=None, max_length=128)


class AdmissionEnquiryResponse(BaseModel):
    id: int
    name: str
    phone: str
    question: str | None = None
    created_at: datetime
