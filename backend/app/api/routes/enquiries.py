"""Admission callback enquiry capture (public submit, admin-only list/delete)."""

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.rate_limit import enforce_rate_limit
from app.core.security import verify_admin_key
from app.db.models import AdmissionEnquiry, get_db
from app.schemas.api import AdmissionEnquiryRequest, AdmissionEnquiryResponse

router = APIRouter(tags=["enquiries"])
admin_router = APIRouter(
    prefix="/admin",
    tags=["admin-enquiries"],
    dependencies=[Depends(verify_admin_key)],
)


def _normalize_phone(raw: str) -> str:
    cleaned = re.sub(r"[^\d+]", "", raw.strip())
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 10 or len(digits) > 15:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a valid 10-digit contact number.",
        )
    return cleaned


@router.post("/enquiries", response_model=AdmissionEnquiryResponse, status_code=status.HTTP_201_CREATED)
def submit_admission_enquiry(
    payload: AdmissionEnquiryRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AdmissionEnquiryResponse:
    """Stores a student's name and contact number for the AIEMS admissions team."""
    enforce_rate_limit(request, "chat")
    name = re.sub(r"\s+", " ", payload.name).strip()
    if len(name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter your full name.",
        )
    phone = _normalize_phone(payload.phone)
    row = AdmissionEnquiry(
        name=name,
        phone=phone,
        question=(payload.question.strip() if payload.question else None),
        session_id=(payload.session_id.strip() if payload.session_id else None),
        created_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return AdmissionEnquiryResponse(
        id=row.id,
        name=row.name,
        phone=row.phone,
        question=row.question,
        created_at=row.created_at,
    )


@admin_router.get("/enquiries", response_model=list[AdmissionEnquiryResponse])
def list_admission_enquiries(db: Session = Depends(get_db)) -> list[AdmissionEnquiryResponse]:
    """Admin-only list of saved admission enquiries (never exposed publicly)."""
    rows = (
        db.query(AdmissionEnquiry)
        .order_by(AdmissionEnquiry.created_at.desc())
        .limit(500)
        .all()
    )
    return [
        AdmissionEnquiryResponse(
            id=r.id,
            name=r.name,
            phone=r.phone,
            question=r.question,
            created_at=r.created_at,
        )
        for r in rows
    ]


@admin_router.delete("/enquiries/{enquiry_id}")
def delete_admission_enquiry(enquiry_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    row = db.query(AdmissionEnquiry).filter(AdmissionEnquiry.id == enquiry_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found.")
    db.delete(row)
    db.commit()
    return {"status": "deleted"}
