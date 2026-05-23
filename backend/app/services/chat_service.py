import json
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.db import crud
from app.graph.workflow import build_workflow
from app.schemas.chat import AgentEvent, ChatRequest, ChatResponse, ToolEvent


def run_chat(
    db: Session,
    request: ChatRequest,
    *,
    uploaded_content: str | None = None,
    uploaded_filename: str | None = None,
    uploaded_file_path: str | None = None,
) -> ChatResponse:
    session_id = request.session_id or str(uuid.uuid4())

    history_records = crud.get_recent_messages(db, session_id, limit=10)
    history = [{"role": r.role, "message": r.message} for r in reversed(history_records)]

    crud.save_message(db, session_id=session_id, role="user", message=request.message)

    user = None
    if request.phone or request.email:
        user = crud.get_or_create_user(
            db,
            name=request.name,
            phone=request.phone,
            email=request.email,
        )

    message = request.message
    if uploaded_content:
        message = f"{request.message}\n\n[Uploaded file: {uploaded_filename or 'document'}]\n{uploaded_content[:3000]}"

    workflow = build_workflow(db)
    result = workflow.invoke(
        {
            "message": message,
            "session_id": session_id,
            "phone": request.phone,
            "email": request.email,
            "name": request.name,
            "history": history,
            "uploaded_content": uploaded_content,
            "uploaded_file_path": uploaded_file_path,
            "tool_events": [],
            "agent_events": [],
        }
    )

    response_text = result.get("response", "I am here to help with healthcare support and appointments.")
    tool_context_parts = []
    for event in result.get("tool_events", []):
        if event.get("status") == "completed" and event.get("output") is not None:
            tool_context_parts.append(f"[{event['tool']}]: {json.dumps(event['output'])}")
    stored_response = response_text
    if tool_context_parts:
        stored_response = f"{response_text}\n\n" + "\n".join(tool_context_parts)

    crud.save_message(
        db,
        session_id=session_id,
        role="assistant",
        message=stored_response,
        user_id=user.id if user else None,
    )

    patient_profile = None
    if request.phone or request.email:
        patient_profile = crud.get_patient_profile_summary(
            db,
            phone=request.phone,
            email=request.email,
            name=request.name,
        )

    return ChatResponse(
        response=response_text,
        session_id=session_id,
        routed_to=result.get("routed_to"),
        tool_events=[ToolEvent(**event) for event in result.get("tool_events", [])],
        agent_events=[AgentEvent(**event) for event in result.get("agent_events", [])],
        detected_patient=result.get("detected_patient"),
        patient_profile=patient_profile,
    )
