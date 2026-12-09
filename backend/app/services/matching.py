"""Token overlap matching against verified evidence only."""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass


_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


@dataclass
class EvidenceItem:
    evidence_type: str
    evidence_id: uuid.UUID
    label: str
    text: str
    skill_tech_tokens: set[str]


@dataclass
class MatchResult:
    match_category: str
    match_score: float
    explanation: str
    missing: bool
    evidence_hits: list[tuple[EvidenceItem, float]]


def _overlap_ratio(req_tokens: set[str], ev_tokens: set[str]) -> float:
    if not req_tokens:
        return 0.0
    inter = req_tokens & ev_tokens
    return len(inter) / len(req_tokens)


def _shared_long_token(req_tokens: set[str], ev_tokens: set[str]) -> bool:
    for t in req_tokens & ev_tokens:
        if len(t) >= 4:
            return True
    return False


def _skill_tech_direct(req_text: str, tokens: set[str]) -> bool:
    lower = req_text.lower()
    for t in tokens:
        if len(t) >= 2 and t in lower:
            return True
    return False


def classify_pair(
    requirement_text: str,
    req_tokens: set[str],
    evidence: EvidenceItem,
) -> tuple[str, float]:
    ev_tokens = tokenize(evidence.text) | evidence.skill_tech_tokens
    ratio = _overlap_ratio(req_tokens, ev_tokens)
    if _skill_tech_direct(requirement_text, evidence.skill_tech_tokens) or ratio >= 0.5:
        return "direct", ratio
    if ratio >= 0.25:
        return "transferable", ratio
    if _shared_long_token(req_tokens, ev_tokens):
        return "partial", ratio
    return "none", ratio


def match_requirement(requirement_text: str, evidences: list[EvidenceItem]) -> MatchResult:
    req_tokens = tokenize(requirement_text)
    if not evidences:
        return MatchResult(
            match_category="none",
            match_score=0.0,
            explanation="No verified evidence supports this requirement.",
            missing=True,
            evidence_hits=[],
        )

    hits: list[tuple[EvidenceItem, float, str]] = []
    for ev in evidences:
        cat, score = classify_pair(requirement_text, req_tokens, ev)
        if cat != "none":
            hits.append((ev, score, cat))

    if not hits:
        return MatchResult(
            match_category="none",
            match_score=0.0,
            explanation="No verified evidence supports this requirement.",
            missing=True,
            evidence_hits=[],
        )

    cat_rank = {"direct": 3, "transferable": 2, "partial": 1}
    hits.sort(key=lambda h: (cat_rank[h[2]], h[1]), reverse=True)
    best_cat = hits[0][2]
    best_score = max(h[1] for h in hits if h[2] == best_cat)
    mapped = [(h[0], h[1]) for h in hits if h[2] != "none"]

    primary = hits[0][0]
    explanation = f"Supported by verified {primary.evidence_type.replace('_', ' ')}: {primary.label}."
    return MatchResult(
        match_category=best_cat,
        match_score=round(best_score, 4),
        explanation=explanation,
        missing=False,
        evidence_hits=mapped,
    )