"""Script-based language detection for Urdu vs English.

We only need to tell Urdu (Arabic script) from English (Latin script), e.g. to
check that an answer is in the same language as its prompt. Counting letters
per script is fast, has no dependencies and is reliable for this two-way case.
It cannot tell Urdu from Arabic or Persian, so Urdu-only letters are checked
separately (`has_urdu_letters`), as in Assignment 1.
"""
import unicodedata

ARABIC_RANGES = (
    (0x0600, 0x06FF),  # Arabic
    (0x0750, 0x077F),  # Arabic Supplement
    (0x08A0, 0x08FF),  # Arabic Extended-A
    (0xFB50, 0xFDFF),  # Presentation Forms-A
    (0xFE70, 0xFEFF),  # Presentation Forms-B
)
LATIN_RANGES = (
    (0x0041, 0x005A),
    (0x0061, 0x007A),
    (0x00C0, 0x024F),  # Latin-1 Supplement letters, Latin Extended-A/B
)
# Letters used in Urdu but not in standard Arabic.
URDU_ONLY_LETTERS = set("ٹڈڑںھہےۓ")


def _in(cp: int, ranges) -> bool:
    return any(lo <= cp <= hi for lo, hi in ranges)


def script_counts(text: str) -> dict:
    """Count letters by script: {'arabic': n, 'latin': n, 'other': n}."""
    counts = {"arabic": 0, "latin": 0, "other": 0}
    for ch in text:
        if not unicodedata.category(ch).startswith("L"):
            continue
        cp = ord(ch)
        if _in(cp, ARABIC_RANGES):
            counts["arabic"] += 1
        elif _in(cp, LATIN_RANGES):
            counts["latin"] += 1
        else:
            counts["other"] += 1
    return counts


def arabic_ratio(text: str) -> float:
    """Share of letters that are Arabic script (0.0 if there are no letters)."""
    c = script_counts(text)
    total = sum(c.values())
    return c["arabic"] / total if total else 0.0


def has_urdu_letters(text: str) -> bool:
    return any(ch in URDU_ONLY_LETTERS for ch in text)


def detect_language(
    text: str,
    min_letters: int = 20,
    urdu_threshold: float = 0.70,
    english_threshold: float = 0.70,
) -> str:
    """Return 'ur', 'en', 'mixed' or 'unknown'.

    'unknown': fewer than `min_letters` letters. 'mixed': neither script reaches
    its threshold (code-switching, or mostly another script).
    """
    c = script_counts(text)
    total = sum(c.values())
    if total < min_letters:
        return "unknown"
    if c["arabic"] / total >= urdu_threshold:
        return "ur"
    if c["latin"] / total >= english_threshold:
        return "en"
    return "mixed"
