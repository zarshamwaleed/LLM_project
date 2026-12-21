"""Train the Urdu BPE tokenizer on train.txt (Part B).

1. Count words: the file is read in blocks that end at a document boundary,
   and worker processes pre-tokenise the blocks and count words in parallel.
2. Train with BPETokenizer.train_from_counts (the fast trainer) to vocab_size.
3. Save the tokenizer (all merges in order) and a log with the wall-clock time.

Usage:  python src/train_tokenizer.py data/clean/train.txt tokenizer/urdu_bpe.json --vocab-size 50000
"""
import argparse
import json
import os
import platform
import sys
import time
from collections import Counter
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpe import EOT, BPETokenizer, count_words  # noqa: E402

BLOCK_CHARS = 8_000_000


def read_blocks(path, block_chars=BLOCK_CHARS):
    """Yield pieces of the file that end right after an <|endoftext|>, so no word is cut."""
    with open(path, encoding="utf-8", newline="") as f:
        rest = ""
        while True:
            data = f.read(block_chars)
            if not data:
                break
            data = rest + data
            cut = data.rfind(EOT)
            if cut < 0:
                rest = data
                continue
            cut += len(EOT)
            yield data[:cut]
            rest = data[cut:]
        if rest:
            yield rest


def count_file(path, workers):
    counts = Counter()
    with Pool(workers) as pool:
        for i, part in enumerate(pool.imap_unordered(count_words, read_blocks(path))):
            counts.update(part)
            if i % 10 == 0:
                print(f"  counted block {i}, {len(counts):,} distinct words so far", flush=True)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("train_txt")
    ap.add_argument("out_json")
    ap.add_argument("--vocab-size", type=int, default=50_000)
    ap.add_argument("--workers", type=int, default=max(1, os.cpu_count() - 1))
    args = ap.parse_args()

    t0 = time.time()
    counts = count_file(args.train_txt, args.workers)
    t1 = time.time()
    print(f"{sum(counts.values()):,} words, {len(counts):,} distinct, counted in {t1 - t0:.0f} s", flush=True)

    tok = BPETokenizer().train_from_counts(counts, args.vocab_size, verbose=True)
    t2 = time.time()
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    tok.save(args.out_json)
    assert len(tok.merges) == args.vocab_size - 257, f"only {len(tok.merges)} merges learned"

    log = {
        "train_txt": args.train_txt,
        "train_bytes": os.path.getsize(args.train_txt),
        "words": sum(counts.values()),
        "distinct_words": len(counts),
        "vocab_size": tok.vocab_size,
        "merges": len(tok.merges),
        "count_seconds": round(t1 - t0, 1),
        "merge_seconds": round(t2 - t1, 1),
        "total_seconds": round(t2 - t0, 1),
        "workers": args.workers,
        "machine": {"cpu": platform.processor(), "cores": os.cpu_count(), "os": platform.platform(),
                    "python": platform.python_version()},
    }
    with open(os.path.splitext(args.out_json)[0] + ".train_log.json", "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1)
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
