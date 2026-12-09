from app.resume.ats import (
    build_ats_report,
    check_email_present,
    check_nonempty_text,
    check_section_headings,
    evaluate_text_checks,
    score_from_breakdown,
)


def test_empty_extraction_fails_text_check():
    assert check_nonempty_text("") is False
    assert check_nonempty_text(None) is False


def test_sample_text_passes_email_and_heading():
    text = "Jane Doe\njane@example.com\nExperience\nLed teams."
    assert check_email_present(text, "jane@example.com") is True
    assert check_section_headings(text) is True


def test_missing_pdf_report_has_no_score():
    report = build_ats_report(has_pdf=False, extracted_text=None, email="a@b.com", job_text="python")
    assert report["ats_compatibility"] is None
    assert report["parseable"] is False


def test_evaluate_text_checks_scoring():
    text = "Contact: bob@example.com\nExperience\nSkills: Python, SQL"
    breakdown = evaluate_text_checks(text, email="bob@example.com", job_text="Python developer needed")
    score = score_from_breakdown(breakdown)
    assert breakdown["checks"]["nonempty_text"] is True
    assert breakdown["checks"]["email_present"] is True
    assert breakdown["checks"]["section_heading"] is True
    assert score is not None
    assert score > 0