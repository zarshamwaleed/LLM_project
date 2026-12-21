"""Stage 1 of cleaning: extract, normalise and filter each source separately.

For every document of a source:
  1. extract plain text (strip wiki markup where needed)
  2. normalise with src/normalize.py
  3. drop lines that are mostly not Urdu (English words inside Urdu lines stay)
  4. drop documents that are too short or not Urdu (Persian, Arabic, ...)

Writes data/clean/stage1/<source>.txt (documents separated by a line holding
<|endoftext|>) and data/clean/stage1/<source>.stats.json with the bytes and
documents left after each step. Uses all CPU cores.

Usage:  python clean/clean_sources.py <source> [--max-mb N]
        sources: voa wikisource wikipedia ufal cc100
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import regex

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalize import normalize  # noqa: E402
from sources import ROOT, SOURCES, strip_wiki  # noqa: E402

EOT = "<|endoftext|>"
OUT = os.path.join(ROOT, "data", "clean", "stage1")

LETTER = regex.compile(r"\p{L}")
ARABIC_LETTER = regex.compile(r"[ؠ-يٮ-ۓەۮۯۺ-ۿݐ-ݿ]")
# Letters Urdu uses all the time and Persian / Arabic do not.
URDU_MARKER = regex.compile(r"[ےںٹڈڑھ]")  # ے ں ٹ ڈ ڑ ھ
NON_SPACE = regex.compile(r"\S")

MIN_LINE_ARABIC = 3  # a line needs at least this many Urdu-script letters
MIN_URDU_SHARE = 0.5  # Urdu-script letters / all letters in a line
MIN_LETTER_SHARE = 0.5  # letters / non-space characters in a line (drops number tables, symbol junk)
MIN_DOC_CHARS = 100
MIN_MARKER_SHARE = 0.02  # ے ں ٹ ڈ ڑ ھ / Urdu-script letters in a document


def keep_line(line):
    arabic = len(ARABIC_LETTER.findall(line))
    if arabic < MIN_LINE_ARABIC:
        return False
    letters = len(LETTER.findall(line))
    return arabic >= MIN_URDU_SHARE * letters and letters >= MIN_LETTER_SHARE * len(NON_SPACE.findall(line))


def is_urdu(doc):
    arabic = len(ARABIC_LETTER.findall(doc))
    return arabic > 0 and len(URDU_MARKER.findall(doc)) >= MIN_MARKER_SHARE * arabic


def nbytes(text):
    return len(text.encode("utf-8"))


def process(args):
    """Clean one document. Returns (cleaned doc or "", byte counts after each step)."""
    raw, wiki = args
    text = strip_wiki(raw) if wiki else raw
    text = text.replace(EOT, "")
    extracted = nbytes(text)
    text = normalize(text)
    normalized = nbytes(text)
    text = "\n".join(line for line in text.split("\n") if keep_line(line))
    filtered = nbytes(text)
    if len(text) < MIN_DOC_CHARS or not is_urdu(text):
        text = ""
    return text, (nbytes(raw), extracted, normalized, filtered, nbytes(text))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", choices=list(SOURCES))
    ap.add_argument("--max-mb", type=float, default=None, help="stop once this much clean text is written")
    ap.add_argument("--workers", type=int, default=max(1, os.cpu_count() - 1))
    args = ap.parse_args()

    reader, wiki = SOURCES[args.source]
    os.makedirs(OUT, exist_ok=True)
    limit = args.max_mb * 1e6 if args.max_mb else float("inf")
    steps = ["raw", "extracted", "normalized", "line_filtered", "doc_filtered"]
    stats = {"source": args.source, "docs_in": 0, "docs_out": 0, **{f"bytes_{s}": 0 for s in steps}}
    start = time.time()

    with open(os.path.join(OUT, f"{args.source}.txt"), "w", encoding="utf-8", newline="\n") as out, \
            Pool(args.workers) as pool:
        jobs = ((doc, wiki) for doc in reader())
        for text, sizes in pool.imap(process, jobs, chunksize=64):
            stats["docs_in"] += 1
            for s, n in zip(steps, sizes):
                stats[f"bytes_{s}"] += n
            if text:
                stats["docs_out"] += 1
                out.write(text + "\n" + EOT + "\n")
            if stats["docs_in"] % 50000 == 0:
                print(f"{args.source}: {stats['docs_in']:,} docs in, {stats['bytes_doc_filtered'] / 1e6:,.0f} MB kept, "
                      f"{time.time() - start:,.0f} s", flush=True)
            if stats["bytes_doc_filtered"] >= limit:
                stats["stopped_at_max_mb"] = args.max_mb
                pool.terminate()
                break

    stats["seconds"] = round(time.time() - start)
    with open(os.path.join(OUT, f"{args.source}.stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=1)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
