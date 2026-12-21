"""Build the 60-prompt bilingual evaluation set (R7).

3 tasks x 2 languages x 10 prompts:
  QA             our own curated prompts (eval_sets/qa_curated.jsonl)
  summarisation  XL-Sum test articles (Urdu, English) with reference summaries
  translation    urdu-instruct test split, en->ur and ur->en, with references

Every item records the language the answer should be in (`expected_lang`),
which the language-consistency metric checks. Urdu text goes through the A1
normaliser, as the training data did.

Usage:  python -m src.eval.build_eval_set [--config configs/eval.yaml]
"""
import argparse
import random
from collections import Counter

from src.common.config import get, load_config
from src.common.io import read_jsonl, write_jsonl
from src.common.langid import detect_language
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.common.urdu import normalize_urdu

log = get_logger("build_eval_set")
XLSUM = "hf://datasets/csebuetnlp/xlsum@refs%2Fconvert%2Fparquet/{lang}/test/0000.parquet"
XLSUM_LANG = {"ur": "urdu", "en": "english"}


def norm(text: str, lang: str) -> str:
    return normalize_urdu(text) if lang == "ur" else text.strip()


def qa_items(cfg) -> list[dict]:
    items = []
    for row in read_jsonl(repo_path(get(cfg, "eval_set.qa_file"))):
        items.append({"id": row["id"], "task": "qa", "lang": row["lang"], "expected_lang": row["lang"],
                      "prompt": norm(row["prompt"], row["lang"]),
                      "reference": norm(row["reference"], row["lang"]),
                      "source": "curated", "meta": {"kind": row["kind"]}})
    return items


def summarization_items(cfg, rng) -> list[dict]:
    from datasets import load_dataset

    s = get(cfg, "eval_set.summarization")
    items = []
    for lang in ("ur", "en"):
        ds = load_dataset("parquet", data_files=XLSUM.format(lang=XLSUM_LANG[lang]), split="train",
                          streaming=True)  # streamed: no disk cache
        rows = [r for r in ds if s["min_chars"][lang] <= len(r["text"]) <= s["max_chars"][lang]
                and detect_language(r["text"]) == lang]
        for i, r in enumerate(rng.sample(rows, s["per_language"]), 1):
            text = norm(r["text"], lang)
            items.append({
                "id": f"sum-{lang}-{i:02d}", "task": "summarization", "lang": lang, "expected_lang": lang,
                "prompt": get(cfg, f"summarization_instruction.{lang}").format(text=text),
                "reference": norm(r["summary"], lang),
                "source": f"xlsum/{XLSUM_LANG[lang]}/test", "meta": {"xlsum_id": r["id"], "title": r["title"]}})
    return items


def translation_items(cfg, rng) -> list[dict]:
    from datasets import load_dataset

    t = get(cfg, "eval_set.translation")
    ds = load_dataset("large-traversaal/urdu-instruct", split="test", streaming=True)
    by_dir = {"en-ur": [], "ur-en": []}
    for r in ds:
        if r["category"] != "translation":
            continue
        out_lang = detect_language(r["output"], min_letters=5)
        direction = {"ur": "en-ur", "en": "ur-en"}.get(out_lang)
        if direction and len(r["output"].split()) >= t["min_source_words"]:
            by_dir[direction].append(r)
    items = []
    for direction, rows in by_dir.items():
        target = direction.split("-")[1]
        for i, r in enumerate(rng.sample(rows, t["per_direction"]), 1):
            items.append({
                "id": f"tr-{direction}-{i:02d}", "task": "translation", "lang": direction,
                "expected_lang": target,
                # the instruction mixes both scripts; normalise only the Urdu letters' variants
                "prompt": normalize_urdu(r["instruction"]),
                "reference": norm(r["output"], target),
                "source": "urdu-instruct/test", "meta": {}})
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/eval.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    setup_hf_home(cfg)
    rng = random.Random(cfg["seed"])

    items = qa_items(cfg) + summarization_items(cfg, rng) + translation_items(cfg, rng)
    ids = [it["id"] for it in items]
    assert len(ids) == len(set(ids)), "duplicate ids"
    write_jsonl(items, repo_path(get(cfg, "eval_set.out")))
    log.info("wrote %d items: %s", len(items), dict(Counter((it["task"], it["lang"]) for it in items)))


if __name__ == "__main__":
    main()
