"""Measure how the Qwen2.5 tokenizer handles Urdu, and compare with our A1 BPE.

The numbers decide how many Qwen tokens our Urdu corpus holds (and so how much
CPT data we have), and go into the report as the "vocabulary" limitation.

Usage:
  python -m src.tools.measure_tokenizer                       # A1 val.txt
  python -m src.tools.measure_tokenizer --file other.txt --max-docs 2000
"""
import argparse
import time

from src.common.config import get, load_config
from src.common.io import iter_documents, read_json, write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home

log = get_logger("measure_tokenizer")


def measure(tokenizer, docs, batch_size=256) -> dict:
    n_docs = n_bytes = n_chars = n_words = n_tokens = 0
    batch = []

    def flush():
        nonlocal n_tokens
        enc = tokenizer(batch, add_special_tokens=False)["input_ids"]
        n_tokens += sum(len(ids) for ids in enc)
        batch.clear()

    for doc in docs:
        n_docs += 1
        n_bytes += len(doc.encode("utf-8"))
        n_chars += len(doc)
        n_words += len(doc.split())
        batch.append(doc)
        if len(batch) == batch_size:
            flush()
    if batch:
        flush()
    return {
        "documents": n_docs, "bytes": n_bytes, "chars": n_chars, "words": n_words,
        "tokens": n_tokens,
        "bytes_per_token": round(n_bytes / n_tokens, 3),
        "chars_per_token": round(n_chars / n_tokens, 3),
        "tokens_per_word": round(n_tokens / n_words, 3),
    }


def special_tokens(tokenizer) -> dict:
    names = ["<|endoftext|>", "<|im_start|>", "<|im_end|>"]
    return {
        "eos_token": tokenizer.eos_token,
        "pad_token": tokenizer.pad_token,
        "ids": {n: tokenizer.convert_tokens_to_ids(n) for n in names},
        "vocab_size": len(tokenizer),
        "has_chat_template": tokenizer.chat_template is not None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/base.yaml")
    parser.add_argument("--file", default=None, help="A1-format corpus file (default: A1 val.txt)")
    parser.add_argument("--max-docs", type=int, default=None)
    parser.add_argument("--out", default="results/m0/tokenizer_stats.json")
    args = parser.parse_args()

    cfg = load_config(args.config)
    setup_hf_home(cfg)
    from transformers import AutoTokenizer

    a1_clean = repo_path(get(cfg, "paths.a1_clean"))
    path = repo_path(args.file) if args.file else a1_clean / "val.txt"
    tokenizer = AutoTokenizer.from_pretrained(get(cfg, "models.base"))

    def docs():
        for i, doc in enumerate(iter_documents(path)):
            if args.max_docs is not None and i >= args.max_docs:
                return
            yield doc

    start = time.time()
    qwen = measure(tokenizer, docs())
    log.info("Qwen on %s: %s (%.1fs)", path.name, qwen, time.time() - start)

    result = {"file": str(path), "tokenizer": get(cfg, "models.base"), "qwen": qwen,
              "special_tokens": special_tokens(tokenizer)}

    # Our A1 tokenizer on the same split (its stats count separator lines too,
    # which is a <0.1% difference).
    a1_stats_path = a1_clean / f"{path.stem}.stats.json"
    if a1_stats_path.exists():
        a1 = read_json(a1_stats_path)
        result["a1_bpe"] = {k: a1[k] for k in ("tokens", "bytes_per_token", "tokens_per_word")}
        result["qwen_tokens_per_a1_token"] = round(a1["bytes_per_token"] / qwen["bytes_per_token"], 3)

    # How many Qwen tokens the full A1 training split holds.
    train_stats = a1_clean / "train.stats.json"
    if train_stats.exists():
        train_bytes = read_json(train_stats)["text_bytes"]
        result["a1_train_estimated_qwen_tokens"] = int(train_bytes / qwen["bytes_per_token"])

    write_json(result, repo_path(args.out))
    log.info("wrote %s", args.out)


if __name__ == "__main__":
    main()
