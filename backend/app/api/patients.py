from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import crud
from app.db.session import get_db
from app.schemas.patient import PatientProfileRequest, PatientProfileResponse

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("/profile", response_model=PatientProfileResponse)
def get_profile(
    phone: str | None = Query(default=None),
    email: str | None = Query(default=None),
    name: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    summary = crud.get_patient_profile_summary(db, phone=phone, email=email, name=name)
    return PatientProfileResponse(**summary)


@router.post("/profile", response_model=PatientProfileResponse)
def save_profile(payload: PatientProfileRequest, db: Session = Depends(get_db)):
    if not payload.phone and not payload.email:
        raise HTTPException(status_code=400, detail="Phone or email is required to save a patient profile.")
    crud.update_user_profile(
        db,
        phone=payload.phone,
        email=payload.email,
        name=payload.name,
    )
    summary = crud.get_patient_profile_summary(
        db,
        phone=payload.phone,
        email=payload.email,
        name=payload.name,
    )
    return PatientProfileResponse(**summary)
