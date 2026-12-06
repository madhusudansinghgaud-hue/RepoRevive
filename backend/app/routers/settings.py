import shutil
from typing import Dict, Any
from fastapi import APIRouter, Depends
from app.config import settings
from app.schemas import SettingsUpdate
from app.auth import get_current_user
from app.models import User
from app.ai.embeddings import get_embedding_model

router = APIRouter(prefix="/settings", tags=["Settings"])

@router.get("")
async def get_system_settings(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    embedder = get_embedding_model()
    return {
        "ai_provider_active": "openai" if settings.OPENAI_API_KEY else ("gemini" if settings.GEMINI_API_KEY else "deterministic_offline"),
        "openai_configured": bool(settings.OPENAI_API_KEY),
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "ollama_url": settings.OLLAMA_URL,
        "embedding_model": embedder.model_name,
        "embedding_dimension": embedder.dimension,
        "github_token_configured": bool(settings.GITHUB_TOKEN),
        "docker_available": bool(shutil.which("docker")),
        "environment": settings.ENVIRONMENT,
        "version": settings.VERSION
    }

@router.post("")
async def update_settings(
    body: SettingsUpdate,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    if body.openai_api_key is not None:
        settings.OPENAI_API_KEY = body.openai_api_key or None
    if body.gemini_api_key is not None:
        settings.GEMINI_API_KEY = body.gemini_api_key or None
    if body.ollama_url is not None:
        settings.OLLAMA_URL = body.ollama_url
    if body.embedding_model is not None:
        settings.EMBEDDING_MODEL = body.embedding_model
    return {"message": "Settings updated successfully."}
