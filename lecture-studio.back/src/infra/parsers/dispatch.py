from pathlib import Path

from infra.parsers.docx_parser import parse_docx
from infra.parsers.pdf_parser import parse_pdf
from infra.parsers.pptx_parser import parse_pptx
from infra.parsers.types import ParsedBlock


def parse_document(*, path: Path, document_id: str, content_type: str, filename: str) -> list[ParsedBlock]:
    lower = filename.lower()
    if content_type == "application/pdf" or lower.endswith(".pdf"):
        return parse_pdf(path=path, document_id=document_id)
    if (
        content_type
        in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
        )
        or lower.endswith(".docx")
    ):
        return parse_docx(path=path, document_id=document_id)
    if (
        content_type
        in (
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "application/vnd.ms-powerpoint",
        )
        or lower.endswith(".pptx")
    ):
        return parse_pptx(path=path, document_id=document_id)
    msg = f"Unsupported document type: {content_type}"
    raise ValueError(msg)
