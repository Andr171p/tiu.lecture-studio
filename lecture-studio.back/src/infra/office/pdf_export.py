"""Export a readable PDF handout from PresentationSpec (listener copy)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from fpdf import FPDF

from authoring.presentation.spec import PresentationSpec

_FONT_CANDIDATES = (
    Path(__file__).resolve().parents[3] / "resources" / "fonts" / "DejaVuSans.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("C:/Windows/Fonts/segoeui.ttf"),
)


def _resolve_unicode_font() -> Path | None:
    for candidate in _FONT_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


class _HandoutPdf(FPDF):
    def footer(self) -> None:
        self.set_y(-15)
        self.set_font(self._body_font, size=10)
        self.cell(0, 10, f"{self.page_no()}", align="C")

    def __init__(self, *, body_font: str) -> None:
        super().__init__(orientation="L", format="A4")
        self._body_font = body_font


def export_pdf(spec: PresentationSpec) -> bytes:
    font_path = _resolve_unicode_font()
    if font_path is None:
        msg = "Unicode TTF font not found for PDF export (place DejaVuSans.ttf in resources/fonts)"
        raise RuntimeError(msg)

    pdf = _HandoutPdf(body_font="Handout")
    pdf.add_font("Handout", fname=str(font_path))
    pdf.set_auto_page_break(auto=True, margin=15)
    for index, slide in enumerate(spec.slides, start=1):
        pdf.add_page()
        pdf.set_font("Handout", size=22)
        pdf.multi_cell(0, 12, slide.title or f"Слайд {index}")
        pdf.ln(4)
        pdf.set_font("Handout", size=14)
        for bullet in slide.bullets:
            pdf.multi_cell(0, 8, f"- {bullet}")
            pdf.ln(1)
        if slide.speaker_notes:
            pdf.ln(4)
            pdf.set_font("Handout", size=11)
            pdf.multi_cell(0, 6, slide.speaker_notes)
    buffer = BytesIO()
    pdf.output(buffer)
    return buffer.getvalue()
