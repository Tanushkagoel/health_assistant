from datetime import date

from sqlalchemy.orm import Session

from app.db import models


def get_or_create_user(
    db: Session,
    *,
    name: str | None = None,
    phone: str | None = None,
    email: str | None = None,
) -> models.User:
    user = None
    if phone:
        user = db.query(models.User).filter(models.User.phone == phone).first()
    if not user and email:
        user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        user = models.User(name=name, phone=phone, email=email)
        db.add(user)
        db.commit()
        db.refresh(user)
    elif name and not user.name:
        user.name = name
        db.commit()
        db.refresh(user)
    return user


def create_appointment(
    db: Session,
    *,
    user_id: int,
    department: str,
    appointment_date: date,
    slot: str,
    doctor: str | None = None,
) -> models.Appointment:
    appointment = models.Appointment(
        user_id=user_id,
        department=department,
        doctor=doctor,
        appointment_date=appointment_date,
        slot=slot,
        status="confirmed",
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment


def get_appointment(db: Session, appointment_id: int) -> models.Appointment | None:
    return db.query(models.Appointment).filter(models.Appointment.id == appointment_id).first()


def list_appointments_for_user(db: Session, user_id: int) -> list[models.Appointment]:
    return (
        db.query(models.Appointment)
        .filter(models.Appointment.user_id == user_id)
        .order_by(models.Appointment.appointment_date.desc())
        .all()
    )


def cancel_appointment(db: Session, appointment_id: int) -> models.Appointment | None:
    appointment = get_appointment(db, appointment_id)
    if appointment:
        appointment.status = "cancelled"
        db.commit()
        db.refresh(appointment)
    return appointment


def reschedule_appointment(
    db: Session,
    appointment_id: int,
    *,
    appointment_date: date,
    slot: str,
) -> models.Appointment | None:
    appointment = get_appointment(db, appointment_id)
    if appointment:
        appointment.appointment_date = appointment_date
        appointment.slot = slot
        appointment.status = "confirmed"
        db.commit()
        db.refresh(appointment)
    return appointment


def save_message(
    db: Session,
    *,
    session_id: str,
    role: str,
    message: str,
    user_id: int | None = None,
) -> models.ConversationMessage:
    record = models.ConversationMessage(
        session_id=session_id,
        role=role,
        message=message,
        user_id=user_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_recent_messages(db: Session, session_id: str, limit: int = 10) -> list[models.ConversationMessage]:
    return (
        db.query(models.ConversationMessage)
        .filter(models.ConversationMessage.session_id == session_id)
        .order_by(models.ConversationMessage.created_at.desc())
        .limit(limit)
        .all()
    )


def update_user_profile(
    db: Session,
    *,
    phone: str | None = None,
    email: str | None = None,
    name: str | None = None,
) -> models.User:
    return get_or_create_user(db, name=name, phone=phone, email=email)


def get_patient_profile_summary(
    db: Session,
    *,
    phone: str | None = None,
    email: str | None = None,
    name: str | None = None,
) -> dict:
    if not phone and not email:
        return {
            "name": name,
            "phone": phone,
            "email": email,
            "total_appointments": 0,
            "upcoming_appointments": 0,
            "next_appointment_date": None,
            "next_appointment_department": None,
            "profile_complete": bool(name and phone),
        }

    user = get_or_create_user(db, name=name, phone=phone, email=email)
    appointments = list_appointments_for_user(db, user.id)
    today = date.today()
    upcoming = [a for a in appointments if a.status == "confirmed" and a.appointment_date >= today]
    next_appt = upcoming[0] if upcoming else None

    return {
        "name": user.name or name,
        "phone": user.phone or phone,
        "email": user.email or email,
        "total_appointments": len(appointments),
        "upcoming_appointments": len(upcoming),
        "next_appointment_date": next_appt.appointment_date if next_appt else None,
        "next_appointment_department": next_appt.department if next_appt else None,
        "profile_complete": bool((user.name or name) and (user.phone or phone)),
    }
