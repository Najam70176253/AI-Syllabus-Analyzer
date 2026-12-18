"""OCR engine supporting Tesseract (eng+urd) with optional OpenRouter Vision fallback."""

import base64
import io
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

import httpx
from PIL import Image
import pytesseract

from app.ai.client import _extract_http_error_detail, _extract_message_content
from app.config import get_settings
from app.utils.errors import DocumentExtractionError

logger = logging.getLogger(__name__)


@dataclass
class OCRResult:
    """Result of OCR on a single rendered page image."""

    text: str
    engine: str
    warning: str | None = None


def resolve_tesseract_binary() -> str | None:
    """Locate the Tesseract executable if installed."""
    settings = get_settings()
    if settings.tesseract_cmd and Path(settings.tesseract_cmd).exists():
        return settings.tesseract_cmd
    found = shutil.which("tesseract")
    if found:
        return found
    default_win = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if default_win.exists():
        return str(default_win)
    return None


def get_tesseract_languages(tesseract_bin: str) -> set[str]:
    """Return installed Tesseract language codes."""
    pytesseract.pytesseract.tesseract_cmd = tesseract_bin
    try:
        return set(pytesseract.get_languages(config=""))
    except Exception:
        return {"eng"}


def ocr_image_bytes(image_bytes: bytes, api_key: str | None = None) -> OCRResult:
    """Run OCR on PNG image bytes using Tesseract (eng+urd) or OpenRouter Vision fallback."""
    tesseract_bin = resolve_tesseract_binary()
    if tesseract_bin:
        pytesseract.pytesseract.tesseract_cmd = tesseract_bin
        installed = get_tesseract_languages(tesseract_bin)
        if "urd" in installed and "eng" in installed:
            lang = "eng+urd"
            warning = None
        elif "urd" in installed:
            lang = "urd"
            warning = "Tesseract English pack missing; used Urdu OCR only."
        else:
            lang = "eng"
            warning = "Tesseract Urdu language pack ('urd') not installed; used English OCR."

        with Image.open(io.BytesIO(image_bytes)) as img:
            rgb = img.convert("RGB")
            text = pytesseract.image_to_string(rgb, lang=lang)
        return OCRResult(text=text.strip(), engine=f"tesseract:{lang}", warning=warning)

    # Fallback: OpenRouter multimodal vision OCR if API key is configured
    settings = get_settings()
    effective_key = (api_key if api_key is not None else settings.openrouter_api_key).strip()
    if effective_key:
        models_to_try = [settings.openrouter_primary_model]
        if (
            settings.openrouter_fallback_model
            and settings.openrouter_fallback_model != settings.openrouter_primary_model
        ):
            models_to_try.append(settings.openrouter_fallback_model)

        image_b64 = base64.b64encode(image_bytes).decode("ascii")
        url = f"{settings.openrouter_base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {effective_key}",
            "Content-Type": "application/json",
            "X-Title": "AI Syllabus Analyzer",
        }

        last_exc: Exception | None = None
        for model_name in models_to_try:
            try:
                payload = {
                    "model": model_name,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": (
                                        "Transcribe all visible text in this syllabus page verbatim, "
                                        "preserving both English and Urdu (اردو) text accurately without translating or summarizing."
                                    ),
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                                },
                            ],
                        }
                    ],
                    "max_tokens": 2048,
                    "reasoning": {"enabled": False},
                }
                response = httpx.post(url, headers=headers, json=payload, timeout=30.0)
                if response.status_code == 400 and "reasoning" in response.text.lower():
                    payload = {k: v for k, v in payload.items() if k != "reasoning"}
                    response = httpx.post(url, headers=headers, json=payload, timeout=30.0)
                if response.status_code >= 400:
                    raise RuntimeError(
                        f"OpenRouter Vision HTTP {response.status_code}: {_extract_http_error_detail(response)}"
                    )
                text = _extract_message_content(response.json()).strip()
                return OCRResult(
                    text=text,
                    engine=f"openrouter-vision:{model_name}",
                    warning=None,
                )
            except Exception as exc:
                logger.warning("OpenRouter Vision OCR failed on model '%s': %s", model_name, exc)
                last_exc = exc

        raise DocumentExtractionError(
            f"Scanned PDF OCR via OpenRouter Vision failed ({', '.join(models_to_try)}): {last_exc}. "
            "Check your OpenRouter API key/limits or install Tesseract OCR ('eng' and 'urd')."
        )

    raise DocumentExtractionError(
        "This PDF appears to be scanned, and no OCR engine is available. "
        "Please install Tesseract OCR (with 'eng' and 'urd' language packs) or configure OPENROUTER_API_KEY."
    )
