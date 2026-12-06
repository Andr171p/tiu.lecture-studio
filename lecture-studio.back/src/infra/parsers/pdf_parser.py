from pathlib import Path

from pypdf import PdfReader

from infra.parsers.types import BlockLocator, ParsedBlock


def parse_pdf(*, path: Path, document_id: str) -> list[ParsedBlock]:
    reader = PdfReader(str(path))
    blocks: list[ParsedBlock] = []
    for page_index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        for para_index, paragraph in enumerate(paragraphs):
            heading_level = 1 if len(paragraph) < 80 and paragraph.isupper() else None
            blocks.append(
                ParsedBlock(
                    locator=BlockLocator(
                        document_id=document_id,
                        kind="pdf_paragraph",
                        page=page_index,
                        paragraph_index=para_index,
                        heading_level=heading_level,
                    ),
                    text=paragraph,
                    structural={
                        "page": page_index,
                        "length": len(paragraph),
                        "heading_level": heading_level,
                    },
                )
            )
    return blocks
