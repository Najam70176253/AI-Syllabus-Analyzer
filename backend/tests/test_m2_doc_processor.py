"""Milestone 2 tests: validation, PDF/DOCX extraction, Urdu support, and OCR fallback."""

import io
from pathlib import Path
from unittest.mock import patch

import docx
import pytest
from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.doc_processor.extractor import extract_document
from app.doc_processor.ocr import OCRResult
from app.utils.errors import DocumentExtractionError, DocumentValidationError
from app.utils.text_utils import clean_extracted_text, detect_script_and_language


def _make_pdf_bytes(
    text_lines: list[str],
    encrypt_password: str | None = None,
    font_path: Path | None = None,
) -> bytes:
    """Create a real in-memory PDF with optional password protection."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    font_name = "Helvetica"
    if font_path and font_path.exists():
        pdfmetrics.registerFont(TTFont("CustomUni", str(font_path)))
        font_name = "CustomUni"
    c.setFont(font_name, 12)
    y = 740
    for line in text_lines:
        c.drawString(50, y, line)
        y -= 22
    c.showPage()
    c.save()
    raw = buf.getvalue()

    if not encrypt_password:
        return raw

    reader = PdfReader(io.BytesIO(raw))
    writer = PdfWriter()
    for p in reader.pages:
        writer.add_page(p)
    writer.encrypt(encrypt_password)
    enc_buf = io.BytesIO()
    writer.write(enc_buf)
    return enc_buf.getvalue()


def _make_scanned_pdf_bytes(label: str = "CS-101 Algorithms") -> bytes:
    """Create a PDF containing only a raster image (no embedded text layer)."""
    img = Image.new("RGB", (600, 200), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((40, 80), label, fill="black")
    img_path = io.BytesIO()
    img.save(img_path, format="PNG")
    img_path.seek(0)

    from reportlab.lib.utils import ImageReader

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(600, 200))
    c.drawImage(ImageReader(img_path), 0, 0, width=600, height=200)
    c.showPage()
    c.save()
    return buf.getvalue()


def _make_docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    """Create a real in-memory DOCX file."""
    document = docx.Document()
    for p in paragraphs:
        document.add_paragraph(p)
    if table_rows:
        table = document.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                table.cell(r_idx, c_idx).text = val
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def test_extract_english_pdf():
    pdf_bytes = _make_pdf_bytes([
        "Course Code: CS-301",
        "Course Title: Data Structures and Algorithms",
        "Chapter 1: Asymptotic Complexity and Recursion",
        "Chapter 2: Trees, Graphs, and Dynamic Programming",
    ])
    res = extract_document("cs301.pdf", pdf_bytes)
    assert res.file_type == "pdf"
    assert res.detected_language == "en"
    assert res.extraction_method == "native"
    assert "Data Structures and Algorithms" in res.raw_text


def test_extract_urdu_pdf_if_system_font_available():
    win_arial = Path(r"C:\Windows\Fonts\arial.ttf")
    if not win_arial.exists():
        pytest.skip("Arial TTF not found on host")
    pdf_bytes = _make_pdf_bytes(
        [
            "کورس: مصنوعی ذہانت اور ڈیٹا سائنس",
            "باب اول: سرچ الگورتھم اور منطقی استدلال",
            "باب دوم: مشین لرننگ اور نیورل نیٹ ورکس",
        ],
        font_path=win_arial,
    )
    res = extract_document("urdu_ai.pdf", pdf_bytes)
    assert res.file_type == "pdf"
    assert res.detected_language == "ur"
    assert res.extraction_method == "native"


def test_extract_urdu_and_mixed_docx():
    docx_bytes = _make_docx_bytes(
        paragraphs=[
            "کورس کا عنوان: مصنوعی ذہانت کا تعارف",
            "ہفتہ 1: سرچ الگورتھم اور ہیورسٹکس",
            "ہفتہ 2: مشین لرننگ کی بنیادی باتیں",
        ],
        table_rows=[
            ["Week", "Topic"],
            ["Week 3", "Neural Networks اور ڈیپ لرننگ"],
        ],
    )
    res = extract_document("ai_urdu_syllabus.docx", docx_bytes)
    assert res.file_type == "docx"
    assert res.detected_language in ("ur", "mixed")
    assert "مصنوعی ذہانت" in res.raw_text
    assert "Neural Networks" in res.raw_text


def test_extract_pure_urdu_docx():
    docx_bytes = _make_docx_bytes(
        paragraphs=[
            "کورس کوڈ: URDU-201",
            "مضمون: اردو ادب اور لسانیات",
            "باب اول: کلاسیکی شاعری اور غزل کا ارتقاء",
            "باب دوم: جدید نثر، افسانہ اور تنقید کے اصول",
            "حوالہ جات: تاریخ ادب اردو، ڈاکٹر جمیل جالبی",
        ]
    )
    res = extract_document("urdu_lit.docx", docx_bytes)
    assert res.detected_language == "ur"
    assert "اردو ادب اور لسانیات" in res.raw_text


def test_scanned_pdf_triggers_ocr_fallback():
    scanned_pdf = _make_scanned_pdf_bytes()
    mocked_ocr = OCRResult(
        text="Course Title: Operating Systems\nUnit 1: Process Scheduling and Deadlocks",
        engine="tesseract:eng+urd",
    )
    with patch("app.doc_processor.extractor.ocr_image_bytes", return_value=mocked_ocr) as m:
        res = extract_document("scanned_os.pdf", scanned_pdf)
    assert m.call_count == 1
    assert res.extraction_method == "ocr"
    assert "Process Scheduling" in res.raw_text


def test_validation_rejects_empty_unsupported_corrupt_encrypted_oversized():
    with pytest.raises(DocumentValidationError, match="empty"):
        extract_document("empty.pdf", b"")

    with pytest.raises(DocumentValidationError, match="Unsupported"):
        extract_document("notes.txt", b"hello world")

    with pytest.raises(DocumentValidationError, match="valid PDF|corrupted"):
        extract_document("bad.pdf", b"not a pdf at all")

    with pytest.raises(DocumentValidationError, match="corrupted"):
        extract_document("bad.docx", b"PK\x03\x04corrupted_zip")

    locked_pdf = _make_pdf_bytes(["Secret Syllabus"], encrypt_password="pass123")
    with pytest.raises(DocumentValidationError, match="password-protected"):
        extract_document("locked.pdf", locked_pdf)

    with pytest.raises(DocumentValidationError, match="maximum allowed size"):
        extract_document("huge.pdf", b"%PDF-1.4 " + b"x" * 2048, max_upload_bytes=1024)


def test_empty_docx_raises_extraction_error():
    empty_docx = _make_docx_bytes(paragraphs=["   "])
    with pytest.raises(DocumentExtractionError, match="no text"):
        extract_document("blank.docx", empty_docx)


def test_text_utils_language_and_cleaning():
    raw = "  کورس:\t\tڈیٹا بیس\u200cسسٹمز  \n\n\n\n  Chapter 1: SQL  "
    cleaned = clean_extracted_text(raw)
    assert "\u200c" in cleaned
    assert "\n\n\n" not in cleaned
    assert detect_script_and_language("Introduction to Software Engineering and Testing") == "en"
    assert detect_script_and_language("سافٹ ویئر انجینئرنگ کے بنیادی اصول اور طریقہ کار") == "ur"
    assert detect_script_and_language(
        "Course: Database Systems\nموضوع: ریلیشنل ڈیٹا بیس اور نارملائزیشن کے قواعد"
    ) == "mixed"


def test_openrouter_ocr_fallback_selected_when_tesseract_unavailable():
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from app.doc_processor.ocr import ocr_image_bytes

    fake_settings = SimpleNamespace(
        openrouter_api_key="test-openrouter-key-placeholder",
        openrouter_base_url="https://openrouter.ai/api/v1",
        openrouter_primary_model="openrouter/free",
        openrouter_fallback_model="nvidia/nemotron-3.5-super-vl:free",
        tesseract_cmd="",
    )
    mock_response = MagicMock(status_code=200)
    mock_response.json.return_value = {
        "choices": [
            {"message": {"content": "Course Title: Computer Networks\nUnit 1: TCP/IP Model"}}
        ]
    }

    with (
        patch("app.doc_processor.ocr.resolve_tesseract_binary", return_value=None),
        patch("app.doc_processor.ocr.get_settings", return_value=fake_settings),
        patch("app.doc_processor.ocr.httpx.post", return_value=mock_response) as post_fn,
    ):
        res = ocr_image_bytes(b"\x89PNG\r\n\x1a\nfake")

    post_fn.assert_called_once()
    assert post_fn.call_args.kwargs["json"]["model"] == "openrouter/free"
    assert res.engine == "openrouter-vision:openrouter/free"
    assert "Computer Networks" in res.text


def test_openrouter_ocr_surfaces_api_error_and_tries_fallback_model():
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from app.doc_processor.ocr import ocr_image_bytes

    fake_settings = SimpleNamespace(
        openrouter_api_key="test-openrouter-key-placeholder",
        openrouter_base_url="https://openrouter.ai/api/v1",
        openrouter_primary_model="openrouter/free",
        openrouter_fallback_model="nvidia/nemotron-3.5-super-vl:free",
        tesseract_cmd="",
    )
    err_primary = MagicMock(status_code=403, text="403 PERMISSION_DENIED primary")
    err_primary.json.return_value = {"error": {"message": "403 PERMISSION_DENIED primary"}}
    err_fallback = MagicMock(status_code=403, text="403 PERMISSION_DENIED fallback")
    err_fallback.json.return_value = {"error": {"message": "403 PERMISSION_DENIED fallback"}}

    with (
        patch("app.doc_processor.ocr.resolve_tesseract_binary", return_value=None),
        patch("app.doc_processor.ocr.get_settings", return_value=fake_settings),
        patch("app.doc_processor.ocr.httpx.post", side_effect=[err_primary, err_fallback]) as post_fn,
    ):
        with pytest.raises(DocumentExtractionError, match="OpenRouter Vision failed.*403 PERMISSION_DENIED"):
            ocr_image_bytes(b"\x89PNG\r\n\x1a\nfake")

    assert post_fn.call_count == 2


def test_ocr_raises_no_engine_only_when_tesseract_and_key_both_missing():
    from types import SimpleNamespace
    from app.doc_processor.ocr import ocr_image_bytes

    fake_settings = SimpleNamespace(
        openrouter_api_key="",
        openrouter_base_url="https://openrouter.ai/api/v1",
        openrouter_primary_model="openrouter/free",
        openrouter_fallback_model="nvidia/nemotron-3.5-super-vl:free",
        tesseract_cmd="",
    )
    with (
        patch("app.doc_processor.ocr.resolve_tesseract_binary", return_value=None),
        patch("app.doc_processor.ocr.get_settings", return_value=fake_settings),
    ):
        with pytest.raises(DocumentExtractionError, match="no OCR engine is available"):
            ocr_image_bytes(b"\x89PNG\r\n\x1a\nfake")

