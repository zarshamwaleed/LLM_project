# Urdu normalisation: rules and decisions

Implemented in `src/normalize.py` (own code; standard library `unicodedata` plus `regex`, no Urdu NLP library). Tested in `tests/test_normalize.py` (28 tests, one group per row of the assignment's table). The function is idempotent: `normalize(normalize(x)) == normalize(x)`.

## Rules

| Problem | Code points | Action |
|---|---|---|
| Arabic yeh for Urdu yeh | U+064A, U+0649 | → U+06CC |
| Arabic kaf for Urdu kaf | U+0643 | → U+06A9 |
| Arabic heh | U+0647 | → U+06C1; U+06C1 and U+06BE kept apart |
| Tatweel | U+0640 | removed |
| Invisible characters | ZWJ, ZWSP, LRM/RLM, ALM, direction embeddings and isolates, BOM, word joiner, soft hyphen, control characters | removed |
| ZWNJ | U+200C | **kept** between two letters; runs collapsed; stray ones removed (see below) |
| Digits | U+0660–0669, U+06F0–06F9 | → ASCII 0–9 (see below); ٪ ٫ ٬ → % . , |
| Whitespace | NBSP, thin and other Unicode spaces, tab | → one space |
| Line breaks | CR, CRLF, U+2028/2029, form feed, blank lines | → one `\n`; spaces at line ends stripped |
| *Extra:* presentation forms | U+FB50–FDFF, U+FE70–FEFF | → base letters (via NFKC on those characters only), then the rules above |
| *Extra:* composed letters | alef + madda, waw/yeh/heh + hamza | composed to one code point (NFC), e.g. ی + ٔ → ئ |
| *Extra:* diacritic order | stacked harakat | fixed canonical order (NFC) |

Diacritics (zabar, zer, pesh, etc.) are kept, since they are real content.

## Decision 1: keep ZWNJ

Urdu writers use ZWNJ on purpose. It stops a joining letter from connecting to the next one inside a compound word (e.g. خوش‌نما), so the word looks right on screen without inserting a real space. Removing it would change how words are written. Replacing it with a space would split one word into two. So:

- ZWNJ is kept when it sits **between two letters or diacritics**, which is the only place it does anything.
- Runs of ZWNJ collapse to one.
- ZWNJ next to a space, punctuation, a digit, or a line edge is removed, because it has no visible effect there and only creates spelling variants.

Consequence for Part B: the pre-tokenisation regex must treat ZWNJ as part of a word, so خوش‌نما stays one pre-token. The remaining cost is that a compound typed with and without ZWNJ remains two spellings. ZWNJ frequency in the corpus is measured during cleaning (Module 3).

## Decision 2: ASCII digits

Urdu web text mixes three digit systems: ASCII, Arabic-Indic (٠–٩) and Extended Arabic-Indic (۰–۹). All of them are mapped to ASCII 0–9 because:

1. **One convention.** The number 2026 gets one byte sequence instead of three, so the tokenizer learns number tokens once.
2. **Shared with code-mixed text.** Dates, prices, URLs, scores and English inside Urdu text already use ASCII digits.
3. **Shorter sequences.** An ASCII digit is 1 UTF-8 byte; an Arabic-Indic digit is 2.

Cost: the original digit script is not preserved. This is acceptable because normalisation is a separate, deliberate step. The tokenizer itself still round-trips any digit losslessly.

## Known limitation

In older text typed on Arabic or Persian keyboards, U+0647 sometimes stands for do-chashmi heh (پهر meaning پھر). Following the assignment, U+0647 always maps to gol heh, so such words become پہر. Fixing this would need context-dependent rules, which risk breaking correct text, so it is not attempted.
