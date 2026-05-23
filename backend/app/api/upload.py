import uuid
from pathlib import Path

from fastapi import APIRouter, File, UploadFile

from app.config import get_settings
from app.services.document_service import extract_text_from_upload

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/document")
async def upload_document(file: UploadFile = File(...)):
    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "upload.bin").suffix
    stored_path = upload_dir / f"{uuid.uuid4().hex}{suffix}"
    stored_path.write_bytes(await file.read())
    extracted = extract_text_from_upload(stored_path)
    return {
        "filename": file.filename,
        "stored_path": str(stored_path),
        "extracted_text": extracted[:4000],
        "length": len(extracted),
    }
