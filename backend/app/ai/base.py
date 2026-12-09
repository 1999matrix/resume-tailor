"""LLM provider protocol; v1 mock default via registry."""
from __future__ import annotations

import uuid
from typing import Any, Protocol, runtime_checkable

from sqlalchemy.orm import Session

from app.models.entities import LlmUsageLog


PROMPT_VERSION = "v1"


@runtime_checkable
class LLMProvider(Protocol):
    name: str

    def bind(self, db: Session, user_id: uuid.UUID) -> LLMProvider: ...

    def complete_text(self, operation: str, prompt: str, *, model: str | None = None) -> str: ...

    def structured(self, operation: str, prompt: str, *, schema_hint: str | None = None) -> dict[str, Any]: ...

    def embed(self, operation: str, text: str) -> list[float] | None: ...


def log_llm_usage(
    db: Session,
    user_id: uuid.UUID,
    *,
    provider: str,
    operation: str,
    model: str | None = None,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    total_tokens: int | None = None,
    cost_usd: float | None = None,
    latency_ms: int | None = None,
    optimization_run_id: uuid.UUID | None = None,
) -> None:
    # intent: every provider call records usage for /usage/llm
    row = LlmUsageLog(
        user_id=user_id,
        provider=provider,
        operation=operation,
        model=model,
        prompt_version=PROMPT_VERSION,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        optimization_run_id=optimization_run_id,
    )
    db.add(row)