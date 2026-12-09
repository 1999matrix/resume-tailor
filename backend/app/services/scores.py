"""Pure heuristic score functions — no DB."""
from __future__ import annotations

from typing import Any

DISCLAIMER = "Heuristic scores only; not a vendor ATS score."

RM_CATEGORY_WEIGHT: dict[str, float] = {
    "direct": 1.0,
    "transferable": 0.6,
    "partial": 0.35,
    "none": 0.0,
}

IMPORTANCE_WEIGHT: dict[str, int] = {
    "must": 3,
    "should": 2,
    "nice": 1,
}


def _importance_w(importance: str) -> int:
    return IMPORTANCE_WEIGHT.get(importance, IMPORTANCE_WEIGHT["should"])


def support_for_category(category: str) -> float:
    if category in ("direct", "transferable"):
        return 1.0
    if category == "partial":
        return 0.5
    return 0.0


def compute_requirement_match(
    rows: list[tuple[str, str]],
) -> tuple[int, dict[str, Any]]:
    """rows: (importance, match_category)."""
    if not rows:
        return 0, {"requirements": 0}
    num = 0.0
    den = 0.0
    for importance, category in rows:
        w = _importance_w(importance)
        den += w
        num += RM_CATEGORY_WEIGHT.get(category, 0.0) * w
    value = round(100 * num / den) if den else 0
    return value, {"weighted_sum": num, "weight_total": den}


def compute_evidence_coverage(
    rows: list[tuple[str, str]],
) -> tuple[int, dict[str, Any]]:
    """rows: (importance, match_category) from verified-only matching."""
    if not rows:
        return 0, {"requirements": 0}
    num = 0.0
    den = 0.0
    for importance, category in rows:
        w = _importance_w(importance)
        den += w
        num += support_for_category(category) * w
    value = round(100 * num / den) if den else 0
    return value, {"weighted_sum": num, "weight_total": den}


def compute_ats_compatibility(pdf_storage_path: str | None) -> int | None:
    if not pdf_storage_path:
        return None
    return 0


def build_scores_payload(
    requirement_rows: list[tuple[str, str]],
    pdf_storage_path: str | None,
) -> dict[str, Any]:
    rm_val, rm_bd = compute_requirement_match(requirement_rows)
    ec_val, ec_bd = compute_evidence_coverage(requirement_rows)
    ats = compute_ats_compatibility(pdf_storage_path)
    return {
        "scores": {
            "requirement_match": {"value": rm_val, "breakdown": rm_bd},
            "evidence_coverage": {"value": ec_val, "breakdown": ec_bd},
            "ats_compatibility": {"value": ats, "breakdown": {}},
        },
        "disclaimer": DISCLAIMER,
    }