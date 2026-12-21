"""Automatic metrics on a model's generations (no judge needed).

- language consistency: share of answers in the expected language
  (translation: the target language), by script detection
- chrF++ (sacrebleu) for translation against the reference
- truncation rate (hit max_new_tokens) and repetition (share of repeated
  word 4-grams), two common failure modes of small models
- answer length

Usage:  python -m src.eval.metrics --label S1 [--label base ...]
"""
import argparse
from collections import defaultdict

from src.common.config import get, load_config
from src.common.io import read_jsonl, write_json
from src.common.langid import detect_language
from src.common.log import get_logger
from src.common.paths import repo_path

log = get_logger("metrics")


def repetition(text: str, n: int = 4) -> float:
    words = text.split()
    grams = [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]
    return 1 - len(set(grams)) / len(grams) if grams else 0.0


def group_key(item: dict) -> str:
    return f"{item['task']}/{item['lang']}"


def compute(items: list[dict], gens: dict) -> dict:
    from sacrebleu.metrics import CHRF

    chrf = CHRF(word_order=2)
    groups = defaultdict(list)
    per_item = []
    for it in items:
        g = gens[it["id"]]
        lang = detect_language(g["output"], min_letters=5)
        row = {"id": it["id"], "group": group_key(it), "task": it["task"],
               "detected_lang": lang, "lang_ok": lang == it["expected_lang"],
               "truncated": g["finish"] == "length", "repetition": round(repetition(g["output"]), 4),
               "words": len(g["output"].split())}
        if it["task"] == "translation":
            row["chrf"] = round(chrf.sentence_score(g["output"], [it["reference"]]).score, 2)
        per_item.append(row)
        groups[row["group"]].append(row)
        groups["all"].append(row)

    def summary(rows):
        s = {"n": len(rows),
             "language_consistency": round(sum(r["lang_ok"] for r in rows) / len(rows), 3),
             "truncated": round(sum(r["truncated"] for r in rows) / len(rows), 3),
             "repetition": round(sum(r["repetition"] for r in rows) / len(rows), 4),
             "mean_words": round(sum(r["words"] for r in rows) / len(rows), 1)}
        scored = [r["chrf"] for r in rows if "chrf" in r]
        if scored:
            s["chrf"] = round(sum(scored) / len(scored), 2)
        return s

    return {"groups": {k: summary(v) for k, v in sorted(groups.items())}, "items": per_item}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="configs/eval.yaml")
    p.add_argument("--label", action="append", required=True)
    p.add_argument("--gen-dir", default="results/generations")
    p.add_argument("--out-dir", default="results/metrics")
    args = p.parse_args()
    cfg = load_config(args.config)
    items = list(read_jsonl(repo_path(get(cfg, "eval_set.out"))))
    for label in args.label:
        gens = {g["id"]: g for g in read_jsonl(repo_path(args.gen_dir) / f"{label}.jsonl")}
        result = compute([it for it in items if it["id"] in gens], gens)
        result["label"] = label
        write_json(result, repo_path(args.out_dir) / f"{label}.json")
        a = result["groups"]["all"]
        log.info("%s: language consistency %.3f, truncated %.3f, chrF++ (translation) %s",
                 label, a["language_consistency"], a["truncated"],
                 result["groups"].get("translation/en-ur", {}).get("chrf"))


if __name__ == "__main__":
    main()
