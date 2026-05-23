from datetime import date, timedelta
from typing import Annotated

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.db import crud
from app.rag.retriever import format_retrieved_context, retrieve_documents as search_documents

DEPARTMENTS = {
    "general": "Dr. Sarah Williams",
    "cardiology": "Dr. James Miller",
    "dermatology": "Dr. Priya Sharma",
    "dentist": "Dr. Robert Chen",
    "orthopedics": "Dr. Lisa Anderson",
    "pediatrics": "Dr. Emily Carter",
}

SLOT_TEMPLATES = ["09:00 AM", "10:30 AM", "11:30 AM", "02:00 PM", "03:30 PM", "05:00 PM"]


def _normalize_department(department: str) -> str:
    value = department.lower().strip()
    aliases = {
        "cardiologist": "cardiology",
        "dermatologist": "dermatology",
        "dentist": "dentist",
        "orthopedic": "orthopedics",
        "pediatrician": "pediatrics",
        "general physician": "general",
        "gp": "general",
    }
    return aliases.get(value, value)


def create_appointment_tools(db: Session):
    @tool
    def fetch_slots(department: str, appointment_date: str) -> dict:
        """Fetch available appointment slots for a department on a given date (YYYY-MM-DD)."""
        dept = _normalize_department(department)
        if dept not in DEPARTMENTS:
            return {
                "department": department,
                "appointment_date": appointment_date,
                "slots": [],
                "message": f"Department '{department}' is not available. Try: {', '.join(DEPARTMENTS)}",
            }
        parsed_date = date.fromisoformat(appointment_date)
        if parsed_date < date.today():
            return {
                "department": dept,
                "appointment_date": appointment_date,
                "slots": [],
                "message": "Cannot book appointments in the past.",
            }
        return {
            "department": dept,
            "doctor": DEPARTMENTS[dept],
            "appointment_date": appointment_date,
            "slots": SLOT_TEMPLATES,
        }

    @tool
    def book_appointment(
        patient_name: str,
        phone: str,
        department: str,
        appointment_date: str,
        slot: str,
        email: str = "",
    ) -> dict:
        """Book an appointment for a patient."""
        dept = _normalize_department(department)
        user = crud.get_or_create_user(db, name=patient_name, phone=phone, email=email or None)
        appointment = crud.create_appointment(
            db,
            user_id=user.id,
            department=dept,
            doctor=DEPARTMENTS.get(dept),
            appointment_date=date.fromisoformat(appointment_date),
            slot=slot,
        )
        return {
            "status": "confirmed",
            "appointment_id": appointment.id,
            "patient_name": patient_name,
            "phone": phone,
            "department": dept,
            "doctor": DEPARTMENTS.get(dept),
            "appointment_date": appointment_date,
            "slot": slot,
        }

    @tool
    def cancel_appointment(appointment_id: int) -> dict:
        """Cancel an appointment by ID."""
        appointment = crud.cancel_appointment(db, appointment_id)
        if not appointment:
            return {"status": "not_found", "appointment_id": appointment_id}
        return {"status": "cancelled", "appointment_id": appointment_id}

    @tool
    def modify_appointment(appointment_id: int, appointment_date: str, slot: str) -> dict:
        """Reschedule an appointment to a new date and slot."""
        appointment = crud.reschedule_appointment(
            db,
            appointment_id,
            appointment_date=date.fromisoformat(appointment_date),
            slot=slot,
        )
        if not appointment:
            return {"status": "not_found", "appointment_id": appointment_id}
        return {
            "status": "rescheduled",
            "appointment_id": appointment_id,
            "appointment_date": appointment_date,
            "slot": slot,
        }

    @tool
    def retrieve_appointments(phone: str = "", email: str = "") -> dict:
        """Retrieve appointment history for a user by phone or email."""
        user = crud.get_or_create_user(db, phone=phone or None, email=email or None)
        appointments = crud.list_appointments_for_user(db, user.id)
        return {
            "count": len(appointments),
            "appointments": [
                {
                    "appointment_id": a.id,
                    "department": a.department,
                    "doctor": a.doctor,
                    "appointment_date": a.appointment_date.isoformat(),
                    "slot": a.slot,
                    "status": a.status,
                }
                for a in appointments
            ],
        }

    return [fetch_slots, book_appointment, cancel_appointment, modify_appointment, retrieve_appointments]


@tool
def retrieve_documents(query: str) -> dict:
    """Retrieve relevant healthcare documents from the knowledge base."""
    docs = search_documents(query, k=4)
    return {
        "query": query,
        "count": len(docs),
        "context": format_retrieved_context(docs),
    }


@tool
def summarize_conversation(conversation_text: str) -> dict:
    """Summarize a conversation transcript."""
    lines = [line.strip() for line in conversation_text.splitlines() if line.strip()]
    summary = " | ".join(lines[-6:]) if lines else "No conversation to summarize."
    return {"summary": summary, "message_count": len(lines)}


def default_slots_for_tomorrow(department: str = "general") -> dict:
    dept = _normalize_department(department)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    return {
        "department": dept,
        "doctor": DEPARTMENTS.get(dept, "Dr. Sarah Williams"),
        "appointment_date": tomorrow,
        "slots": SLOT_TEMPLATES,
    }
