"""Unified PDF and DOCX syllabus text extraction with automatic OCR fallback."""

import io
from dataclasses import dataclass, field
from typing import List

import docx
import pdfplumber
import pypdfium2 as pdfium

from app.config import get_settings
from app.doc_processor.ocr import ocr_image_bytes
from app.doc_processor.validator import validate_uploaded_file
from app.utils.errors import DocumentExtractionError
from app.utils.text_utils import (
    clean_extracted_text,
    detect_script_and_language,
    is_garbled_text,
)


@dataclass
class ExtractedDocument:
    """Extracted and normalized syllabus document output."""

    filename: str
    file_type: str
    size_bytes: int
    page_count: int
    raw_text: str
    detected_language: str
    extraction_method: str  # "native" | "ocr" | "mixed"
    warnings: List[str] = field(default_factory=list)


def extract_document(
    filename: str | None,
    content: bytes,
    max_upload_bytes: int | None = None,
    ocr_dpi: int | None = None,
    openrouter_api_key: str | None = None,
) -> ExtractedDocument:
    """Validate and extract readable English/Urdu text from PDF or DOCX bytes."""
    settings = get_settings()
    limit = max_upload_bytes if max_upload_bytes is not None else settings.max_upload_bytes
    dpi = ocr_dpi if ocr_dpi is not None else settings.ocr_dpi

    validated = validate_uploaded_file(filename, content, limit)

    if validated.file_type == "docx":
        raw_text, page_count = _extract_docx(validated.content)
        extraction_method = "native"
        warnings: list[str] = []
    else:
        raw_text, page_count, extraction_method, warnings = _extract_pdf(
            validated.content, dpi=dpi, openrouter_api_key=openrouter_api_key
        )

    cleaned = clean_extracted_text(raw_text)
    if len(cleaned) < 15 or is_garbled_text(cleaned):
        raise DocumentExtractionError(
            "No readable syllabus text could be extracted from this document. "
            "If it is a scanned document, ensure OCR is enabled and the scan is legible."
        )

    detected_lang = detect_script_and_language(cleaned)
    return ExtractedDocument(
        filename=validated.filename,
        file_type=validated.file_type,
        size_bytes=validated.size_bytes,
        page_count=page_count,
        raw_text=cleaned,
        detected_language=detected_lang,
        extraction_method=extraction_method,
        warnings=warnings,
    )


def _extract_docx(content: bytes) -> tuple[str, int]:
    """Extract paragraphs and table rows from a DOCX document."""
    try:
        document = docx.Document(io.BytesIO(content))
    except Exception as exc:
        raise DocumentExtractionError(
            "Failed to read the Word (.docx) file. It may be corrupted."
        ) from exc

    parts: list[str] = []
    for para in document.paragraphs:
        txt = para.text.strip()
        if txt:
            parts.append(txt)

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            deduped: list[str] = []
            for cell_txt in cells:
                if not deduped or deduped[-1] != cell_txt:
                    deduped.append(cell_txt)
            if deduped:
                parts.append(" | ".join(deduped))

    combined = "\n".join(parts).strip()
    if not combined:
        raise DocumentExtractionError("The uploaded Word (.docx) document contains no text.")

    approx_pages = max(1, len(combined) // 2500)
    return combined, approx_pages


def _extract_pdf(
    content: bytes, dpi: int = 200, openrouter_api_key: str | None = None
) -> tuple[str, int, str, list[str]]:
    """Extract text per PDF page via pdfplumber, falling back to OCR on scanned/garbled pages."""
    page_texts: list[str] = []
    native_pages = 0
    ocr_pages = 0
    warnings: list[str] = []
    pdf_render = None

    try:
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            total_pages = len(pdf.pages)
            scale = dpi / 72.0

            for idx, page in enumerate(pdf.pages):
                raw_page_text = page.extract_text() or ""
                text = clean_extracted_text(raw_page_text)

                if len(text) >= 30 and not is_garbled_text(text):
                    # Also extract tables if present and not already reflected
                    tables = page.extract_tables() or []
                    table_lines: list[str] = []
                    for tbl in tables:
                        for row in tbl:
                            cells = [c.strip() for c in row if c and c.strip()]
                            if cells:
                                row_line = " | ".join(cells)
                                if row_line not in text:
                                    table_lines.append(row_line)
                    if table_lines:
                        text = f"{text}\n" + "\n".join(table_lines)
                    page_texts.append(text)
                    native_pages += 1
                    continue

                # Scanned or broken-font page: render PNG via pdfium and run OCR
                if pdf_render is None:
                    pdf_render = pdfium.PdfDocument(content)
                bitmap = pdf_render[idx].render(scale=scale)
                pil_img = bitmap.to_pil()
                img_buf = io.BytesIO()
                pil_img.save(img_buf, format="PNG")

                ocr_res = ocr_image_bytes(img_buf.getvalue(), api_key=openrouter_api_key)
                if ocr_res.warning and ocr_res.warning not in warnings:
                    warnings.append(ocr_res.warning)
                if ocr_res.text:
                    page_texts.append(ocr_res.text)
                    ocr_pages += 1
    finally:
        if pdf_render is not None:
            pdf_render.close()

    combined = "\n\n".join(t for t in page_texts if t).strip()
    if ocr_pages > 0 and native_pages > 0:
        method = "mixed"
    elif ocr_pages > 0:
        method = "ocr"
    else:
        method = "native"

    return combined, total_pages, method, warnings
