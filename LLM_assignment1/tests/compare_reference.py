"""Check that the fast trainer learns exactly the same merges as the reference trainer.

Takes the first ~1 MB of documents from a text file (default: train.txt), trains
both trainers to the same vocabulary size, and compares the merge lists.
Writes the sample and a JSON report to logs/.

Usage:  python tests/compare_reference.py [data/clean/train.txt] [--vocab-size 1257]
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
from bpe import EOT, BPETokenizer  # noqa: E402


def sample(path, n_bytes):
    docs, size = [], 0
    with open(path, encoding="utf-8") as f:
        doc = []
        for line in f:
            if line.rstrip("\n") == EOT:
                text = "".join(doc) + EOT + "\n"
                docs.append(text)
                size += len(text.encode("utf-8"))
                doc = []
                if size >= n_bytes:
                    break
            else:
                doc.append(line)
    return "".join(docs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=os.path.join(ROOT, "data", "clean", "train.txt"))
    ap.add_argument("--vocab-size", type=int, default=1257, help="257 + number of merges to compare")
    ap.add_argument("--mb", type=float, default=1.0)
    args = ap.parse_args()

    text = sample(args.path, int(args.mb * 1e6))
    with open(os.path.join(ROOT, "logs", "sample_1mb.txt"), "w", encoding="utf-8", newline="") as f:
        f.write(text)

    t0 = time.time()
    fast = BPETokenizer().train(text, args.vocab_size)
    t1 = time.time()
    ref = BPETokenizer().train_reference(text, args.vocab_size, verbose=True)
    t2 = time.time()

    first_diff = next((i for i, (a, b) in enumerate(zip(fast.merges, ref.merges)) if a != b), None)
    report = {
        "sample_bytes": len(text.encode("utf-8")),
        "merges_compared": len(ref.merges),
        "identical": fast.merges == ref.merges,
        "first_difference": first_diff,
        "fast_seconds": round(t1 - t0, 2),
        "reference_seconds": round(t2 - t1, 2),
        "speedup": round((t2 - t1) / max(t1 - t0, 1e-9), 1),
        "roundtrip_ok": fast.decode(fast.encode(text)) == text,
    }
    with open(os.path.join(ROOT, "logs", "reference_check.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))
    sys.exit(0 if report["identical"] else 1)


if __name__ == "__main__":
    main()
