"""OpenAI provider — fails closed without API key."""
from __future__ import annotations

import json
import os
import time
import uuid
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.ai.base import log_llm_usage
from app.core.exceptions import AppHTTPException

_OPENAI_BASE = "https://api.openai.com/v1"


class OpenAIProvider:
    name = "openai"

    def __init__(self) -> None:
        self._db: Session | None = None
        self._user_id: uuid.UUID | None = None
        self._api_key = os.environ.get("OPENAI_API_KEY", "").strip()

    def bind(self, db: Session, user_id: uuid.UUID) -> OpenAIProvider:
        self._db = db
        self._user_id = user_id
        return self

    def _require_key(self) -> str:
        if not self._api_key:
            raise AppHTTPException(502, "LLM provider unavailable", "LLM_ERROR")
        return self._api_key

    def _log(
        self,
        operation: str,
        *,
        model: str | None,
        usage: dict | None,
        latency_ms: int,
        cost_usd: float | None = None,
    ) -> None:
        if self._db is None or self._user_id is None:
            return
        pt = usage.get("prompt_tokens") if usage else None
        ct = usage.get("completion_tokens") if usage else None
        tt = usage.get("total_tokens") if usage else None
        log_llm_usage(
            self._db,
            self._user_id,
            provider=self.name,
            operation=operation,
            model=model,
            prompt_tokens=pt,
            completion_tokens=ct,
            total_tokens=tt,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
        )

    def complete_text(self, operation: str, prompt: str, *, model: str | None = None) -> str:
        key = self._require_key()
        model = model or "gpt-4o-mini"
        t0 = time.perf_counter()
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                f"{_OPENAI_BASE}/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
        latency = int((time.perf_counter() - t0) * 1000)
        if resp.status_code >= 400:
            raise AppHTTPException(502, "LLM request failed", "LLM_ERROR")
        data = resp.json()
        self._log(operation, model=model, usage=data.get("usage"), latency_ms=latency, cost_usd=None)
        choices = data.get("choices") or []
        return (choices[0].get("message") or {}).get("content") or ""

    def structured(self, operation: str, prompt: str, *, schema_hint: str | None = None) -> dict[str, Any]:
        raw = self.complete_text(operation, prompt, model="gpt-4o-mini")
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AppHTTPException(502, "LLM returned invalid JSON", "LLM_ERROR") from exc

    def embed(self, operation: str, text: str) -> list[float] | None:
        key = self._require_key()
        t0 = time.perf_counter()
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                f"{_OPENAI_BASE}/embeddings",
                headers={"Authorization": f"Bearer {key}"},
                json={"model": "text-embedding-3-small", "input": text},
            )
        latency = int((time.perf_counter() - t0) * 1000)
        if resp.status_code >= 400:
            raise AppHTTPException(502, "LLM request failed", "LLM_ERROR")
        data = resp.json()
        self._log(operation, model="text-embedding-3-small", usage=data.get("usage"), latency_ms=latency)
        rows = data.get("data") or []
        if not rows:
            return None
        return rows[0].get("embedding")