"""LaTeX text-mode escaping for user-controlled resume strings."""

_CHAR_MAP: dict[str, str] = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
}


def escape(value: str | None) -> str:
    """Escape user text for LaTeX; newlines become spaces."""
    if not value:
        return ""
    text = value.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    return "".join(_CHAR_MAP.get(ch, ch) for ch in text)