"""Encode a text file with the trained tokenizer into a flat uint16 NumPy file.

The file is cut into blocks at document boundaries; worker processes encode
the blocks (each with its own word cache) and the main process writes the ids
in order. Every block is decoded again and compared with the original text, so
the .bin file is checked to be lossless.

Usage:  python src/encode_corpus.py tokenizer/urdu_bpe.json data/clean/train.txt data/clean/train.bin
Read back with:  np.fromfile("train.bin", dtype=np.uint16)
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpe import EOT_ID, BPETokenizer  # noqa: E402
from train_tokenizer import read_blocks  # noqa: E402

MAX_CACHE = 1_000_000  # words per worker, to bound memory
_tok = None


def _init(path):
    global _tok
    _tok = BPETokenizer.load(path)


def encode_block(text):
    if len(_tok.cache) > MAX_CACHE:
        _tok.cache.clear()
    ids = _tok.encode(text)
    if _tok.decode(ids) != text:
        raise ValueError("round trip failed on a block")
    return np.array(ids, dtype=np.uint16), len(text.encode("utf-8")), len(text.split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tokenizer")
    ap.add_argument("text")
    ap.add_argument("out_bin")
    ap.add_argument("--workers", type=int, default=max(1, min(12, os.cpu_count() - 1)))
    args = ap.parse_args()

    assert BPETokenizer.load(args.tokenizer).vocab_size <= np.iinfo(np.uint16).max + 1
    start = time.time()
    tokens = n_bytes = words = docs = 0
    with open(args.out_bin, "wb") as out, Pool(args.workers, _init, (args.tokenizer,)) as pool:
        for i, (ids, b, w) in enumerate(pool.imap(encode_block, read_blocks(args.text))):
            ids.tofile(out)
            tokens += len(ids)
            n_bytes += b
            words += w
            docs += int((ids == EOT_ID).sum())
            if i % 10 == 0:
                print(f"  block {i}: {tokens:,} tokens, {n_bytes / 1e6:,.0f} MB, {time.time() - start:.0f} s", flush=True)

    stats = {
        "text": args.text, "bin": args.out_bin, "tokens": tokens, "documents": docs,
        "text_bytes": n_bytes, "words": words,
        "bytes_per_token": round(n_bytes / tokens, 3), "tokens_per_word": round(tokens / max(words, 1), 3),
        "seconds": round(time.time() - start, 1),
    }
    assert os.path.getsize(args.out_bin) == 2 * tokens
    with open(os.path.splitext(args.out_bin)[0] + ".stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=1)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
