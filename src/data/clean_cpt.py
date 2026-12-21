"""Cleaning rules for CPT documents (the extra pass over the A1 corpus, R1).

A1 already extracted, normalised, filtered and deduplicated the Urdu text.
This pass removes what is left of the noise the project brief names: HTML,
malformed Unicode (U+FFFD, mojibake), URLs/e-mails, and applies a stricter
length / script filter. Every step counts what it removed, so the report can
show a per-step table like A1's data card.
"""
import html
from collections import Counter

import regex

from src.common.langid import arabic_ratio, detect_language, has_urdu_letters
from src.common.urdu import normalize_urdu

# UTF-8 Urdu read as Windows-1252 turns each letter into a lead byte Ø/Ù/Ú/Û
# followed by a continuation-byte character, e.g. "اردو" -> "Ø§Ø±Ø¯Ùˆ".
MOJIBAKE = regex.compile(
    "[ØÙÚÛ][\u00A0-\u00BF\u0152\u0153\u0160\u0161\u0178\u017D\u017E\u0192\u02C6\u02DC"
    "\u2013\u2014\u2018-\u201E\u2020-\u2022\u2026\u2030\u2039\u203A\u20AC\u2122]")
HTML_COMMENT = regex.compile(r"<!--.*?-->", regex.S)
HTML_TAG = regex.compile(r"</?[A-Za-z][A-Za-z0-9]*(?:\s[^<>\n]{0,300})?/?>")
HTML_ENTITY = regex.compile(r"&(?:#\d{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,30});")
URL = regex.compile(r"(?:https?://|www\.)[^\s<>\"']+", regex.I)
EMAIL = regex.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
REPLACEMENT_CHAR = "\uFFFD"
SPACES = regex.compile(r"[ \t]{2,}")


def nbytes(text: str) -> int:
    return len(text.encode("utf-8"))


def fix_mojibake(text: str) -> str:
    if not MOJIBAKE.search(text):
        return text
    import ftfy

    return ftfy.fix_text(text)


def strip_html(text: str) -> str:
    if "<" in text:
        text = HTML_COMMENT.sub(" ", text)
        text = HTML_TAG.sub(" ", text)
    if "&" in text:
        text = html.unescape(text)
        text = HTML_ENTITY.sub(" ", text)  # anything unescape did not know
    return text


def strip_urls(text: str) -> str:
    if "http" in text or "www" in text or "WWW" in text or "HTTP" in text:
        text = URL.sub(" ", text)
    if "@" in text:
        text = EMAIL.sub(" ", text)
    return text


def drop_broken_lines(text: str) -> str:
    """Drop lines that hold U+FFFD: the original bytes are lost, the line is unreliable."""
    if REPLACEMENT_CHAR not in text:
        return text
    return "\n".join(line for line in text.split("\n") if REPLACEMENT_CHAR not in line)


def tidy(text: str) -> str:
    lines = (SPACES.sub(" ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


class CleanStats:
    """Docs and bytes removed by each step."""

    def __init__(self):
        self.docs_in = self.bytes_in = self.docs_out = self.bytes_out = 0
        self.bytes_removed = Counter()
        self.docs_changed = Counter()
        self.docs_dropped = Counter()

    def step(self, name: str, before: str, after: str) -> str:
        if after != before:
            self.docs_changed[name] += 1
            self.bytes_removed[name] += nbytes(before) - nbytes(after)
        return after

    def as_dict(self) -> dict:
        return {
            "docs_in": self.docs_in, "bytes_in": self.bytes_in,
            "docs_out": self.docs_out, "bytes_out": self.bytes_out,
            "docs_changed_by_step": dict(self.docs_changed),
            "bytes_removed_by_step": dict(self.bytes_removed),
            "docs_dropped_by_reason": dict(self.docs_dropped),
        }


def clean_urdu(doc: str, stats: CleanStats, min_chars: int = 200,
               min_arabic_ratio: float = 0.70) -> str | None:
    """Return the cleaned Urdu document, or None if it should be dropped."""
    stats.docs_in += 1
    stats.bytes_in += nbytes(doc)
    text = stats.step("mojibake", doc, fix_mojibake(doc))
    text = stats.step("html", text, strip_html(text))
    text = stats.step("urls_emails", text, strip_urls(text))
    text = stats.step("broken_unicode_lines", text, drop_broken_lines(text))
    text = stats.step("normalize", text, normalize_urdu(text))
    text = stats.step("tidy", text, tidy(text))
    if len(text) < min_chars:
        stats.docs_dropped["short"] += 1
        return None
    if arabic_ratio(text) < min_arabic_ratio or not has_urdu_letters(text):
        stats.docs_dropped["not_urdu"] += 1
        return None
    stats.docs_out += 1
    stats.bytes_out += nbytes(text)
    return text


def clean_english(doc: str, stats: CleanStats, min_chars: int = 200,
                  max_chars: int = 20000) -> str | None:
    """Light cleaning for the English replay buffer (FineWeb-Edu is already filtered)."""
    stats.docs_in += 1
    stats.bytes_in += nbytes(doc)
    text = stats.step("html", doc, strip_html(doc))
    text = stats.step("broken_unicode_lines", text, drop_broken_lines(text))
    text = stats.step("tidy", text, tidy(text))
    if len(text) < min_chars:
        stats.docs_dropped["short"] += 1
        return None
    if len(text) > max_chars:
        stats.docs_dropped["long"] += 1
        return None
    if detect_language(text) != "en":
        stats.docs_dropped["not_english"] += 1
        return None
    stats.docs_out += 1
    stats.bytes_out += nbytes(text)
    return text
