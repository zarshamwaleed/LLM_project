"""Stage 2 of cleaning: deduplicate across all sources, then split by document.

Reads data/clean/stage1/<source>.txt in a fixed order (cleanest sources first,
so the copy that survives deduplication comes from the best source):
  1. exact duplicate documents are removed (BLAKE2b hash of the whole text);
  2. a line that appears in BOILERPLATE_DOCS or more documents (menus, share
     buttons, bylines, syndicated sentences) is kept only the first time;
  3. documents shorter than MIN_DOC_CHARS after step 2 are dropped;
  4. each document goes to train / val / test with probability 98 / 1 / 1,
     drawn from random.Random(SEED), so the split is reproducible.

Writes data/clean/{train,val,test}.txt with <|endoftext|> after each document,
and data/clean/corpus_stats.json for the data card.

Usage:  python clean/build_splits.py
"""
import hashlib
import json
import os
import random
import sys
from array import array

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_sources import EOT, MIN_DOC_CHARS, OUT as STAGE1  # noqa: E402
from sources import ROOT  # noqa: E402

ORDER = ["voa", "wikisource", "wikipedia", "ufal", "cc100"]
BOILERPLATE_DOCS = 3
SEED = 1234
SPLITS = [("train", 0.98), ("val", 0.99), ("test", 1.0)]
CLEAN = os.path.join(ROOT, "data", "clean")


def h64(text):
    return int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "little")


def documents(source):
    """Yield the documents of one stage-1 file."""
    path = os.path.join(STAGE1, f"{source}.txt")
    if not os.path.exists(path):
        print(f"warning: {path} missing, skipped")
        return
    doc = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line == EOT:
                yield "\n".join(doc)
                doc = []
            else:
                doc.append(line)


def nbytes(text):
    return len(text.encode("utf-8"))


def main():
    # Pass 1: find duplicate documents and count, for every line, the documents it is in.
    seen_docs = set()
    line_hashes = array("Q")
    for source in ORDER:
        for doc in documents(source):
            d = h64(doc)
            if d not in seen_docs:
                seen_docs.add(d)
                line_hashes.extend({h64(line) for line in doc.split("\n")})
        print(f"pass 1: {source} done, {len(seen_docs):,} unique docs, {len(line_hashes):,} line entries", flush=True)
    values, counts = np.unique(np.frombuffer(line_hashes, dtype=np.uint64), return_counts=True)
    boilerplate = set(values[counts >= BOILERPLATE_DOCS].tolist())
    del line_hashes, values, counts
    print(f"{len(boilerplate):,} lines appear in >= {BOILERPLATE_DOCS} documents", flush=True)

    # Pass 2: write the splits.
    rng = random.Random(SEED)
    emitted, kept_boilerplate = set(), set()
    outs = {name: open(os.path.join(CLEAN, f"{name}.txt"), "w", encoding="utf-8", newline="\n")
            for name, _ in SPLITS}
    vocab = set()
    per_source = {}
    totals = {name: {"docs": 0, "bytes": 0, "words": 0} for name, _ in SPLITS}
    for source in ORDER:
        s = per_source[source] = {"docs_in": 0, "bytes_in": 0, "dup_docs": 0, "dup_bytes": 0,
                                  "boilerplate_line_bytes": 0, "short_docs": 0, "short_bytes": 0,
                                  "docs_out": 0, "bytes_out": 0, "words_out": 0}
        for doc in documents(source):
            s["docs_in"] += 1
            s["bytes_in"] += nbytes(doc)
            d = h64(doc)
            if d in emitted:
                s["dup_docs"] += 1
                s["dup_bytes"] += nbytes(doc)
                continue
            emitted.add(d)
            lines = []
            for line in doc.split("\n"):
                h = h64(line)
                if h in boilerplate:
                    if h in kept_boilerplate:
                        s["boilerplate_line_bytes"] += nbytes(line) + 1
                        continue
                    kept_boilerplate.add(h)
                lines.append(line)
            doc = "\n".join(lines)
            if len(doc) < MIN_DOC_CHARS:
                s["short_docs"] += 1
                s["short_bytes"] += nbytes(doc)
                continue
            words = doc.split()
            vocab.update(words)
            r = rng.random()
            name = next(n for n, cut in SPLITS if r < cut)
            outs[name].write(doc + "\n" + EOT + "\n")
            totals[name]["docs"] += 1
            totals[name]["bytes"] += nbytes(doc)
            totals[name]["words"] += len(words)
            s["docs_out"] += 1
            s["bytes_out"] += nbytes(doc)
            s["words_out"] += len(words)
        print(f"pass 2: {source}: {json.dumps(s)}", flush=True)
    for f in outs.values():
        f.close()

    stats = {
        "seed": SEED,
        "boilerplate_min_docs": BOILERPLATE_DOCS,
        "per_source": per_source,
        "splits": totals,
        "total": {
            "docs": sum(t["docs"] for t in totals.values()),
            "bytes": sum(t["bytes"] for t in totals.values()),
            "words": sum(t["words"] for t in totals.values()),
            "unique_words": len(vocab),
        },
        "file_bytes": {name: os.path.getsize(os.path.join(CLEAN, f"{name}.txt")) for name, _ in SPLITS},
    }
    with open(os.path.join(CLEAN, "corpus_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=1)
    print(json.dumps(stats["total"], indent=1), json.dumps(stats["file_bytes"], indent=1))


if __name__ == "__main__":
    main()
