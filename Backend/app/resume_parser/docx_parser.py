"""DOCX text, heading, table, and hyperlink extraction using python-docx."""

import io

from docx import Document

from app.resume_parser.pdf_parser import ExtractedDocument


def extract_docx(content: bytes) -> ExtractedDocument:
    """Extract structured paragraphs, headings, table cells, and hyperlinks from DOCX."""
    doc = Document(io.BytesIO(content))
    lines: list[str] = []
    heading_lines: list[str] = []
    links: list[str] = []

    for para in doc.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        lines.append(txt)
        style_name = (para.style.name or "").lower() if para.style else ""
        if "heading" in style_name or "title" in style_name:
            heading_lines.append(txt)

    has_tables = len(doc.tables) > 0
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                lines.append(" | ".join(dict.fromkeys(row_cells)))

    # Extract embedded external hyperlinks from relationship XML
    rels = getattr(doc.part, "rels", {})
    for rel in rels.values():
        if "hyperlink" in str(rel.reltype).lower():
            target = getattr(rel, "_target", None)
            if isinstance(target, str) and target.strip().startswith(("http://", "https://", "mailto:")):
                links.append(target.strip())

    full_text = "\n".join(lines).strip()
    words = full_text.split()
    layout_notes: list[str] = []
    if has_tables:
        layout_notes.append(
            "Document uses table blocks. Content was extracted cleanly; confirm reading order matches intent."
        )
    is_scanned = len(words) < 15

    return ExtractedDocument(
        text=full_text,
        page_count=max(1, round(len(words) / 450)),
        links=list(dict.fromkeys(links)),
        word_count=len(words),
        is_scanned_suspect=is_scanned,
        layout_notes=layout_notes,
        has_tables=has_tables,
        estimated_columns=1,
        heading_lines=list(dict.fromkeys(heading_lines)),
    )
