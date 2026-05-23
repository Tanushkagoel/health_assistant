import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import run_chat

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    return run_chat(db, request)


@router.post("/upload", response_model=ChatResponse)
async def chat_with_upload(
    message: str = "Analyze this uploaded document",
    session_id: str | None = None,
    phone: str | None = None,
    email: str | None = None,
    name: str | None = None,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "upload.bin").suffix
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    stored_path = upload_dir / stored_name
    content_bytes = await file.read()
    stored_path.write_bytes(content_bytes)

    from app.services.document_service import extract_text_from_upload, is_image_file

    if is_image_file(stored_path):
        extracted = None
    else:
        extracted = extract_text_from_upload(stored_path, original_filename=file.filename)
    request = ChatRequest(
        message=message,
        session_id=session_id,
        phone=phone,
        email=email,
        name=name,
    )
    return run_chat(
        db,
        request,
        uploaded_content=extracted,
        uploaded_filename=file.filename,
        uploaded_file_path=str(stored_path),
    )
