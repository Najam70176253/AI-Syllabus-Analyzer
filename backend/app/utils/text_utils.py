"""Text normalization, garbled-font detection, and English/Urdu language detection."""

import re
import unicodedata
from langdetect import DetectorFactory, LangDetectException, detect

DetectorFactory.seed = 0

# Urdu & Arabic Unicode blocks (including Presentation Forms A/B)
_URDU_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
_URDU_SPECIFIC_RE = re.compile(r"[ٹڈڑںےہپچژگکھ]")
_LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")
_MEANINGFUL_CHAR_RE = re.compile(r"[A-Za-z0-9\u0600-\u06FF\u0750-\u077F]")


def clean_extracted_text(text: str) -> str:
    """Normalize whitespace and strip control junk while preserving Urdu script & ZWNJ."""
    if not text:
        return ""

    # Normalize compatibility forms carefully without breaking Arabic/Urdu letters
    normalized = unicodedata.normalize("NFC", text)
    # Remove null bytes and non-printable control characters except newline/tab/ZWNJ
    cleaned_chars = []
    for ch in normalized:
        if ch in ("\n", "\t", "\u200c"):
            cleaned_chars.append(ch)
        elif unicodedata.category(ch).startswith("C"):
            continue
        else:
            cleaned_chars.append(ch)
    cleaned = "".join(cleaned_chars)

    # Collapse excessive horizontal whitespace while keeping paragraph breaks
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in cleaned.splitlines()]
    collapsed_lines: list[str] = []
    blank_streak = 0
    for line in lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                collapsed_lines.append("")
        else:
            blank_streak = 0
            collapsed_lines.append(line)

    return "\n".join(collapsed_lines).strip()


def is_garbled_text(text: str) -> bool:
    """Detect broken PDF font mappings, PUA glyphs, or replacement characters."""
    if not text or not text.strip():
        return True

    stripped = text.strip()
    meaningful = len(_MEANINGFUL_CHAR_RE.findall(stripped))
    if meaningful < 15:
        return True

    replacement_count = stripped.count("\ufffd")
    pua_count = sum(1 for ch in stripped if "\uE000" <= ch <= "\uF8FF")
    total_non_space = max(len(re.sub(r"\s+", "", stripped)), 1)

    if (replacement_count + pua_count) / total_non_space > 0.12:
        return True
    if meaningful / total_non_space < 0.25:
        return True
    return False


def detect_script_and_language(text: str) -> str:
    """Classify document text as 'en', 'ur', or 'mixed'."""
    if not text or not text.strip():
        return "en"

    urdu_chars = len(_URDU_CHAR_RE.findall(text))
    urdu_specific = len(_URDU_SPECIFIC_RE.findall(text))
    latin_chars = sum(len(m.group(0)) for m in _LATIN_WORD_RE.finditer(text))
    total_alpha = urdu_chars + latin_chars

    if total_alpha == 0:
        return "en"

    urdu_ratio = urdu_chars / total_alpha
    latin_ratio = latin_chars / total_alpha

    if urdu_ratio >= 0.75 or (urdu_specific >= 5 and latin_ratio < 0.25):
        return "ur"
    if urdu_ratio >= 0.15 and latin_ratio >= 0.15:
        return "mixed"

    try:
        detected = detect(text[:4000])
        if detected in ("ur", "fa", "ar") and urdu_chars > 10:
            return "ur" if latin_ratio < 0.2 else "mixed"
    except LangDetectException:
        pass

    return "en"
