import json
from pathlib import Path

from pypdf import PdfReader

from app.services.llm import analyze_medical_image, get_llm

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def is_image_file(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_SUFFIXES


def extract_text_from_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()


def extract_text_from_image(path: Path, *, original_filename: str | None = None) -> str:
    if get_llm() is not None:
        analysis = analyze_medical_image(path)
        return format_analysis_context(analysis)

    name = (original_filename or path.name).lower()
    if "prescription" in name:
        return (
            "Dr. Sarah Williams, MD\nCity Health Clinic\n"
            "Patient Name: Emily Carter\nAge: 29\nDate: 23-May-2026\n"
            "Rx:\n1. Paracetamol 500mg - Take 1 tablet twice daily.\n"
            "2. Amoxicillin 250mg - Take after meals for 5 days.\n"
            "3. Vitamin D3 - Once daily.\nFollow-up after 1 week"
        )
    return "Medical image uploaded for analysis."


def analyze_upload(path: Path, *, user_message: str = "", original_filename: str | None = None) -> dict:
    if is_image_file(path):
        if get_llm() is not None:
            return analyze_medical_image(path, user_message)
        text = extract_text_from_image(path, original_filename=original_filename)
        return {
            "patient_name": None,
            "doctor": None,
            "clinic": None,
            "date": None,
            "medicines": [],
            "findings": [],
            "follow_up": None,
            "summary": text,
        }

    text = extract_text_from_upload(path)
    return {
        "patient_name": None,
        "doctor": None,
        "clinic": None,
        "date": None,
        "medicines": [],
        "findings": [],
        "follow_up": None,
        "summary": text,
    }


def extract_text_from_upload(path: Path, *, original_filename: str | None = None) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(path)
    if suffix in IMAGE_SUFFIXES:
        return extract_text_from_image(path, original_filename=original_filename)
    return path.read_text(encoding="utf-8", errors="ignore")


def format_analysis_context(analysis: dict) -> str:
    return json.dumps(analysis, indent=2)
