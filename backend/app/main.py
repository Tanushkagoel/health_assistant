from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.appointments import router as appointments_router
from app.api.chat import router as chat_router
from app.api.patients import router as patients_router
from app.api.upload import router as upload_router
from app.config import get_settings
from app.db.session import Base, engine
from app.rag.ingest import ingest_knowledge_base


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    Path(get_settings().upload_dir).mkdir(parents=True, exist_ok=True)
    ingest_knowledge_base(force=False)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description="AI-powered healthcare appointment assistant with LangGraph multi-agent workflow",
        version="1.0.0",
        lifespan=lifespan,
    )

    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(chat_router)
    app.include_router(appointments_router)
    app.include_router(patients_router)
    app.include_router(upload_router)

    @app.get("/health")
    def health():
        return {"status": "ok", "service": settings.app_name}

    return app


app = create_app()
