from app.resume.escape import escape
from app.resume.render import CLASSIC_JINJA_PATH, build_render_context, render_tex


def test_escape_backslash_input_not_executable():
    out = escape("\\input{/etc/passwd}")
    assert "\\input" not in out
    assert r"\textbackslash{}" in out


def test_escape_ampersand():
    assert escape("Q & A") == r"Q \& A"


def test_render_tex_neutralizes_input_and_ampersand():
    ctx = build_render_context(
        full_name="\\input{/etc/passwd}",
        headline="A & B",
        summary=None,
        contact_parts=["c@example.com"],
        sections=[("Experience", ["Built \\input{foo} & bar"])],
    )
    tex = render_tex(CLASSIC_JINJA_PATH, ctx)
    assert "\\input" not in tex
    assert tex.replace(r"\&", "").count("&") == 0