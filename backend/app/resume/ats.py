"""Heuristic ATS checks (pure helpers + optional subprocess extraction)."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from app.resume.render import DISCLAIMER_ATS

HEADING_TOKENS = ("experience", "education", "skills", "projects")
SCORE_TYPE_ATS = "ats_compatibility"


def tokenize_job_keywords(job_text: str | None) -> list[str]:
    if not job_text:
        return []
    tokens: list[str] = []
    seen: set[str] = set()
    for raw in re.findall(r"[A-Za-z0-9][A-Za-z0-9+.#-]*", job_text):
        if len(raw) < 3:
            continue
        key = raw.lower()
        if key not in seen:
            seen.add(key)
            tokens.append(key)
    return tokens


def check_nonempty_text(text: str | None) -> bool:
    return bool(text and text.strip())


def check_email_present(text: str | None, email: str | None) -> bool:
    if not text or not email:
        return False
    return email.lower() in text.lower()


def check_section_headings(text: str | None) -> bool:
    if not text:
        return False
    lowered = text.lower()
    return any(h in lowered for h in HEADING_TOKENS)


def page_count_from_text(text: str | None) -> int | None:
    if text is None:
        return None
    return max(1, text.count("\f") + 1)


def page_count_pdfinfo(pdf_path: Path) -> int | None:
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        return None
    try:
        proc = subprocess.run(
            [pdfinfo, str(pdf_path)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        for line in proc.stdout.splitlines():
            if line.lower().startswith("pages:"):
                return int(line.split(":", 1)[1].strip())
    except (OSError, ValueError):
        return None
    return None


def keyword_hit_ratio(text: str | None, job_text: str | None) -> tuple[float, list[str], list[str]]:
    keywords = tokenize_job_keywords(job_text)
    if not text or not keywords:
        return 0.0, keywords, []
    lowered = text.lower()
    hits = [kw for kw in keywords if kw in lowered]
    ratio = len(hits) / len(keywords) if keywords else 0.0
    return ratio, keywords, hits


def evaluate_text_checks(
    extracted_text: str | None,
    *,
    email: str | None,
    job_text: str | None,
) -> dict:
    ratio, _keywords, hits = keyword_hit_ratio(extracted_text, job_text)
    pages = page_count_from_text(extracted_text)
    checks = {
        "nonempty_text": check_nonempty_text(extracted_text),
        "email_present": check_email_present(extracted_text, email),
        "section_heading": check_section_headings(extracted_text),
        "reasonable_page_count": pages is not None and 1 <= pages <= 3,
        "keyword_coverage": ratio >= 0.15 if _keywords else True,
    }
    return {
        "checks": checks,
        "page_count": pages,
        "keyword_ratio": ratio,
        "keywords_matched": hits,
    }


def score_from_breakdown(breakdown: dict) -> int | None:
    checks = breakdown.get("checks") or {}
    if not checks:
        return None
    weights = {
        "nonempty_text": 25,
        "email_present": 20,
        "section_heading": 20,
        "reasonable_page_count": 15,
        "keyword_coverage": 20,
    }
    total = sum(weights.values())
    earned = sum(weights[k] for k, ok in checks.items() if ok and k in weights)
    return int(round(100 * earned / total))


def ats_compatibility_value(score: int | None) -> dict | None:
    if score is None:
        return None
    return {"value": score}


def report_without_pdf() -> dict:
    return {
        "ats_compatibility": None,
        "parseable": False,
        "warnings": [],
        "suggested_note": "Generate and render an approved resume PDF before running ATS checks.",
        "disclaimer": DISCLAIMER_ATS,
    }


def find_pdftotext() -> str | None:
    return shutil.which("pdftotext")


def run_pdftotext(pdf_path: Path) -> str | None:
    binary = find_pdftotext()
    if not binary:
        return None
    try:
        proc = subprocess.run(
            [binary, "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if proc.returncode != 0:
            return None
        return proc.stdout
    except OSError:
        return None


def build_ats_report(
    *,
    has_pdf: bool,
    extracted_text: str | None,
    email: str | None,
    job_text: str | None,
    warnings: list[str] | None = None,
) -> dict:
    warnings = list(warnings or [])
    if not has_pdf:
        out = report_without_pdf()
        return out

    if extracted_text is None and "pdftotext not installed" not in warnings:
        if not find_pdftotext():
            warnings.append("pdftotext not installed")

    if extracted_text is None:
        out = report_without_pdf()
        out["warnings"] = warnings
        out["suggested_note"] = "Install pdftotext (poppler) to extract PDF text for ATS checks."
        out["parseable"] = False
        return out

    breakdown = evaluate_text_checks(extracted_text, email=email, job_text=job_text)
    score = score_from_breakdown(breakdown)
    return {
        "ats_compatibility": {"value": score, "breakdown": breakdown},
        "parseable": bool(extracted_text.strip()),
        "warnings": warnings,
        "suggested_note": None,
        "disclaimer": DISCLAIMER_ATS,
    }


def score_for_storage(report: dict) -> int | None:
    block = report.get("ats_compatibility")
    if not block:
        return None
    return block.get("value")