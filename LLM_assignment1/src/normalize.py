"""Urdu text normaliser (Part A, cleaning step 2).

normalize(text) maps the different ways the same Urdu text is typed onto one
spelling, so the tokenizer does not learn look-alike variants as separate tokens.
It runs before training and stays outside the tokenizer, which is lossless.

Steps, in order:
  1. One translate() pass:
     - Arabic presentation forms (U+FB50-FDFF, U+FE70-FEFF) -> base letters
     - Arabic yeh / alef maksura -> Urdu yeh, Arabic kaf -> Urdu kaf,
       Arabic heh -> gol heh (do-chashmi heh U+06BE is left alone)
     - Arabic-Indic and Urdu digits -> ASCII digits
     - delete tatweel, invisible characters and control characters
     - odd spaces -> " ", odd line breaks -> "\n"
  2. Unicode NFC, which composes letter + hamza / madda into one code point and
     puts stacked diacritics in a fixed order.
  3. Urdu yeh + hamza above -> U+0626, which NFC does not compose.
  4. ZWNJ is kept, but only one at a time and only between two letters.
  5. Collapse spaces and line breaks, strip the ends.

Design decisions (ZWNJ, digits) are explained in report/NORMALIZATION.md.

Usage:  python src/normalize.py input.txt output.txt
"""
import sys
import unicodedata

import regex

ZWNJ = "‌"

# Letters typed with an Arabic code point in place of the Urdu one.
LETTERS = {
    "ي": "ی",  # Arabic yeh        -> Urdu yeh
    "ى": "ی",  # alef maksura      -> Urdu yeh
    "ك": "ک",  # Arabic kaf        -> Urdu kaf (keheh)
    "ه": "ہ",  # Arabic heh        -> gol heh
}

# All digits become ASCII 0-9, and the Arabic number signs become ASCII ones.
DIGITS = {chr(0x0660 + i): str(i) for i in range(10)}  # Arabic-Indic
DIGITS.update({chr(0x06F0 + i): str(i) for i in range(10)})  # Extended (Urdu)
DIGITS.update({"٪": "%", "٫": ".", "٬": ","})  # percent, decimal, thousands

# Invisible characters that carry no meaning in plain text. ZWNJ is NOT here.
INVISIBLE = (
    "ـ"  # tatweel (kashida)
    "­"  # soft hyphen
    "͏"  # combining grapheme joiner
    "؜"  # Arabic letter mark
    "᠎"  # Mongolian vowel separator
    "​"  # zero-width space
    "‍"  # zero-width joiner
    "‎‏"  # left-to-right / right-to-left marks
    "‪‫‬‭‮"  # direction embeddings and overrides
    "⁠"  # word joiner
    "⁦⁧⁨⁩"  # direction isolates
    "﻿"  # byte-order mark
)
# Control characters, except tab and the line breaks handled below.
CONTROLS = "".join(
    chr(c) for c in [*range(0x00, 0x20), 0x7F, *range(0x80, 0xA0)]
    if chr(c) not in "\t\n\v\f\r\x85"
)

SPACES = "\t               　"
LINE_BREAKS = "\r\v\f\x85  "


def _build_table():
    """Return the str.translate table used in step 1."""
    base = {**LETTERS, **DIGITS}
    base.update({ch: "" for ch in INVISIBLE + CONTROLS})
    base.update({ch: " " for ch in SPACES})
    base.update({ch: "\n" for ch in LINE_BREAKS})

    table = {}
    # Presentation forms are glyph shapes (initial, medial, final, ligatures)
    # that some old software stored as text. NFKC turns each one back into base
    # letters; the base map is then applied, so U+FBFC -> U+064A -> U+06CC.
    for cp in [*range(0xFB50, 0xFE00), *range(0xFE70, 0xFF00)]:
        ch = chr(cp)
        letters = unicodedata.normalize("NFKC", ch)
        if letters != ch:
            table[cp] = "".join(base.get(c, c) for c in letters)
    table.update({ord(k): v for k, v in base.items()})
    return table


TABLE = _build_table()
ZWNJ_RUN = regex.compile(ZWNJ + "{2,}")
STRAY_ZWNJ = regex.compile(r"(?<![\p{L}\p{M}])‌|‌(?![\p{L}\p{M}])")
SPACE_RUN = regex.compile(" {2,}")
LINE_BREAK_RUN = regex.compile(r" *\n[ \n]*")


def normalize(text: str) -> str:
    """Return text in one canonical Urdu spelling. Idempotent."""
    text = text.translate(TABLE)
    if not unicodedata.is_normalized("NFC", text):
        text = unicodedata.normalize("NFC", text)
    text = text.replace("یٔ", "ئ")  # yeh + hamza above -> yeh with hamza
    if ZWNJ in text:
        text = ZWNJ_RUN.sub(ZWNJ, text)
        text = STRAY_ZWNJ.sub("", text)
    text = SPACE_RUN.sub(" ", text)
    text = LINE_BREAK_RUN.sub("\n", text)
    return text.strip(" \n")


def main(argv):
    if len(argv) != 3:
        sys.exit("usage: python src/normalize.py input.txt output.txt")
    with open(argv[1], encoding="utf-8") as src, open(argv[2], "w", encoding="utf-8", newline="\n") as dst:
        for line in src:
            line = normalize(line)
            if line:
                dst.write(line + "\n")


if __name__ == "__main__":
    main(sys.argv)
