"""Router agent — classifies user intent for downstream agents."""

from app.services.llm import classify_intent

__all__ = ["classify_intent"]
