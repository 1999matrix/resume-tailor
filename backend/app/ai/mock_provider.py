"""Deterministic mock LLM — no HTTP."""
from __future__ import annotations

import re
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.ai.base import PROMPT_VERSION, log_llm_usage

_INJECTION_RE = re.compile(r"ignore\s+(previous|instructions)", re.IGNORECASE)
_MAX_REQUIREMENTS = 12


def extract_requirements_from_jd(
    raw_text: str,
    skill_tokens: set[str],
) -> list[dict[str, str]]:
    """Split JD lines; skip injections; at most 12 requirements."""
    skill_lower = {s.lower() for s in skill_tokens if s}
    out: list[dict[str, str]] = []
    for line in raw_text.splitlines():
        text = line.strip()
        if not text:
            continue
        if _INJECTION_RE.search(text):
            continue
        if len(out) >= _MAX_REQUIREMENTS:
            break
        lower = text.lower()
        category = "responsibility"
        for tok in skill_lower:
            if tok and tok in lower:
                category = "skill"
                break
        importance = "must" if ("required" in lower or re.search(r"\bmust\b", lower)) else "should"
        out.append(
            {
                "requirement_text": text,
                "category": category,
                "importance": importance,
            }
        )
    return out


class MockProvider:
    name = "mock"

    def __init__(self) -> None:
        self._db: Session | None = None
        self._user_id: uuid.UUID | None = None

    def bind(self, db: Session, user_id: uuid.UUID) -> MockProvider:
        self._db = db
        self._user_id = user_id
        return self

    def _log(self, operation: str, total_tokens: int | None = None) -> None:
        if self._db is None or self._user_id is None:
            return
        log_llm_usage(
            self._db,
            self._user_id,
            provider=self.name,
            operation=operation,
            model="mock",
            total_tokens=total_tokens,
            cost_usd=None,
        )

    def complete_text(self, operation: str, prompt: str, *, model: str | None = None) -> str:
        self._log(operation, total_tokens=max(1, len(prompt) // 4))
        return prompt[:500] if prompt else ""

    def structured(self, operation: str, prompt: str, *, schema_hint: str | None = None) -> dict[str, Any]:
        self._log(operation, total_tokens=max(1, len(prompt) // 4))
        return {"ok": True, "prompt_version": PROMPT_VERSION}

    def embed(self, operation: str, text: str) -> list[float] | None:
        self._log(operation, total_tokens=max(1, len(text) // 4))
        return None