"""Markdown lecture script with slide numbers, notes, spoken text, and optional timing."""

from __future__ import annotations

from authoring.presentation.spec import PresentationSpec


def export_script_markdown(spec: PresentationSpec, *, title: str | None = None) -> str:
    heading = title or "Сценарий лекции"
    lines = [f"# {heading}", ""]
    for index, slide in enumerate(spec.slides, start=1):
        lines.append(f"## Слайд {index}. {slide.title}")
        lines.append("")
        if slide.bullets:
            lines.append("### Тезисы")
            lines.extend(f"- {bullet}" for bullet in slide.bullets)
            lines.append("")
        if slide.speaker_notes:
            lines.append("### Заметки лектора")
            lines.append(slide.speaker_notes)
            lines.append("")
        if slide.spoken_text:
            lines.append("### Текст озвучки")
            lines.append(slide.spoken_text)
            lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
