import json
import re
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.services.document_service import analyze_upload, format_analysis_context, is_image_file
from app.services.llm import answer_question_about_image, classify_intent, invoke_llm
from app.tools.appointment_tools import (
    create_appointment_tools,
    default_slots_for_tomorrow,
    retrieve_documents,
    summarize_conversation,
)


class AgentState(TypedDict, total=False):
    message: str
    session_id: str
    phone: str | None
    email: str | None
    name: str | None
    history: list[dict]
    routed_to: str
    tool_events: list[dict]
    agent_events: list[dict]
    context: str
    response: str
    uploaded_content: str | None
    uploaded_file_path: str | None
    detected_patient: dict | None


def _add_agent_event(state: AgentState, agent: str, action: str) -> None:
    state.setdefault("agent_events", []).append({"agent": agent, "action": action})


def _add_tool_event(
    state: AgentState,
    tool: str,
    status: str,
    *,
    input_data: dict | None = None,
    output: Any = None,
    message: str | None = None,
) -> None:
    state.setdefault("tool_events", []).append(
        {
            "tool": tool,
            "status": status,
            "input": input_data,
            "output": output,
            "message": message,
        }
    )


def _extract_json_block(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return None


def _history_text(history: list[dict]) -> str:
    return "\n".join(f"{item['role']}: {item['message']}" for item in history[-8:])


def _is_confirmation(message: str) -> bool:
    text = message.lower().strip()
    phrases = [
        "yes",
        "yeah",
        "yep",
        "confirm",
        "proceed",
        "ok",
        "okay",
        "sure",
        "go ahead",
        "please do",
        "yes cancel",
        "yes please",
        "do it",
    ]
    return any(text == phrase or text.startswith(f"{phrase} ") for phrase in phrases)


def _pending_action_from_history(history: list[dict]) -> str | None:
    for item in reversed(history[-10:]):
        msg = item["message"].lower()
        if item["role"] == "assistant":
            if "cancel" in msg and any(k in msg for k in ["appointment", "proceed", "would you like", "confirm"]):
                return "cancel"
            if any(k in msg for k in ["reschedule", "modify", "change"]) and "appointment" in msg:
                return "reschedule"
        if item["role"] == "user" and "cancel" in msg:
            return "cancel"
        if item["role"] == "user" and any(k in msg for k in ["reschedule", "modify"]):
            return "reschedule"
    return None


def _extract_appointment_ids_from_text(text: str) -> list[int]:
    ids: list[int] = []
    for match in re.finditer(r'"appointment_id"\s*:\s*(\d+)', text):
        ids.append(int(match.group(1)))
    for match in re.finditer(r"(?:apt|appointment)\s*#?\s*(\d+)", text, re.I):
        ids.append(int(match.group(1)))
    explicit = re.search(r"(?:apt|appointment|id)\s*#?\s*(\d+)", text, re.I)
    if explicit:
        ids.append(int(explicit.group(1)))
    unique: list[int] = []
    for value in ids:
        if value not in unique:
            unique.append(value)
    return unique


def _resolve_appointment_id(
    message: str,
    history: list[dict],
    phone: str,
    email: str,
    appointment_tools: dict,
) -> int | None:
    ids = _extract_appointment_ids_from_text(message)
    if ids:
        return ids[0]

    for item in reversed(history):
        ids = _extract_appointment_ids_from_text(item["message"])
        if ids:
            return ids[0]

    if phone or email:
        output = appointment_tools["retrieve_appointments"].invoke({"phone": phone, "email": email or ""})
        confirmed = [a for a in output.get("appointments", []) if a.get("status") == "confirmed"]
        if confirmed:
            return confirmed[0]["appointment_id"]
    return None


def _parse_appointment_fields(message: str) -> dict:
    fields: dict[str, str] = {}
    phone_match = re.search(r"(\+?\d[\d\s-]{8,}\d)", message)
    if phone_match:
        fields["phone"] = re.sub(r"\s|-", "", phone_match.group(1))

    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    if date_match:
        fields["appointment_date"] = date_match.group(1)

    slot_match = re.search(r"(\d{1,2}:\d{2}\s?(?:AM|PM))", message, re.I)
    if slot_match:
        fields["slot"] = slot_match.group(1).upper().replace("  ", " ")

    for dept in ["cardiology", "dermatology", "dentist", "orthopedics", "pediatrics", "general"]:
        if dept in message.lower() or dept.replace("ology", "ologist") in message.lower():
            fields["department"] = dept
            break
    return fields


def build_workflow(db: Session):
    appointment_tools = {tool.name: tool for tool in create_appointment_tools(db)}

    def router_agent(state: AgentState) -> AgentState:
        _add_agent_event(state, "router", "Analyzing user intent")
        message = state["message"].lower()
        uploaded = state.get("uploaded_content")

        if uploaded and any(k in message for k in ["prescription", "report", "upload", "analyze", "medicine", "lab"]):
            state["routed_to"] = "document"
        elif any(k in message for k in ["summarize", "summary", "recap"]):
            state["routed_to"] = "summary"
        elif uploaded:
            state["routed_to"] = "document"
        elif _is_confirmation(state["message"]) and _pending_action_from_history(state.get("history", [])):
            state["routed_to"] = "appointment"
        else:
            state["routed_to"] = classify_intent(state["message"])
        _add_agent_event(state, "router", f"Routed to {state['routed_to']} agent")
        return state

    def appointment_agent(state: AgentState) -> AgentState:
        _add_agent_event(state, "appointment", "Processing appointment request")
        message = state["message"].lower()
        history = state.get("history", [])
        fields = _parse_appointment_fields(state["message"])
        phone = state.get("phone") or fields.get("phone", "")
        name = state.get("name") or "Patient"
        pending_action = _pending_action_from_history(history)
        wants_cancel = "cancel" in message or (_is_confirmation(state["message"]) and pending_action == "cancel")
        wants_reschedule = "reschedule" in message or "modify" in message or (
            _is_confirmation(state["message"]) and pending_action == "reschedule"
        )
        wants_book = ("book" in message or "schedule" in message) or (
            "confirm" in message and not wants_cancel and not wants_reschedule
        )

        if any(k in message for k in ["history", "my appointments", "retrieve"]) and not wants_cancel:
            _add_tool_event(state, "retrieve_appointments", "running", message="Retrieving appointment history...")
            output = appointment_tools["retrieve_appointments"].invoke({"phone": phone, "email": state.get("email") or ""})
            _add_tool_event(state, "retrieve_appointments", "completed", input_data={"phone": phone}, output=output)
            state["context"] = json.dumps(output, indent=2)
        elif wants_cancel:
            appointment_id = _resolve_appointment_id(
                state["message"],
                history,
                phone,
                state.get("email") or "",
                appointment_tools,
            )
            if not appointment_id:
                _add_tool_event(state, "retrieve_appointments", "running", message="Retrieving appointment history...")
                output = appointment_tools["retrieve_appointments"].invoke({"phone": phone, "email": state.get("email") or ""})
                _add_tool_event(state, "retrieve_appointments", "completed", input_data={"phone": phone}, output=output)
                state["context"] = json.dumps(
                    {"message": "Could not determine appointment ID. Here are your appointments.", **output},
                    indent=2,
                )
            else:
                _add_tool_event(state, "cancel_appointment", "running", message="Cancelling appointment...")
                output = appointment_tools["cancel_appointment"].invoke({"appointment_id": appointment_id})
                _add_tool_event(
                    state,
                    "cancel_appointment",
                    "completed",
                    input_data={"appointment_id": appointment_id},
                    output=output,
                )
                state["context"] = json.dumps(output, indent=2)
        elif wants_reschedule:
            appointment_id = _resolve_appointment_id(
                state["message"],
                history,
                phone,
                state.get("email") or "",
                appointment_tools,
            )
            if not appointment_id:
                state["context"] = json.dumps(
                    {"status": "not_found", "message": "Please share your appointment ID to reschedule."}
                )
            else:
                appointment_date = fields.get("appointment_date", default_slots_for_tomorrow()["appointment_date"])
                slot = fields.get("slot", "10:30 AM")
                _add_tool_event(state, "modify_appointment", "running", message="Rescheduling appointment...")
                payload = {
                    "appointment_id": appointment_id,
                    "appointment_date": appointment_date,
                    "slot": slot,
                }
                output = appointment_tools["modify_appointment"].invoke(payload)
                _add_tool_event(state, "modify_appointment", "completed", input_data=payload, output=output)
                state["context"] = json.dumps(output, indent=2)
        elif wants_book:
            department = fields.get("department", "general")
            appointment_date = fields.get("appointment_date", default_slots_for_tomorrow(department)["appointment_date"])
            slot = fields.get("slot", "10:30 AM")
            if "slot" not in fields:
                _add_tool_event(state, "fetch_slots", "running", message="Fetching available slots...")
                payload = {"department": department, "appointment_date": appointment_date}
                output = appointment_tools["fetch_slots"].invoke(payload)
                _add_tool_event(state, "fetch_slots", "completed", input_data=payload, output=output)
                state["context"] = json.dumps(output, indent=2)
            else:
                _add_tool_event(state, "book_appointment", "running", message="Booking appointment...")
                payload = {
                    "patient_name": name,
                    "phone": phone or "0000000000",
                    "department": department,
                    "appointment_date": appointment_date,
                    "slot": slot,
                    "email": state.get("email") or "",
                }
                output = appointment_tools["book_appointment"].invoke(payload)
                _add_tool_event(state, "book_appointment", "completed", input_data=payload, output=output)
                state["context"] = json.dumps(output, indent=2)
        else:
            department = fields.get("department", "general")
            appointment_date = fields.get("appointment_date", default_slots_for_tomorrow(department)["appointment_date"])
            _add_tool_event(state, "fetch_slots", "running", message="Fetching available slots...")
            payload = {"department": department, "appointment_date": appointment_date}
            output = appointment_tools["fetch_slots"].invoke(payload)
            _add_tool_event(state, "fetch_slots", "completed", input_data=payload, output=output)
            state["context"] = json.dumps(output, indent=2)
        return state

    def rag_agent(state: AgentState) -> AgentState:
        _add_agent_event(state, "rag", "Retrieving knowledge base documents")
        _add_tool_event(state, "retrieve_documents", "running", message="Retrieving documents...")
        output = retrieve_documents.invoke({"query": state["message"]})
        _add_tool_event(
            state,
            "retrieve_documents",
            "completed",
            input_data={"query": state["message"]},
            output={"count": output["count"]},
        )
        state["context"] = output["context"]
        return state

    def document_agent(state: AgentState) -> AgentState:
        _add_agent_event(state, "document", "Analyzing uploaded document")
        user_message = state.get("message", "")
        image_path = state.get("uploaded_file_path")
        path = Path(image_path) if image_path else None

        if path and path.exists() and is_image_file(path):
            _add_tool_event(state, "analyze_document", "running", message="Analyzing image with vision...")
            structured = analyze_upload(path, user_message=user_message)
            _add_tool_event(
                state,
                "analyze_document",
                "completed",
                message="Document analyzed",
                output=structured,
            )
            state["context"] = format_analysis_context(structured)
            state["uploaded_content"] = state["context"]
            if structured.get("patient_name"):
                state["detected_patient"] = {
                    "name": structured.get("patient_name"),
                    "doctor": structured.get("doctor"),
                    "clinic": structured.get("clinic"),
                    "date": structured.get("date"),
                }
            return state

        content = state.get("uploaded_content") or ""
        prompt = f"""Extract structured medical information from this content.
Return JSON with keys: patient_name, doctor, clinic, date, medicines (list of name/dosage/instructions), findings, follow_up, summary.

Content:
{content[:6000]}
"""
        llm_output = invoke_llm("You extract structured healthcare data.", prompt)
        structured = _extract_json_block(llm_output)
        _add_tool_event(
            state,
            "analyze_document",
            "completed",
            message="Document analyzed",
            output=structured or {"raw_analysis": llm_output},
        )
        state["context"] = llm_output
        return state

    def summary_agent(state: AgentState) -> AgentState:
        _add_agent_event(state, "summary", "Generating summary")
        conversation = _history_text(state.get("history", []))
        uploaded = state.get("uploaded_content") or ""
        combined = f"{conversation}\n\nUploaded Content:\n{uploaded}".strip()
        _add_tool_event(state, "summarize_conversation", "running", message="Generating summary...")
        output = summarize_conversation.invoke({"conversation_text": combined or state["message"]})
        _add_tool_event(state, "summarize_conversation", "completed", output=output)
        state["context"] = output["summary"]
        return state

    def finalize_response(state: AgentState) -> AgentState:
        _add_agent_event(state, "summary", "Composing final response")
        user_message = state["message"]
        image_path = state.get("uploaded_file_path")
        path = Path(image_path) if image_path else None

        if path and path.exists() and is_image_file(path) and state.get("routed_to") == "document":
            state["response"] = answer_question_about_image(
                path,
                user_message,
                state.get("context", ""),
            )
            return state

        system_prompt = (
            "You are a helpful healthcare front-desk AI assistant. "
            "Use the provided context and respond clearly. "
            "Respond in the same language as the user when possible. "
            "Do not provide definitive medical diagnosis. "
            "Personalize responses when patient name or contact details are available."
        )
        patient_bits = []
        if state.get("name"):
            patient_bits.append(f"Patient name: {state['name']}")
        if state.get("phone"):
            patient_bits.append(f"Phone: {state['phone']}")
        if state.get("email"):
            patient_bits.append(f"Email: {state['email']}")
        patient_context = "\n".join(patient_bits)
        user_prompt = f"""User message: {user_message}

Recent history:
{_history_text(state.get('history', []))}

Patient details:
{patient_context or 'Not provided'}

Agent route: {state.get('routed_to')}
Context:
{state.get('context', '')}
"""
        state["response"] = invoke_llm(system_prompt, user_prompt)
        return state

    def route_from_router(state: AgentState) -> str:
        return state.get("routed_to", "rag")

    graph = StateGraph(AgentState)
    graph.add_node("router", router_agent)
    graph.add_node("appointment", appointment_agent)
    graph.add_node("rag", rag_agent)
    graph.add_node("document", document_agent)
    graph.add_node("summary", summary_agent)
    graph.add_node("finalize", finalize_response)

    graph.set_entry_point("router")
    graph.add_conditional_edges(
        "router",
        route_from_router,
        {
            "appointment": "appointment",
            "rag": "rag",
            "document": "document",
            "summary": "summary",
        },
    )
    graph.add_edge("appointment", "finalize")
    graph.add_edge("rag", "finalize")
    graph.add_edge("document", "finalize")
    graph.add_edge("summary", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
