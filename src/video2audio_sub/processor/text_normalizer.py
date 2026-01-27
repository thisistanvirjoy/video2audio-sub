"""Transcript normalization utilities for Banglish ASR outputs."""

import re
import unicodedata
from typing import Iterable

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
except ImportError:
    transliterate = None
    sanscript = None


_FILLERS = {
    "um",
    "uh",
    "erm",
    "ah",
    "hmm",
    "mmm",
    "uhm",
    "mmm",
    "মানে",
    "আমা",
    "এম",
    "আহ",
}


def normalize_text(
    text: str,
    script_mode: str = "mixed",
    remove_fillers: bool = False,
) -> str:
    """Normalize transcript while preserving Bangla–English code-switching.

    Args:
        text: Raw transcript text.
        script_mode: "mixed" (default) or "latin_banglish".
        remove_fillers: Remove repeated filler tokens if True.

    Returns:
        Normalized text string.
    """
    if not text:
        return ""

    normalized = text
    normalized = _remove_emojis(normalized)
    normalized = _strip_non_speech_symbols(normalized)
    normalized = _normalize_punctuation(normalized)
    normalized = _normalize_whitespace(normalized)

    if remove_fillers:
        normalized = _remove_fillers(normalized)

    if script_mode == "latin_banglish":
        normalized = _to_latin_banglish(normalized)

    return normalized.strip()


def _remove_emojis(text: str) -> str:
    """Remove emoji and symbol characters."""
    return "".join(
        ch
        for ch in text
        if unicodedata.category(ch) not in {"So", "Cs"}
    )


def _strip_non_speech_symbols(text: str) -> str:
    """Remove common non-speech symbols while preserving punctuation."""
    # Remove brackets and non-speech markers
    text = re.sub(r"\[.*?\]", " ", text)
    text = re.sub(r"\(.*?\)", " ", text)
    text = re.sub(r"<.*?>", " ", text)
    return text


def _normalize_punctuation(text: str) -> str:
    """Normalize punctuation and unify quotes."""
    text = text.replace("“", '"').replace("”", '"').replace("’", "'")
    text = re.sub(r"[.]{2,}", ".", text)
    text = re.sub(r"[!]{2,}", "!", text)
    text = re.sub(r"[?]{2,}", "?", text)
    text = re.sub(r"\s*([,.!?])\s*", r"\1 ", text)
    return text


def _normalize_whitespace(text: str) -> str:
    """Collapse repeated whitespace."""
    return re.sub(r"\s+", " ", text)


def _remove_fillers(text: str) -> str:
    """Remove repeated filler tokens."""
    tokens = text.split()
    filtered = []
    for token in tokens:
        if token.lower() in _FILLERS:
            continue
        filtered.append(token)
    return " ".join(filtered)


def _to_latin_banglish(text: str) -> str:
    """Transliterate Bangla script to Latin if available."""
    if transliterate is None or sanscript is None:
        # Fallback: return text unchanged if transliteration not available.
        return text

    # Transliterate Bengali script to ITRANS (Latin) while preserving English words.
    return transliterate(text, sanscript.BENGALI, sanscript.ITRANS)

