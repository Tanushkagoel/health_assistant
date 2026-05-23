from datetime import date

from pydantic import BaseModel, Field


class BookAppointmentRequest(BaseModel):
    patient_name: str
    phone: str
    department: str
    appointment_date: date
    slot: str
    doctor: str | None = None
    email: str | None = None


class CancelAppointmentRequest(BaseModel):
    appointment_id: int


class RescheduleAppointmentRequest(BaseModel):
    appointment_id: int
    appointment_date: date
    slot: str


class AppointmentResponse(BaseModel):
    id: int
    patient_name: str | None
    phone: str | None
    department: str
    doctor: str | None
    appointment_date: date
    slot: str
    status: str

    class Config:
        from_attributes = True


class SlotsRequest(BaseModel):
    department: str
    appointment_date: date


class SlotsResponse(BaseModel):
    department: str
    appointment_date: date
    slots: list[str] = Field(default_factory=list)
