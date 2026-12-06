from pathlib import Path

from pptx import Presentation

from infra.parsers.types import BlockLocator, ParsedBlock


def parse_pptx(*, path: Path, document_id: str) -> list[ParsedBlock]:
    presentation = Presentation(str(path))
    blocks: list[ParsedBlock] = []
    for slide_index, slide in enumerate(presentation.slides, start=1):
        texts: list[str] = []
        for shape in slide.shapes:
            if not hasattr(shape, "text"):
                continue
            value = (shape.text or "").strip()
            if value:
                texts.append(value)
        if not texts:
            continue
        combined = "\n".join(texts)
        blocks.append(
            ParsedBlock(
                locator=BlockLocator(
                    document_id=document_id,
                    kind="pptx_slide",
                    slide=slide_index,
                ),
                text=combined,
                structural={
                    "slide": slide_index,
                    "shape_count": len(texts),
                    "length": len(combined),
                },
            )
        )
    return blocks
