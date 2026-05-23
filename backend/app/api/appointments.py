from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import crud, models
from app.db.session import get_db
from app.schemas.appointments import (
    AppointmentResponse,
    BookAppointmentRequest,
    CancelAppointmentRequest,
    RescheduleAppointmentRequest,
    SlotsRequest,
    SlotsResponse,
)
from app.tools.appointment_tools import DEPARTMENTS, SLOT_TEMPLATES, create_appointment_tools

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.get("", response_model=list[AppointmentResponse])
def list_appointments(
    phone: str | None = Query(default=None),
    email: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if not phone and not email:
        return []

    user = None
    if phone:
        user = db.query(models.User).filter(models.User.phone == phone).first()
    if not user and email:
        user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        return []

    appointments = crud.list_appointments_for_user(db, user.id)
    return [
        AppointmentResponse(
            id=a.id,
            patient_name=user.name,
            phone=user.phone,
            department=a.department,
            doctor=a.doctor,
            appointment_date=a.appointment_date,
            slot=a.slot,
            status=a.status,
        )
        for a in appointments
    ]


@router.post("/slots", response_model=SlotsResponse)
def get_slots(payload: SlotsRequest, db: Session = Depends(get_db)):
    tools = {tool.name: tool for tool in create_appointment_tools(db)}
    result = tools["fetch_slots"].invoke(
        {
            "department": payload.department,
            "appointment_date": payload.appointment_date.isoformat(),
        }
    )
    return SlotsResponse(
        department=result["department"],
        appointment_date=payload.appointment_date,
        slots=result.get("slots", SLOT_TEMPLATES),
    )


@router.post("/book", response_model=AppointmentResponse)
def book(payload: BookAppointmentRequest, db: Session = Depends(get_db)):
    tools = {tool.name: tool for tool in create_appointment_tools(db)}
    result = tools["book_appointment"].invoke(
        {
            "patient_name": payload.patient_name,
            "phone": payload.phone,
            "department": payload.department,
            "appointment_date": payload.appointment_date.isoformat(),
            "slot": payload.slot,
            "email": payload.email or "",
        }
    )
    appointment = crud.get_appointment(db, result["appointment_id"])
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    user = crud.get_or_create_user(db, phone=payload.phone, email=payload.email, name=payload.patient_name)
    return AppointmentResponse(
        id=appointment.id,
        patient_name=user.name,
        phone=user.phone,
        department=appointment.department,
        doctor=appointment.doctor,
        appointment_date=appointment.appointment_date,
        slot=appointment.slot,
        status=appointment.status,
    )


@router.post("/cancel")
def cancel(payload: CancelAppointmentRequest, db: Session = Depends(get_db)):
    appointment = crud.cancel_appointment(db, payload.appointment_id)
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return {"status": "cancelled", "appointment_id": appointment.id}


@router.post("/reschedule")
def reschedule(payload: RescheduleAppointmentRequest, db: Session = Depends(get_db)):
    appointment = crud.reschedule_appointment(
        db,
        payload.appointment_id,
        appointment_date=payload.appointment_date,
        slot=payload.slot,
    )
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return {
        "status": "rescheduled",
        "appointment_id": appointment.id,
        "appointment_date": appointment.appointment_date,
        "slot": appointment.slot,
    }


@router.get("/departments")
def departments():
    return {"departments": DEPARTMENTS}
