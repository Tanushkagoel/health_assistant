from datetime import date

from pydantic import BaseModel


class PatientProfileRequest(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None


class PatientProfileResponse(BaseModel):
    name: str | None
    phone: str | None
    email: str | None
    total_appointments: int
    upcoming_appointments: int
    next_appointment_date: date | None = None
    next_appointment_department: str | None = None
    profile_complete: bool
