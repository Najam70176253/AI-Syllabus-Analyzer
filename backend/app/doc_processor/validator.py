"""Upload validation for PDF and DOCX syllabi."""

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from app.utils.errors import DocumentValidationError

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


@dataclass
class ValidatedUpload:
    """Metadata for a validated uploaded file."""

    filename: str
    file_type: str
    size_bytes: int
    content: bytes


def validate_uploaded_file(
    filename: str | None,
    content: bytes,
    max_upload_bytes: int,
) -> ValidatedUpload:
    """Validate extension, size, magic bytes, corruption, and password protection."""
    safe_name = Path(filename or "syllabus").name.strip()
    if not safe_name:
        raise DocumentValidationError("Invalid filename.")

    ext = Path(safe_name).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported file format '{ext or 'unknown'}'. Please upload a PDF (.pdf) or Word (.docx) file."
        )

    if not content or len(content) == 0:
        raise DocumentValidationError("The uploaded file is empty (0 bytes).")

    if len(content) > max_upload_bytes:
        max_mb = max_upload_bytes // (1024 * 1024)
        raise DocumentValidationError(
            f"File exceeds the maximum allowed size of {max_mb} MB."
        )

    if ext == ".pdf":
        _validate_pdf_bytes(content)
        file_type = "pdf"
    else:
        _validate_docx_bytes(content)
        file_type = "docx"

    return ValidatedUpload(
        filename=safe_name,
        file_type=file_type,
        size_bytes=len(content),
        content=content,
    )


def _validate_pdf_bytes(content: bytes) -> None:
    """Verify PDF header, structural integrity, and absence of password lock."""
    if b"%PDF-" not in content[:1024]:
        raise DocumentValidationError(
            "The uploaded file does not appear to be a valid PDF document."
        )

    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            # Owner-only permission locks decrypt with empty string; user passwords return 0
            if reader.decrypt("") == 0:
                raise DocumentValidationError(
                    "This PDF is password-protected. Please remove the password and upload it again."
                )
        if len(reader.pages) == 0:
            raise DocumentValidationError("The uploaded PDF contains zero pages.")
    except DocumentValidationError:
        raise
    except Exception as exc:
        raise DocumentValidationError(
            "The uploaded PDF file appears to be corrupted or unreadable."
        ) from exc


def _validate_docx_bytes(content: bytes) -> None:
    """Verify DOCX ZIP container and required Word document XML."""
    if not content.startswith(b"PK\x03\x04"):
        raise DocumentValidationError(
            "The uploaded .docx file is corrupted or is not a valid Word document."
        )

    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = set(zf.namelist())
            if "word/document.xml" not in names:
                raise DocumentValidationError(
                    "The uploaded .docx file is missing document content (word/document.xml)."
                )
    except zipfile.BadZipFile as exc:
        raise DocumentValidationError(
            "The uploaded .docx file is corrupted and cannot be opened."
        ) from exc
