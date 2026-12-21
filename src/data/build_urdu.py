"""Build the Urdu CPT data from the Assignment 1 corpus.

Outputs (data/cpt/urdu/):
  ppl_eval.jsonl  held-out PPL set (R6): documents sampled from A1 test.txt
  val.jsonl       CPT validation set: documents sampled from A1 val.txt
  pool.jsonl      training pool: random sample of A1 train.txt, in random order
and results/m1/urdu_data.json with the per-step cleaning statistics.

A1's train.txt is ordered by source (VOA, Wikisource, Wikipedia, UFAL, CC-100),
so the pool is drawn with a per-document coin flip over the whole file, never
as a prefix. Pool documents that share a 13-word n-gram with an evaluation
document, or that duplicate another pool document, are dropped.

Usage:  python -m src.data.build_urdu [--config configs/cpt_data.yaml] [key=value ...]
"""
import argparse
import random
import time

from tqdm import tqdm

from src.common.config import get, load_config, save_config
from src.common.io import iter_documents, read_json, write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.data.clean_cpt import CleanStats, clean_urdu
from src.data.cpt_common import (count_tokens, length_summary, load_tokenizer, pool_targets,
                                 take_until, write_pool)
from src.data.decontam import NgramIndex

log = get_logger("build_urdu")


def sample_eval(path, rng, cfg, tokenizer, max_docs=None, max_tokens=None):
    """Clean documents of an A1 split in random order until a doc or token cap is hit."""
    docs = list(iter_documents(path))
    rng.shuffle(docs)
    stats, texts, counts = CleanStats(), [], []
    min_chars, min_ar = get(cfg, "cpt_data.urdu.min_chars"), get(cfg, "cpt_data.urdu.min_arabic_ratio")
    total = 0
    for doc in docs:
        text = clean_urdu(doc, stats, min_chars, min_ar)
        if text is None:
            continue
        n = count_tokens(tokenizer, [text])[0]
        texts.append(text)
        counts.append(n)
        total += n + 1
        if (max_docs and len(texts) >= max_docs) or (max_tokens and total >= max_tokens):
            break
    return texts, counts, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/cpt_data.yaml")
    parser.add_argument("overrides", nargs="*")
    args = parser.parse_args()

    cfg = load_config(args.config, args.overrides)
    setup_hf_home(cfg)
    tokenizer = load_tokenizer(cfg)
    seed = cfg["seed"]
    a1 = repo_path(get(cfg, "paths.a1_clean"))
    out = repo_path(get(cfg, "cpt_data.out_dir")) / "urdu"
    u = get(cfg, "cpt_data.urdu")
    report = {"settings": u, "seed": seed}
    start = time.time()

    # 1. Held-out PPL set and validation set.
    ppl, ppl_n, ppl_stats = sample_eval(a1 / "test.txt", random.Random(seed), cfg, tokenizer,
                                        max_docs=u["ppl_eval_docs"])
    write_pool(out / "ppl_eval.jsonl", ppl, ppl_n, "ur-ppl")
    val, val_n, val_stats = sample_eval(a1 / "val.txt", random.Random(seed + 1), cfg, tokenizer,
                                        max_tokens=u["val_max_tokens"])
    write_pool(out / "val.jsonl", val, val_n, "ur-val")
    report["ppl_eval"] = {"source": "A1 test.txt", "cleaning": ppl_stats.as_dict(), **length_summary(ppl_n)}
    report["val"] = {"source": "A1 val.txt", "cleaning": val_stats.as_dict(), **length_summary(val_n)}
    log.info("ppl_eval: %d docs, %d tokens; val: %d docs, %d tokens",
             len(ppl), sum(ppl_n), len(val), sum(val_n))

    # 2. Training pool.
    target = pool_targets(cfg)["urdu"]
    bpt = read_json(repo_path("results/m0/tokenizer_stats.json"))["qwen"]["bytes_per_token"]
    train_stats = read_json(a1 / "train.stats.json")
    keep_p = min(1.0, u["sample_margin"] * target * bpt / train_stats["text_bytes"])
    log.info("pool target %.1fM tokens -> keep probability %.4f", target / 1e6, keep_p)

    index = NgramIndex(get(cfg, "cpt_data.decontam_ngram")).add_all(ppl + val)
    rng = random.Random(seed + 2)
    stats, kept, seen = CleanStats(), [], set()
    dropped = {"eval_overlap": 0, "duplicate": 0}
    for doc in tqdm(iter_documents(a1 / "train.txt"), total=train_stats["documents"],
                    desc="sampling train.txt", mininterval=5):
        if rng.random() >= keep_p:
            continue
        text = clean_urdu(doc, stats, u["min_chars"], u["min_arabic_ratio"])
        if text is None:
            continue
        key = hash(text)
        if key in seen:
            dropped["duplicate"] += 1
            continue
        seen.add(key)
        if index.is_near_duplicate(text, get(cfg, "cpt_data.decontam_min_fraction")):
            dropped["eval_overlap"] += 1
            continue
        kept.append(text)

    rng.shuffle(kept)
    counts = count_tokens(tokenizer, kept)
    sampled_tokens = sum(counts) + len(counts)
    pool, pool_n = take_until(kept, counts, target)
    if sum(pool_n) + len(pool_n) < target:
        log.warning("pool has %.1fM tokens, below the %.1fM target; raise sample_margin",
                    (sum(pool_n) + len(pool_n)) / 1e6, target / 1e6)
    write_pool(out / "pool.jsonl", pool, pool_n, "ur-pool")
    report["pool"] = {
        "source": "A1 train.txt", "target_tokens": target, "keep_probability": round(keep_p, 5),
        "cleaning": stats.as_dict(), "dropped_after_cleaning": dropped,
        "sampled_tokens_before_trim": sampled_tokens, **length_summary(pool_n),
    }
    report["seconds"] = round(time.time() - start, 1)
    write_json(report, repo_path("results/m1/urdu_data.json"))
    save_config(cfg, out / "config.yaml")
    log.info("pool: %d docs, %.1fM tokens; dropped %s; %.0fs",
             len(pool), sum(pool_n) / 1e6, dropped, report["seconds"])


if __name__ == "__main__":
    main()
