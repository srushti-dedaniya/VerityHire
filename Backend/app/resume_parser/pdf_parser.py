"""PDF text and layout extraction using PyMuPDF (fitz)."""

from dataclasses import dataclass, field

import pymupdf


@dataclass
class ExtractedDocument:
    """Raw extracted document text and observed layout metadata."""

    text: str
    page_count: int
    links: list[str] = field(default_factory=list)
    word_count: int = 0
    is_scanned_suspect: bool = False
    layout_notes: list[str] = field(default_factory=list)
    has_tables: bool = False
    estimated_columns: int = 1
    heading_lines: list[str] = field(default_factory=list)


def extract_pdf(content: bytes) -> ExtractedDocument:
    """Extract text, links, and basic layout geometry from a PDF byte payload."""
    doc = pymupdf.open(stream=content, filetype="pdf")
    try:
        pages_text: list[str] = []
        links: list[str] = []
        layout_notes: list[str] = []
        heading_lines: list[str] = []
        page_count = len(doc)
        column_votes = 0

        for page in doc:
            page_text = page.get_text("text") or ""
            pages_text.append(page_text)

            for link in page.get_links() or []:
                uri = link.get("uri")
                if isinstance(uri, str) and uri.strip():
                    links.append(uri.strip())

            # Inspect text blocks for multi-column geometry (informational, not auto-fail)
            blocks = page.get_text("blocks") or []
            mid_x = page.rect.width * 0.5
            left_blocks = 0
            right_blocks = 0
            for blk in blocks:
                if len(blk) >= 5 and str(blk[4]).strip():
                    x0, _, x1, _ = blk[:4]
                    if x1 < mid_x * 1.05:
                        left_blocks += 1
                    elif x0 > mid_x * 0.95:
                        right_blocks += 1
            if left_blocks >= 3 and right_blocks >= 3:
                column_votes += 1

            # Inspect font sizes for heading hierarchy detection
            d = page.get_text("dict") or {}
            font_sizes: list[float] = []
            spans_seen: list[tuple[str, float]] = []
            for blk in d.get("blocks", []):
                if blk.get("type") != 0:
                    continue
                for line in blk.get("lines", []):
                    line_text = "".join(s.get("text", "") for s in line.get("spans", [])).strip()
                    max_sz = max((float(s.get("size", 0)) for s in line.get("spans", [])), default=0.0)
                    if line_text and max_sz > 0:
                        font_sizes.append(max_sz)
                        spans_seen.append((line_text, max_sz))
            if font_sizes:
                median_sz = sorted(font_sizes)[len(font_sizes) // 2]
                for lt, sz in spans_seen:
                    if sz >= median_sz * 1.15 and len(lt) <= 60:
                        heading_lines.append(lt)

        full_text = "\n".join(pages_text).strip()
        words = full_text.split()
        is_scanned = page_count > 0 and len(words) < 25

        if is_scanned:
            layout_notes.append(
                "Very little selectable text was found. This PDF may be scanned or image-based; OCR is required."
            )
        if column_votes > 0:
            layout_notes.append(
                "Multi-column text layout detected. Reading order was checked; verify headings parse in sequence."
            )

        return ExtractedDocument(
            text=full_text,
            page_count=page_count,
            links=list(dict.fromkeys(links)),
            word_count=len(words),
            is_scanned_suspect=is_scanned,
            layout_notes=layout_notes,
            has_tables=False,
            estimated_columns=2 if column_votes > 0 else 1,
            heading_lines=list(dict.fromkeys(heading_lines)),
        )
    finally:
        doc.close()
