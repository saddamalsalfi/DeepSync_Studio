"""Language detection and TTS text normalization (Arabic & English)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from num2words import num2words

_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_ARABIC_INDIC_TRANS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])(\d+(?:[.,]\d+)?)\s*(%?)")


@dataclass
class TextAnalysis:
    detected_language: str
    confidence: float
    arabic_count: int
    latin_count: int
    normalized_text: str


def detect_language(text: str) -> tuple[str, float, int, int]:
    """Detect whether text is primarily Arabic ('ar') or English ('en')."""
    if not text or not text.strip():
        return "ar", 0.0, 0, 0

    ar_count = len(_ARABIC_CHAR_RE.findall(text))
    en_count = len(_LATIN_CHAR_RE.findall(text))
    total = ar_count + en_count

    if total == 0:
        return "ar", 0.5, 0, 0

    if ar_count >= en_count:
        return "ar", round(ar_count / total, 3), ar_count, en_count
    return "en", round(en_count / total, 3), ar_count, en_count


def _number_match_to_words(match: re.Match[str], lang: str) -> str:
    raw_num = match.group(1).replace(",", ".")
    percent = match.group(2)
    try:
        value: int | float = float(raw_num) if "." in raw_num else int(raw_num)
        spoken = num2words(value, lang=lang)
    except Exception:
        spoken = raw_num

    if percent == "%":
        if lang == "ar":
            return f"{spoken} بالمئة"
        return f"{spoken} percent"
    return spoken


def normalize_text_for_tts(text: str, language_id: str) -> str:
    """
    Normalize Arabic/English text for clear TTS pronunciation,
    expanding numbers and percentages into spoken words.
    """
    if not text:
        return ""

    # Normalize Unicode forms cleanly (keep Arabic tashkeel, remove tatweel & invisible marks)
    cleaned = unicodedata.normalize("NFC", text)
    cleaned = cleaned.replace("\u0640", "")  # Remove tatweel
    cleaned = re.sub(r"[\u200B-\u200F\u202A-\u202E\uFEFF]", "", cleaned)

    # Convert Arabic-Indic / Persian digits to ASCII digits before expansion
    cleaned = cleaned.translate(_ARABIC_INDIC_TRANS)

    lang = "ar" if language_id.lower() == "ar" else "en"

    # Expand numbers and percentages into spoken words for clear pronunciation
    cleaned = _NUMBER_RE.sub(lambda m: _number_match_to_words(m, lang), cleaned)

    # Normalize Arabic comma/semicolon/question mark for natural pauses
    if lang == "ar":
        cleaned = cleaned.replace("،", ", ").replace("؛", "; ").replace("؟", "? ")
    else:
        cleaned = cleaned.replace("،", ", ").replace("؛", "; ").replace("؟", "? ")

    # Collapse whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if cleaned and cleaned[-1] not in ".!?،,;":
        cleaned += "."

    return cleaned


def analyze_and_normalize(text: str, selected_language: str | None = None) -> TextAnalysis:
    """Analyze text language and produce normalized text for the chosen language."""
    detected, conf, ar_cnt, en_cnt = detect_language(text)
    target_lang = selected_language if selected_language in ("ar", "en") else detected
    normalized = normalize_text_for_tts(text, target_lang)
    return TextAnalysis(
        detected_language=detected,
        confidence=conf,
        arabic_count=ar_cnt,
        latin_count=en_cnt,
        normalized_text=normalized,
    )
