from io import BytesIO
from pathlib import Path

from pptx import Presentation
from pptx.util import Pt

from authoring.presentation.spec import PresentationSpec


def export_pptx(spec: PresentationSpec) -> bytes:
    presentation = Presentation()
    for slide_spec in spec.slides:
        layout = presentation.slide_layouts[1]
        slide = presentation.slides.add_slide(layout)
        slide.shapes.title.text = slide_spec.title
        body = slide.placeholders[1]
        tf = body.text_frame
        tf.clear()
        for index, bullet in enumerate(slide_spec.bullets):
            paragraph = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
            paragraph.text = bullet
            paragraph.level = 0
            paragraph.font.size = Pt(24)
        if slide_spec.speaker_notes:
            notes = slide.notes_slide.notes_text_frame
            notes.text = slide_spec.speaker_notes
    buffer = BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


async def write_pptx(path: Path, spec: PresentationSpec) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(export_pptx(spec))
