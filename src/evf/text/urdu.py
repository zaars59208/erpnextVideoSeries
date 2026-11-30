"""Urdu text utilities: script detection, normalisation, bidi isolation, timing.

Why this exists: Urdu subtitles and on-screen text mix right-to-left Urdu with
left-to-right English ERPNext terms ("Sales Invoice", "Item Code", numbers).
Without explicit Unicode isolation, players and browsers can reorder the
English words or punctuation. We wrap every LTR run in FSI/LRI ... PDI.
"""

from __future__ import annotations

import re
import unicodedata

# Arabic-script blocks that cover Urdu letters, diacritics and digits.
_URDU_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")

# A run of Latin letters/digits plus the punctuation that belongs inside a term
# (e.g. "Sales Invoice", "v15", "Item-Code", "Rs. 1,500", "erpnext.com").
_LTR_RUN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,:/_\-+&%#@()']*[A-Za-z0-9)%]|[A-Za-z0-9]")

LRI = "\u2066"  # LEFT-TO-RIGHT ISOLATE
RLI = "\u2067"  # RIGHT-TO-LEFT ISOLATE
PDI = "\u2069"  # POP DIRECTIONAL ISOLATE
RLM = "\u200f"  # RIGHT-TO-LEFT MARK

# Arabic code points that look identical but are wrong for Urdu text and can
# render with the wrong shape in Nastaliq fonts / break search.
_ARABIC_TO_URDU = str.maketrans(
    {
        "\u064a": "\u06cc",  # ARABIC YEH  -> FARSI YEH (Urdu choti ye)
        "\u0649": "\u06cc",  # ALEF MAKSURA -> FARSI YEH
        "\u0643": "\u06a9",  # ARABIC KAF  -> KEHEH (Urdu kaf)
    }
)

# Narration speed for clear, unhurried educational Urdu (measured TTS/human
# lessons usually fall at 120-150 wpm). Used only for *estimates*; real timing
# always comes from measured audio duration.
DEFAULT_WORDS_PER_MINUTE = 135


def contains_urdu(text: str) -> bool:
    return bool(_URDU_CHAR_RE.search(text))


def urdu_ratio(text: str) -> float:
    """Share of letters that are Arabic-script (0..1). Ignores spaces/punctuation."""
    letters = [c for c in text if unicodedata.category(c).startswith("L")]
    if not letters:
        return 0.0
    return sum(1 for c in letters if _URDU_CHAR_RE.match(c)) / len(letters)


def normalize_urdu(text: str) -> str:
    """NFC-normalise and replace Arabic look-alike letters with Urdu ones."""
    return unicodedata.normalize("NFC", text).translate(_ARABIC_TO_URDU)


def isolate_ltr_runs(text: str) -> str:
    """Wrap English/number runs in LRI...PDI so they keep their order inside RTL text.

    Idempotent: text that already contains isolates is returned unchanged.
    """
    if LRI in text or PDI in text:
        return text
    return _LTR_RUN_RE.sub(lambda m: f"{LRI}{m.group(0)}{PDI}", text)


def rtl_subtitle_line(text: str) -> str:
    """Prepare one Urdu subtitle line for SRT/WebVTT.

    Starts with RLM so players that guess direction from the first strong
    character still treat a line beginning with an English term as RTL.
    """
    return RLM + isolate_ltr_runs(normalize_urdu(text))


def word_count(text: str) -> int:
    return len(text.split())


def estimate_speech_seconds(text: str, words_per_minute: int = DEFAULT_WORDS_PER_MINUTE) -> float:
    if words_per_minute <= 0:
        raise ValueError("words_per_minute must be positive")
    return word_count(text) * 60.0 / words_per_minute
