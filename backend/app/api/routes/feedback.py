from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import ChatInteraction, FeedbackEntry, get_db
from app.schemas.api import FeedbackRequest, FeedbackResponse

router = APIRouter(tags=["feedback"])


@router.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(
    payload: FeedbackRequest,
    db: Session = Depends(get_db),
) -> FeedbackResponse:
    interaction = (
        db.query(ChatInteraction)
        .filter(ChatInteraction.id == payload.interaction_id)
        .first()
    )
    if interaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat interaction not found.",
        )

    entry = FeedbackEntry(
        interaction_id=payload.interaction_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return FeedbackResponse(status="saved", feedback_id=entry.id)
