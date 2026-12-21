"""Build the English replay buffer (R2) and the English held-out sets.

Streams FineWeb-Edu (sample-10BT) in shuffled order, so only what we keep is
downloaded. Outputs (data/cpt/english/):
  ppl_eval.jsonl  held-out English PPL set: measures forgetting (RQ1)
  val.jsonl       English validation set for CPT loss curves
  pool.jsonl      replay pool, random order
and results/m1/english_data.json.

Usage:  python -m src.data.build_replay [--config configs/cpt_data.yaml] [key=value ...]
"""
import argparse
import time

from tqdm import tqdm

from src.common.config import get, load_config, save_config
from src.common.io import write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.data.clean_cpt import CleanStats, clean_english
from src.data.cpt_common import count_tokens, length_summary, load_tokenizer, pool_targets, write_pool
from src.data.decontam import NgramIndex

log = get_logger("build_replay")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/cpt_data.yaml")
    parser.add_argument("overrides", nargs="*")
    args = parser.parse_args()

    cfg = load_config(args.config, args.overrides)
    setup_hf_home(cfg)
    from datasets import load_dataset

    tokenizer = load_tokenizer(cfg)
    e = get(cfg, "cpt_data.english")
    out = repo_path(get(cfg, "cpt_data.out_dir")) / "english"
    target = pool_targets(cfg)["english"]
    log.info("English pool target: %.1fM tokens", target / 1e6)

    stream = load_dataset(e["dataset"], name=e["config"], split=e["split"], streaming=True)
    stream = stream.shuffle(seed=cfg["seed"], buffer_size=e["shuffle_buffer"])

    stats = CleanStats()
    sets = {"ppl_eval": ([], []), "val": ([], []), "pool": ([], [])}
    totals = {name: 0 for name in sets}
    index, seen = None, set()
    dropped = {"eval_overlap": 0, "duplicate": 0}
    start = time.time()

    def phase():
        if len(sets["ppl_eval"][0]) < e["ppl_eval_docs"]:
            return "ppl_eval"
        if totals["val"] < e["val_max_tokens"]:
            return "val"
        return "pool"

    bar = tqdm(desc="streaming FineWeb-Edu", unit="doc", mininterval=5)
    for row in stream:
        bar.update()
        text = clean_english(row[e["text_field"]], stats, e["min_chars"], e["max_chars"])
        if text is None:
            continue
        key = hash(text)
        if key in seen:
            dropped["duplicate"] += 1
            continue
        seen.add(key)
        name = phase()
        if name == "pool":
            if index is None:  # eval sets are complete: index them once
                index = NgramIndex(get(cfg, "cpt_data.decontam_ngram"))
                index.add_all(sets["ppl_eval"][0] + sets["val"][0])
            if index.is_near_duplicate(text, get(cfg, "cpt_data.decontam_min_fraction")):
                dropped["eval_overlap"] += 1
                continue
        n = count_tokens(tokenizer, [text])[0]
        sets[name][0].append(text)
        sets[name][1].append(n)
        totals[name] += n + 1
        if name == "pool" and totals["pool"] >= target:
            break
    bar.close()

    report = {"settings": e, "seed": cfg["seed"], "target_pool_tokens": target,
              "cleaning": stats.as_dict(), "dropped_after_cleaning": dropped}
    for name, (texts, counts) in sets.items():
        write_pool(out / f"{name}.jsonl", texts, counts, f"en-{name}")
        report[name] = length_summary(counts)
        log.info("%s: %d docs, %.2fM tokens", name, len(texts), sum(counts) / 1e6)
    report["seconds"] = round(time.time() - start, 1)
    write_json(report, repo_path("results/m1/english_data.json"))
    save_config(cfg, out / "config.yaml")


if __name__ == "__main__":
    main()
