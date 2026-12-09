"""Jinja2 LaTeX rendering and pdflatex compilation (no FastAPI imports)."""

from __future__ import annotations

import shutil
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.resume.escape import escape

CLASSIC_SLUG = "classic"
CLASSIC_JINJA_PATH = "backend/app/resume/templates/classic.tex.j2"
DISCLAIMER_ATS = "Heuristic checks only; not a guarantee of ATS acceptance."


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def resolve_jinja_path(jinja_path: str) -> Path:
    path = Path(jinja_path)
    if path.is_absolute():
        return path
    return project_root() / jinja_path


def bullets_itemize(escaped_bullets: list[str]) -> str:
    if not escaped_bullets:
        return ""
    lines = [r"\begin{itemize}[leftmargin=*]"]
    for item in escaped_bullets:
        lines.append(rf"\item {item}")
    lines.append(r"\end{itemize}")
    return "\n".join(lines)


def build_render_context(
    *,
    full_name: str,
    headline: str | None,
    summary: str | None,
    contact_parts: list[str],
    sections: list[tuple[str, list[str]]],
) -> dict:
    """All user strings in the returned dict are LaTeX-escaped."""
    section_rows = []
    for title, bullets in sections:
        esc_title = escape(title)
        section_rows.append(
            {
                # LaTeX command built server-side; title is already escaped.
                "heading_line": rf"\section*{{{esc_title}}}",
                "body": bullets_itemize([escape(b) for b in bullets]),
            }
        )
    contact_line = (
        " \\textbar{} ".join(escape(part) for part in contact_parts) if contact_parts else ""
    )
    return {
        "name": escape(full_name),
        "headline": escape(headline) if headline else "",
        "summary": escape(summary) if summary else "",
        "contact_line": contact_line,
        "sections": section_rows,
    }


def render_tex(jinja_path: str, context: dict) -> str:
    """Render template; context values must already be escaped where user-controlled."""
    template_file = resolve_jinja_path(jinja_path)
    if not template_file.is_file():
        raise FileNotFoundError(f"Template not found: {template_file}")
    try:
        from jinja2 import Environment, FileSystemLoader, select_autoescape
    except ImportError as exc:
        raise RuntimeError("jinja2 is required for LaTeX rendering") from exc

    env = Environment(
        loader=FileSystemLoader(str(template_file.parent)),
        autoescape=select_autoescape(default=False),
    )
    template = env.get_template(template_file.name)
    return template.render(**context)


def find_binary(name: str) -> str | None:
    return shutil.which(name)


@dataclass
class CompileResult:
    pdf_path: Path
    log: str


def compile_pdflatex(tex_path: Path, dest_pdf_path: Path) -> CompileResult:
    """Run pdflatex in a temp dir outside the repo; raises if binary missing or compile fails."""
    pdflatex = find_binary("pdflatex")
    if not pdflatex:
        raise FileNotFoundError("pdflatex")

    import tempfile

    tex_path = tex_path.resolve()
    with tempfile.TemporaryDirectory(prefix="resume_pdflatex_") as tmp:
        work = Path(tmp)
        local_tex = work / tex_path.name
        local_tex.write_text(tex_path.read_text(encoding="utf-8"), encoding="utf-8")

        cmd = [
            pdflatex,
            "-no-shell-escape",
            "-interaction=nonstopmode",
            "-output-directory",
            str(work),
            local_tex.name,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(work), timeout=120)
        log = (proc.stdout or "") + (proc.stderr or "")
        pdf_name = Path(tex_path.name).with_suffix(".pdf").name
        built_pdf = work / pdf_name
        if proc.returncode != 0 or not built_pdf.is_file():
            raise RuntimeError(f"pdflatex failed (exit {proc.returncode})")
        dest_pdf_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(built_pdf, dest_pdf_path)
        return CompileResult(pdf_path=dest_pdf_path, log=log)


def user_storage_dir(storage_root: str, user_id: uuid.UUID) -> Path:
    root = Path(storage_root)
    return root / str(user_id)