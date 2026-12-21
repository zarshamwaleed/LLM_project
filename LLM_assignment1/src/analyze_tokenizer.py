"""Part C: analyse the trained tokenizer and compare it with GPT-2 and o200k_base.

Writes report/analysis/analysis.json, markdown tables and PNG plots:
  Q1  merges 1-50 and every 5,000th merge, decoded; which rebuild a two-byte
      letter, which are not valid UTF-8 alone; first whole word; 20 longest tokens
  Q2  tokens per word for ours, gpt2 and o200k_base on test.txt and 7 hand-picked inputs
  Q3  inputs our tokenizer handles badly, with their token splits

tiktoken is used here only, for the comparison (allowed in Part C).

Usage:  python src/analyze_tokenizer.py tokenizer/urdu_bpe.json data/clean/test.txt
"""
import argparse
import json
import os
import sys
from collections import Counter

import regex

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpe import EOT, FIRST_MERGE_ID, BPETokenizer, pretokenize  # noqa: E402
from normalize import normalize  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "report", "analysis")
WORD = regex.compile(r"^ [\p{L}\p{M}‌]+$")  # a word token: leading space + letters
MIN_WORD_COUNT = 1000  # ... that occurs as a whole word at least this often in test.txt

# Seven hand-picked inputs (Q2). Poetry: Ghalib (public domain).
INPUTS = {
    "news": "وفاقی حکومت نے آئندہ مالی سال کے بجٹ میں تعلیم اور صحت کے شعبوں کے لیے اضافی فنڈز مختص کرنے کا اعلان کیا ہے۔ "
            "وزیرِ خزانہ نے قومی اسمبلی میں خطاب کرتے ہوئے کہا کہ مہنگائی پر قابو پانا حکومت کی اولین ترجیح ہے۔",
    "poetry": "ہزاروں خواہشیں ایسی کہ ہر خواہش پہ دم نکلے\nبہت نکلے مرے ارمان لیکن پھر بھی کم نکلے\n"
              "نکلنا خلد سے آدم کا سنتے آئے ہیں لیکن\nبہت بے آبرو ہو کر ترے کوچے سے ہم نکلے",
    "urdu_english": "آج کی meeting میں ہم نے project کی deadline اور budget پر بات کی، manager نے کہا کہ "
                    "final report Friday تک submit کرنی ہے اور presentation کی slides بھی update کرنی ہیں۔",
    "roman_urdu": "Aap kaise hain? Main theek hoon, shukriya. Kal hum bazaar jayenge aur kuch kitabein "
                  "khareedenge, phir shaam ko chai peeyenge.",
    "numbers_dates": "14 اگست 1947 کو پاکستان معرضِ وجود میں آیا۔ مالی سال 2025-26 کے بجٹ کا حجم 17,573 ارب روپے ہے "
                     "اور شرحِ سود 11.5 فیصد ہے۔ رابطہ نمبر: 0300-1234567، تاریخ: 23/03/2026",
    "diacritics": "مُحَبَّت کی کوئی زُبان نہیں ہوتی، یہ دِل سے دِل تک پَہُنچتی ہے۔ "
                  "عِلْم حاصِل کرنا ہر مُسَلمان پر فَرْض ہے۔",
    "names": "محمد علی جناح، علامہ محمد اقبال، فیض احمد فیض، بے نظیر بھٹو، عبدالستار ایدھی، "
             "ملالہ یوسفزئی اور جہانگیر ترین پاکستان کی معروف شخصیات ہیں۔",
}

# Candidate hard inputs (Q3). The un-normalised one is deliberately NOT normalised.
HARD = {
    "roman_urdu": (INPUTS["roman_urdu"], True),
    "unnormalised_arabic_codepoints": ("يہ كتاب ميرے بھائي "
                                       "کي ہے، اس ميں بہت "
                                       "سے اچھے قصے ہيں۔", False),
    "quranic_arabic_with_harakat": ("بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِيْمِ ۝ اَلْحَمْدُ لِلّٰهِ رَبِّ الْعٰلَمِيْنَ ۝ "
                                    "الرَّحْمٰنِ الرَّحِيْمِ ۝ مٰلِكِ يَوْمِ الدِّيْنِ", True),
    "pashto": ("زه په کابل کې اوسېږم او هره ورځ ښوونځي ته ځم. زموږ ښوونکی ډېر مهربانه دی.", True),
    "english_technical": ("The transformer uses multi-head self-attention with rotary positional embeddings "
                          "and a SwiGLU feed-forward network.", True),
    "long_numbers": ("شناختی کارڈ نمبر 35202-1234567-1 اور اکاؤنٹ نمبر 0123456789012345 ہے، "
                     "رقم 98,765,432.10 روپے۔", True),
}


def show(b):
    """Readable form of a token's bytes."""
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return repr(b)[2:-1]


def is_valid(b):
    try:
        b.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def is_two_byte_letter(b):
    return len(b) == 2 and is_valid(b) and len(b.decode("utf-8")) == 1


def q1(tok, word_counts):
    rows = []
    picks = list(range(1, 51)) + list(range(5000, len(tok.merges) + 1, 5000)) + [len(tok.merges)]
    for k in sorted(set(picks)):
        a, b = tok.merges[k - 1]
        new = tok.vocab[FIRST_MERGE_ID + k - 1]
        rows.append({"merge": k, "id": FIRST_MERGE_ID + k - 1, "left": show(tok.vocab[a]), "right": show(tok.vocab[b]),
                     "token": show(new), "bytes": len(new), "valid_utf8": is_valid(new),
                     "two_byte_letter": is_two_byte_letter(new)})

    first_word = first_multi = None
    for k in range(1, len(tok.merges) + 1):
        b = tok.vocab[FIRST_MERGE_ID + k - 1]
        if not is_valid(b):
            continue
        s = b.decode("utf-8")
        if WORD.match(s) and word_counts.get(s, 0) >= MIN_WORD_COUNT:
            if first_word is None:
                first_word = {"merge": k, "token": s, "corpus_count": word_counts[s]}
            if first_multi is None and len(s.strip()) >= 2:
                first_multi = {"merge": k, "token": s, "corpus_count": word_counts[s]}
        if first_word and first_multi:
            break

    early = [FIRST_MERGE_ID + k for k in range(50)]
    longest = sorted(range(FIRST_MERGE_ID, FIRST_MERGE_ID + len(tok.merges)),
                     key=lambda i: (-len(tok.vocab[i]), i))[:20]
    counts = {
        "valid_utf8_tokens": sum(is_valid(tok.vocab[i]) for i in range(FIRST_MERGE_ID, tok.vocab_size)),
        "invalid_utf8_tokens": sum(not is_valid(tok.vocab[i]) for i in range(FIRST_MERGE_ID, tok.vocab_size)),
        "two_byte_letters_in_first_50": sum(is_two_byte_letter(tok.vocab[i]) for i in early),
        "invalid_in_first_50": sum(not is_valid(tok.vocab[i]) for i in early),
    }
    return {
        "merges": rows,
        "first_whole_word": first_word,
        "first_multi_letter_word": first_multi,
        "longest": [{"id": i, "bytes": len(tok.vocab[i]), "token": show(tok.vocab[i])} for i in longest],
        "counts": counts,
    }


def count(text, encoders):
    words = len(text.split())
    row = {"words": words, "chars": len(text), "bytes": len(text.encode("utf-8"))}
    for name, enc in encoders.items():
        n = len(enc(text))
        row[name] = {"tokens": n, "tokens_per_word": round(n / max(words, 1), 3)}
    return row


def test_set_counts(path, encoders, max_docs):
    """Tokens per word over test.txt documents (without the <|endoftext|> markers)."""
    total = {"words": 0, "chars": 0, "bytes": 0, **{n: {"tokens": 0} for n in encoders}}
    with open(path, encoding="utf-8") as f:
        docs = f.read().split("\n" + EOT + "\n")
    docs = [d for d in docs if d.strip()][:max_docs]
    for d in docs:
        r = count(d, encoders)
        for k in ("words", "chars", "bytes"):
            total[k] += r[k]
        for n in encoders:
            total[n]["tokens"] += r[n]["tokens"]
    for n in encoders:
        total[n]["tokens_per_word"] = round(total[n]["tokens"] / total["words"], 3)
        total[n]["bytes_per_token"] = round(total["bytes"] / total[n]["tokens"], 3)
    total["documents"] = len(docs)
    return total


def pieces(tok, text):
    return [show(tok.vocab[i]) for i in tok.encode(text)]


def plot(q2, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = ["urdu_bpe", "gpt2", "o200k_base"]
    labels = ["test.txt"] + list(INPUTS)
    data = {n: [q2["test_set"][n]["tokens_per_word"]] + [q2["inputs"][k][n]["tokens_per_word"] for k in INPUTS]
            for n in names}
    fig, ax = plt.subplots(figsize=(9, 3.6))
    width = 0.27
    colors = {"urdu_bpe": "#2a6f97", "gpt2": "#c8553d", "o200k_base": "#8a9a5b"}
    for j, n in enumerate(names):
        xs = [i + (j - 1) * width for i in range(len(labels))]
        bars = ax.bar(xs, data[n], width, label=n, color=colors[n])
        ax.bar_label(bars, fmt="%.1f", fontsize=6.5, padding=1)
    ax.set_xticks(range(len(labels)), [l.replace("_", "\n") for l in labels], fontsize=8)
    ax.set_ylabel("tokens per word")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tokenizer")
    ap.add_argument("test_txt")
    ap.add_argument("--max-docs", type=int, default=100_000)
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    import tiktoken  # Part C comparison only
    tok = BPETokenizer.load(args.tokenizer)
    gpt2 = tiktoken.get_encoding("gpt2")
    o200k = tiktoken.get_encoding("o200k_base")
    encoders = {"urdu_bpe": tok.encode_ordinary, "gpt2": gpt2.encode_ordinary, "o200k_base": o200k.encode_ordinary}

    with open(args.test_txt, encoding="utf-8") as f:
        test_text = f.read()
    word_counts = Counter(pretokenize(test_text.replace(EOT, "")))

    result = {"q1": q1(tok, word_counts)}
    result["q2"] = {
        "test_set": test_set_counts(args.test_txt, encoders, args.max_docs),
        "inputs": {k: {"text": normalize(v), **count(normalize(v), encoders)} for k, v in INPUTS.items()},
    }
    result["q3"] = {}
    for k, (text, norm) in HARD.items():
        t = normalize(text) if norm else text
        result["q3"][k] = {"text": t, "normalised": norm, **count(t, encoders), "pieces": pieces(tok, t)}
    result["examples"] = {k: pieces(tok, normalize(v)) for k, v in INPUTS.items()}

    with open(os.path.join(OUT, "analysis.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    plot(result["q2"], os.path.join(OUT, "tokens_per_word.png"))

    q = result["q1"]
    print("first whole word:", q["first_whole_word"], "| first multi-letter word:", q["first_multi_letter_word"])
    print("counts:", q["counts"])
    print("test set:", json.dumps(result["q2"]["test_set"]))
    for k, v in result["q2"]["inputs"].items():
        print(f"{k:15s}", {n: v[n]["tokens_per_word"] for n in encoders})
    for k, v in result["q3"].items():
        print(f"HARD {k:32s}", {n: v[n]["tokens_per_word"] for n in encoders})


if __name__ == "__main__":
    main()
