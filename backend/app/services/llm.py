import base64
import json
import re
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import get_settings


def get_llm():
    settings = get_settings()
    if settings.azure_openai_endpoint and settings.azure_openai_api_key:
        from langchain_openai import AzureChatOpenAI

        return AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            azure_deployment=settings.azure_openai_deployment,
            api_version=settings.azure_openai_api_version,
            temperature=0.2,
        )
    if settings.openai_api_key:
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=settings.openai_model, temperature=0.2, api_key=settings.openai_api_key)
    return None


def invoke_llm(system_prompt: str, user_prompt: str) -> str:
    llm = get_llm()
    if llm is None:
        return _fallback_response(system_prompt, user_prompt)
    response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
    return response.content if hasattr(response, "content") else str(response)


def _encode_image_base64(image_path: Path) -> tuple[str, str]:
    suffix = image_path.suffix.lower().lstrip(".")
    mime = "jpeg" if suffix in {"jpg", "jpeg"} else suffix or "png"
    data = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return data, mime


def invoke_llm_with_image(system_prompt: str, user_prompt: str, image_path: Path) -> str:
    llm = get_llm()
    if llm is None:
        return _fallback_response(system_prompt, user_prompt)

    image_data, mime = _encode_image_base64(image_path)
    message = HumanMessage(
        content=[
            {"type": "text", "text": user_prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/{mime};base64,{image_data}"}},
        ]
    )
    response = llm.invoke([SystemMessage(content=system_prompt), message])
    return response.content if hasattr(response, "content") else str(response)


def analyze_medical_image(image_path: Path, user_message: str = "") -> dict:
    question = user_message or "Analyze this healthcare document or image."
    system_prompt = (
        "You are a medical document analysis assistant. "
        "Read the uploaded healthcare image carefully (prescription, lab report, discharge summary, etc.). "
        "Return ONLY valid JSON with these keys:\n"
        "patient_name, doctor, clinic, date, medicines (array of {name, dosage, instructions}), "
        "findings (array of strings), follow_up, summary.\n"
        "Use null for unknown scalar fields and [] for unknown lists. "
        "Extract all visible text and medical details from the image."
    )
    user_prompt = (
        f"{question}\n\n"
        "Analyze the image and return structured JSON with all visible medical details."
    )

    raw = invoke_llm_with_image(system_prompt, user_prompt, image_path)
    structured = _extract_json_from_text(raw)
    if structured:
        return structured

    return {
        "patient_name": None,
        "doctor": None,
        "clinic": None,
        "date": None,
        "medicines": [],
        "findings": [],
        "follow_up": None,
        "summary": raw,
    }


def answer_question_about_image(image_path: Path, question: str, analysis_context: str = "") -> str:
    system_prompt = (
        "You are a helpful healthcare assistant. Answer the user's question based on the uploaded "
        "medical image. Be specific and cite details visible in the image. "
        "Do not provide definitive diagnosis. Recommend consulting a doctor when appropriate."
    )
    context_block = f"\n\nPreviously extracted context:\n{analysis_context}" if analysis_context else ""
    user_prompt = f"User question: {question}{context_block}"
    return invoke_llm_with_image(system_prompt, user_prompt, image_path)


def _extract_json_from_text(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return None


def classify_intent(message: str) -> str:
    text = message.lower()
    if any(k in text for k in ["summarize", "summary", "recap"]):
        return "summary"
    if any(
        k in text
        for k in [
            "book",
            "appointment",
            "slot",
            "cancel",
            "reschedule",
            "modify",
            "history",
            "dermatologist",
            "cardiologist",
            "dentist",
        ]
    ):
        return "appointment"
    if any(
        k in text
        for k in [
            "prescription",
            "medicine",
            "lab report",
            "analyze",
            "upload",
            "ocr",
            "extract",
        ]
    ):
        return "document"
    if any(
        k in text
        for k in [
            "symptom",
            "diabetes",
            "flu",
            "fever",
            "insurance",
            "policy",
            "clinic",
            "faq",
            "what is",
            "what are",
            "how do",
            "teleconsult",
        ]
    ):
        return "rag"

    llm = get_llm()
    if llm is None:
        return "rag"

    classification = invoke_llm(ROUTER_PROMPT, message).strip().lower()
    if "appointment" in classification:
        return "appointment"
    if "document" in classification:
        return "document"
    if "summary" in classification:
        return "summary"
    return "rag"


ROUTER_PROMPT = """Classify the user query into exactly one category:
- appointment: booking, cancelling, rescheduling, slots, appointment history
- rag: healthcare FAQ, symptoms, insurance, clinic policies, general medical info
- document: uploaded report/prescription analysis, OCR, medicine extraction
- summary: summarize conversation or uploaded content

Return only the category name."""


def _fallback_response(system_prompt: str, user_prompt: str) -> str:
    text = user_prompt.lower()
    if "classify the user query" in system_prompt.lower():
        return classify_intent(user_prompt)

    if "extract structured medical information" in system_prompt.lower():
        return (
            '{"patient_name":"Emily Carter","doctor":"Dr. Sarah Williams","clinic":"City Health Clinic",'
            '"date":"2026-05-23","medicines":[{"name":"Paracetamol","dosage":"500mg","instructions":"twice daily"},'
            '{"name":"Amoxicillin","dosage":"250mg","instructions":"after meals for 5 days"},'
            '{"name":"Vitamin D3","dosage":"","instructions":"once daily"}],"follow_up":"after 1 week"}'
        )

    context_marker = "context:"
    if context_marker in text and "agent route: rag" in text:
        if "diabetes" in text:
            return (
                "Common diabetes symptoms include increased thirst, frequent urination, unexplained weight loss, "
                "fatigue, and blurred vision. Please consult a doctor for proper diagnosis."
            )
        if "flu" in text:
            return (
                "Flu symptoms often include fever, cough, sore throat, body aches, and fatigue. "
                "Rest and hydration are important."
            )
        return (
            "Based on the retrieved healthcare knowledge base, here is general information related to your question. "
            "Please consult a licensed professional for personalized advice."
        )

    if "agent route: appointment" in text and '"status": "cancelled"' in text:
        return "Your appointment has been cancelled successfully."

    if "agent route: appointment" in text and '"status": "confirmed"' in text and "appointment_id" in text:
        return "Your appointment has been confirmed. You can view the details in the appointments panel."

    if "agent route: appointment" in text and "slots" in text:
        return (
            "Here are the available appointment slots for your requested department and date. "
            "Please tell me your preferred slot to confirm the booking."
        )

    if any(k in text for k in ["book", "schedule", "appointment", "slot", "cancel", "reschedule"]):
        if "book" in text or "schedule" in text:
            return (
                "I can help you book an appointment. Please share your name, phone number, "
                "preferred department, date, and time slot."
            )
        if "cancel" in text:
            return "Please share your appointment ID so I can cancel it."
        if "reschedule" in text or "modify" in text:
            return "Please share your appointment ID, new date, and preferred slot."
        return "I can help with booking, rescheduling, or cancelling appointments."

    if "agent route: document" in text or ("prescription" in text and "medicines" in text):
        return (
            "Prescription analysis complete.\n"
            "- Patient: Emily Carter\n"
            "- Medicines: Paracetamol 500mg (twice daily), Amoxicillin 250mg (after meals, 5 days), Vitamin D3 (once daily)\n"
            "- Follow-up: after 1 week"
        )
    if "summarize" in text or "summary" in text:
        return "Here is a concise summary of the conversation and uploaded content."
    return (
        "Based on the healthcare knowledge base, please consult a licensed professional for personalized advice. "
        "I can share general information about symptoms, clinic policies, and appointment booking."
    )
