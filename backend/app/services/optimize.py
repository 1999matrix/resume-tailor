"""Resume bullet validation guards — pure functions."""
from __future__ import annotations

import re
import uuid

_DIGIT_RE = re.compile(r"\d+")
_WORD_RE = re.compile(r"[a-z][a-z0-9_-]*", re.IGNORECASE)


def digit_sequences(text: str) -> set[str]:
    return set(_DIGIT_RE.findall(text))


def has_new_numbers(content: str, source_content: str) -> bool:
    new_nums = digit_sequences(content) - digit_sequences(source_content)
    return bool(new_nums)


def filter_keywords(keywords: list[str], source_content: str, technologies: list[str]) -> tuple[list[str], list[str]]:
    """Return (allowed, rejected) keyword tokens."""
    pool = (source_content + " " + " ".join(technologies)).lower()
    pool_tokens = set(_WORD_RE.findall(pool))
    allowed: list[str] = []
    rejected: list[str] = []
    for kw in keywords:
        k = kw.strip().lower()
        if not k:
            continue
        if k in pool or k in pool_tokens:
            allowed.append(kw.strip())
        else:
            rejected.append(kw.strip())
    return allowed, rejected


def validate_keywords_fail(keywords: list[str], source_content: str, technologies: list[str]) -> bool:
    """True if any keyword is not allowed (validation should fail)."""
    _, rejected = filter_keywords(keywords, source_content, technologies)
    return len(rejected) > 0


def assert_evidence_ids_allowed(evidence_ids: list[uuid.UUID], allowed: set[uuid.UUID]) -> None:
    for eid in evidence_ids:
        if eid not in allowed:
            raise ValueError("EVIDENCE_NOT_ALLOWED")


def compute_validation_status(content: str, source_content: str, keywords: list[str], technologies: list[str]) -> str:
    if has_new_numbers(content, source_content):
        return "failed"
    if validate_keywords_fail(keywords, source_content, technologies):
        return "failed"
    return "passed"


def pick_keywords_from_text(requirement_terms: set[str], source_content: str, technologies: list[str]) -> list[str]:
    pool, _ = filter_keywords(list(requirement_terms), source_content, technologies)
    return pool