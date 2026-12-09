"""Resolve LLM provider from settings.ai_provider."""
from __future__ import annotations

from app.ai.base import LLMProvider
from app.ai.mock_provider import MockProvider
from app.ai.openai_provider import OpenAIProvider
from app.core.config import settings


def get_provider() -> LLMProvider:
    name = (settings.ai_provider or "mock").lower()
    if name == "openai":
        return OpenAIProvider()
    return MockProvider()