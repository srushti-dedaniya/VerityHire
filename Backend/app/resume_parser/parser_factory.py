"""Parser factory selecting PDF or DOCX extraction cleanly."""

from app.resume_parser.docx_parser import extract_docx
from app.resume_parser.pdf_parser import ExtractedDocument, extract_pdf


class UnsupportedDocumentError(ValueError):
    """Raised when an unsupported document format reaches the parser factory."""


def parse_document(content: bytes, file_type: str) -> ExtractedDocument:
    """Dispatch document extraction based on validated file_type ('pdf' or 'docx')."""
    normalized = file_type.lower().strip(".")
    if normalized == "pdf":
        return extract_pdf(content)
    if normalized == "docx":
        return extract_docx(content)
    raise UnsupportedDocumentError(f"Unsupported file type: {file_type}")
