from app.services.scores import (
    build_scores_payload,
    compute_ats_compatibility,
    compute_evidence_coverage,
    compute_requirement_match,
    DISCLAIMER,
)


def test_requirement_match_direct_must_and_none_should():
    rows = [("must", "direct"), ("should", "none")]
    value, _ = compute_requirement_match(rows)
    assert value == 60


def test_evidence_coverage_single_partial():
    rows = [("should", "partial")]
    value, _ = compute_evidence_coverage(rows)
    assert value == 50


def test_evidence_coverage_not_100_with_second_none():
    rows = [("should", "partial"), ("should", "none")]
    value, _ = compute_evidence_coverage(rows)
    assert value != 100
    assert value == 25


def test_ats_none_without_pdf():
    assert compute_ats_compatibility(None) is None
    payload = build_scores_payload([("must", "direct")], None)
    assert payload["scores"]["ats_compatibility"]["value"] is None
    assert payload["disclaimer"] == DISCLAIMER