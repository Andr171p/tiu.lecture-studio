from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

from infra.parsers.types import BlockLocator, ParsedBlock


def _heading_level(paragraph: Paragraph) -> int | None:
    style_name = (paragraph.style.name or "").lower() if paragraph.style else ""
    if style_name.startswith("heading"):
        suffix = style_name.replace("heading", "").strip()
        if suffix.isdigit():
            return int(suffix)
        return 1
    return None


def parse_docx(*, path: Path, document_id: str) -> list[ParsedBlock]:
    document = Document(str(path))
    blocks: list[ParsedBlock] = []
    for index, paragraph in enumerate(document.paragraphs):
        text = paragraph.text.strip()
        if not text:
            continue
        heading_level = _heading_level(paragraph)
        blocks.append(
            ParsedBlock(
                locator=BlockLocator(
                    document_id=document_id,
                    kind="docx_paragraph",
                    paragraph_index=index,
                    heading_level=heading_level,
                ),
                text=text,
                structural={
                    "paragraph_index": index,
                    "heading_level": heading_level,
                    "length": len(text),
                },
            )
        )
    return blocks
