import os
import json
import httpx
from abc import ABC, abstractmethod
from typing import Optional
from app.config import settings

class BaseLLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        pass

class OpenAIProvider(BaseLLMProvider):
    name = "openai"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model or settings.OPENAI_MODEL

    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self.api_key)
        response = await client.chat.completions.create(
            model=self.model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        )
        return response.choices[0].message.content or ""

class GeminiProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL

    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
        # Direct REST call using httpx for clean async execution without blocking
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"System Instructions: {system_prompt}\n\nUser Request: {user_prompt}"}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": temperature
            }
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                raise ValueError("Gemini returned no candidates. Check the model name and API key.")
            candidate = candidates[0]
            finish_reason = candidate.get("finishReason")
            if finish_reason == "MAX_TOKENS":
                raise ValueError(
                    "Gemini stopped before completing the file (MAX_TOKENS). "
                    "Retry the enhancement or choose a smaller target file."
                )
            # Gemini can split a response across several parts; concatenate them
            # instead of silently returning only the first fragment.
            parts = candidate.get("content", {}).get("parts", [])
            text = "".join(
                part.get("text", "")
                for part in parts
                if not part.get("thought")
            )
            if not text.strip():
                raise ValueError(
                    f"Gemini returned no usable text (finishReason={finish_reason}). "
                    "The request may have been blocked or the model may be unavailable."
                )
            return text

class OllamaProvider(BaseLLMProvider):
    name = "ollama"

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = (base_url or settings.OLLAMA_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL

    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        url = f"{self.base_url}/api/generate"
        prompt = f"System: {system_prompt}\n\nUser: {user_prompt}"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature}
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json().get("response", "")

class DeterministicProvider(BaseLLMProvider):
    name = "deterministic_offline"

    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        # Returns a structured message when no LLM API is available
        return (
            "# RepoRevive Offline Enhancement Note\n"
            "# No external LLM API key configured. Provide manual replacement code in proposal editor."
        )

def get_provider(provider_name: Optional[str] = None) -> BaseLLMProvider:
    name = (provider_name or os.getenv("AI_PROVIDER", "")).lower()
    if name == "openai" or (not name and settings.OPENAI_API_KEY):
        return OpenAIProvider()
    elif name == "gemini" or (not name and settings.GEMINI_API_KEY):
        return GeminiProvider()
    elif name == "ollama":
        return OllamaProvider()
    return DeterministicProvider()
