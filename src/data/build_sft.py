"""Build the bilingual SFT dataset (R3) in chat format.

Sources (see configs/sft_data.yaml): Urdu-written instructions (urdu-instruct,
Aya), Alpaca in both languages (one parallel dataset, disjoint rows per use),
Dolly and No Robots (English), XL-Sum summarisation (both languages), and
translation pairs in both directions.

Every example is checked for:
  - language: the prompt and the answer must be in the expected language
    (translation: source and target side), so the model learns to answer in
    the language it was asked in
  - length: whole conversation <= max_tokens with the Qwen chat template
  - duplicates: normalised prompt text
  - contamination: shared 13-gram with any evaluation prompt/reference, or an
    evaluation translation sentence appearing verbatim
Urdu text goes through the A1 normaliser, like the CPT data.

Outputs: data/sft/{train,val}.jsonl ({"id","source","task","lang","messages"}),
results/m2/sft_data.json (statistics), results/m2/samples.md (spot check).

Usage:  python -m src.data.build_sft [--config configs/sft_data.yaml] [key=value ...]
"""
import argparse
import random
import re
from collections import Counter, defaultdict

from src.common.config import get, load_config, save_config
from src.common.io import read_jsonl, write_json, write_jsonl
from src.common.langid import arabic_ratio, detect_language
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.common.urdu import normalize_urdu
from src.data.cpt_common import length_summary, load_tokenizer
from src.data.decontam import NgramIndex

log = get_logger("build_sft")
XLSUM = "hf://datasets/csebuetnlp/xlsum@refs%2Fconvert%2Fparquet/{lang}/train/*.parquet"
QUOTED = re.compile(r"['\"‘’“”](.+?)['\"‘’“”]", re.S)


def nz(text: str) -> str:
    """Normalise text that contains Urdu; leave pure English formatting alone."""
    text = (text or "").strip()
    return normalize_urdu(text) if arabic_ratio(text) > 0 else text


def lang_ok(text: str, want: str) -> bool:
    got = detect_language(text, min_letters=5)
    return got == want or got == "unknown"  # unknown: a number, a single short word


class Collector:
    """Accepts examples into capped buckets and counts why others were rejected."""

    def __init__(self, cfg, tokenizer, caps: dict):
        self.cfg, self.tok, self.caps = cfg, tokenizer, caps
        self.system = get(cfg, "chat.system_prompt").strip()
        self.max_tokens = get(cfg, "sft_data.max_tokens")
        self.min_resp = get(cfg, "sft_data.min_response_chars")
        self.kept = defaultdict(list)
        self.rejected = defaultdict(Counter)
        self.seen = set()
        self._load_eval()

    def _load_eval(self):
        path = repo_path(get(self.cfg, "sft_data.eval_set"))
        self.index, self.eval_sentences = NgramIndex(13), set()
        if not path.exists():
            log.warning("%s missing: SFT data is NOT decontaminated (build M3's eval set first)", path)
            return
        for item in read_jsonl(path):
            self.index.add_all([item["prompt"], item["reference"]])
            if item["task"] == "translation":
                for s in QUOTED.findall(item["prompt"]) + [item["reference"]]:
                    if len(s) >= 20:
                        self.eval_sentences.add(s.strip())

    def full(self, bucket: str) -> bool:
        return len(self.kept[bucket]) >= self.caps[bucket]

    def offer(self, bucket: str, source: str, task: str, lang: str, turns: list[dict],
              prompt_lang: str | None, answer_lang: str | None) -> bool:
        if self.full(bucket):
            return False
        rej = self.rejected[bucket]
        turns = [{"role": t["role"], "content": nz(t["content"])} for t in turns]
        if not turns or turns[0]["role"] != "user" or turns[-1]["role"] != "assistant":
            rej["bad_turns"] += 1
            return False
        if any(len(t["content"]) < self.min_resp for t in turns):
            rej["empty"] += 1
            return False
        users = [t["content"] for t in turns if t["role"] == "user"]
        answers = [t["content"] for t in turns if t["role"] == "assistant"]
        if prompt_lang and not all(lang_ok(u, prompt_lang) for u in users):
            rej["prompt_language"] += 1
            return False
        if answer_lang and not all(lang_ok(a, answer_lang) for a in answers):
            rej["answer_language"] += 1
            return False
        key = re.sub(r"\s+", " ", users[0].lower())
        if key in self.seen:
            rej["duplicate"] += 1
            return False
        joined = "\n".join(t["content"] for t in turns)
        if self.index.overlaps(joined) or any(s in joined for s in self.eval_sentences):
            rej["eval_contamination"] += 1
            return False
        messages = [{"role": "system", "content": self.system}] + turns
        text = self.tok.apply_chat_template(messages, tokenize=False)
        n_tokens = len(self.tok(text, add_special_tokens=False)["input_ids"])
        if n_tokens > self.max_tokens:
            rej["too_long"] += 1
            return False
        self.seen.add(key)
        self.kept[bucket].append({"source": source, "task": task, "lang": lang,
                                  "messages": messages, "n_tokens": n_tokens})
        return True


def single(prompt: str, answer: str) -> list[dict]:
    return [{"role": "user", "content": prompt}, {"role": "assistant", "content": answer}]


def stream(repo, split="train", name=None, data_files=None, shuffle_seed=None, buffer=5000):
    from datasets import load_dataset

    if data_files:
        ds = load_dataset("parquet", data_files=data_files, split="train", streaming=True)
    else:
        ds = load_dataset(repo, name=name, split=split, streaming=True)
    return ds.shuffle(seed=shuffle_seed, buffer_size=buffer) if shuffle_seed is not None else ds


# ---------------------------------------------------------------- sources
def add_urdu_instruct(col: Collector, rng):
    rows = list(stream("large-traversaal/urdu-instruct"))
    rng.shuffle(rows)
    for r in rows:
        if r["category"] == "translation":
            target = detect_language(r["output"], min_letters=5)
            if target not in ("ur", "en"):
                col.rejected["urdu_instruct/translation"]["answer_language"] += 1
                continue
            direction = "en-ur" if target == "ur" else "ur-en"
            col.offer("urdu_instruct/translation", "urdu-instruct", "translation", direction,
                      single(r["instruction"], r["output"]), None, target)
        else:
            answer = r["output"]
            if r["category"] == "reasoning":  # English labels inside Urdu answers -> Urdu labels
                answer = answer.replace("Reasoning:", "وضاحت:").replace("Answer:", "جواب:")
            col.offer("urdu_instruct/general", "urdu-instruct", r["category"], "ur",
                      single(r["instruction"], answer), "ur", "ur")


def add_aya_urdu(col: Collector, rng):
    rows = [r for r in stream("CohereLabs/aya_dataset") if r["language"] == "Urdu"]
    rng.shuffle(rows)
    for r in rows:
        col.offer("aya_urdu", "aya_dataset", "general", "ur", single(r["inputs"], r["targets"]), "ur", "ur")


def alpaca_prompt(instruction: str, inp: str) -> str:
    return f"{instruction.strip()}\n\n{inp.strip()}" if inp and inp.strip() else instruction.strip()


def add_alpaca_parallel(col: Collector, rng, cfg):
    s = get(cfg, "sft_data.sources.alpaca_parallel")
    templates = get(cfg, "sft_data.templates.translation")
    rows = list(stream("Telugu-LLM-Labs/urdu_alpaca_yahma_cleaned_filtered"))
    rng.shuffle(rows)
    it = iter(rows)  # one iterator: each row is used for at most one bucket
    for r in it:
        if col.full("alpaca/urdu"):
            break
        col.offer("alpaca/urdu", "alpaca-urdu", "general", "ur",
                  single(alpaca_prompt(r["urdu_instruction"], r["urdu_input"]), r["urdu_output"]), "ur", "ur")
    for r in it:
        if col.full("alpaca/english"):
            break
        col.offer("alpaca/english", "alpaca-en", "general", "en",
                  single(alpaca_prompt(r["instruction"], r["input"]), r["output"]), "en", "en")
    for r in it:
        if col.full("alpaca/translation"):
            break
        use_output = 20 <= len(r["output"]) <= s["translation_max_chars"]
        en, ur = (r["output"], r["urdu_output"]) if use_output else (r["instruction"], r["urdu_instruction"])
        if not lang_ok(en, "en") or not lang_ok(ur, "ur"):
            col.rejected["alpaca/translation"]["answer_language"] += 1
            continue
        direction = rng.choice(["en-ur", "ur-en"])
        src, tgt, target = (en, ur, "ur") if direction == "en-ur" else (ur, en, "en")
        prompt = rng.choice(templates[direction]).format(src=nz(src))
        col.offer("alpaca/translation", "alpaca-parallel", "translation", direction,
                  single(prompt, tgt), None, target)


def add_dolly(col: Collector, rng):
    rows = list(stream("databricks/databricks-dolly-15k"))
    rng.shuffle(rows)
    for r in rows:
        prompt = f"{r['instruction'].strip()}\n\n{r['context'].strip()}" if r["context"].strip() else r["instruction"]
        col.offer("dolly", "dolly-15k", r["category"], "en", single(prompt, r["response"]), "en", "en")


def add_no_robots(col: Collector, rng):
    rows = list(stream("HuggingFaceH4/no_robots"))
    rng.shuffle(rows)
    for r in rows:
        turns = [m for m in r["messages"] if m["role"] in ("user", "assistant")]
        col.offer("no_robots", "no_robots", r["category"].lower(), "en", turns, "en", "en")


def add_xlsum(col: Collector, rng, cfg):
    s = get(cfg, "sft_data.sources.xlsum")
    templates = get(cfg, "sft_data.templates.summarization")
    for lang, name in (("ur", "urdu"), ("en", "english")):
        bucket = f"xlsum/{name}"
        lo, hi = s["chars"][lang]
        for r in stream(None, data_files=XLSUM.format(lang=name), shuffle_seed=rng.randrange(10**6)):
            if col.full(bucket):
                break
            if not lo <= len(r["text"]) <= hi:
                continue
            prompt = rng.choice(templates[lang]).format(text=nz(r["text"]))
            col.offer(bucket, "xlsum", "summarization", lang, single(prompt, r["summary"]), lang, lang)


# ---------------------------------------------------------------- main
def caps_from(cfg) -> dict:
    s = get(cfg, "sft_data.sources")
    return {
        "urdu_instruct/general": s["urdu_instruct"]["general_max"],
        "urdu_instruct/translation": s["urdu_instruct"]["translation_max"],
        "aya_urdu": s["aya_urdu"]["max"],
        "alpaca/urdu": s["alpaca_parallel"]["urdu_max"],
        "alpaca/english": s["alpaca_parallel"]["english_max"],
        "alpaca/translation": s["alpaca_parallel"]["translation_max"],
        "dolly": s["dolly"]["max"],
        "no_robots": s["no_robots"]["max"],
        "xlsum/urdu": s["xlsum"]["urdu_max"],
        "xlsum/english": s["xlsum"]["english_max"],
    }


def samples_markdown(examples_by_bucket: dict, per_bucket: int, rng) -> str:
    lines = ["# SFT data spot check\n"]
    for bucket, rows in examples_by_bucket.items():
        lines.append(f"## {bucket}\n")
        for ex in rng.sample(rows, min(per_bucket, len(rows))):
            for m in ex["messages"][1:]:
                text = m["content"] if len(m["content"]) < 600 else m["content"][:600] + " [...]"
                lines.append(f"**{m['role']}:** {text}\n")
            lines.append("---\n")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/sft_data.yaml")
    parser.add_argument("overrides", nargs="*")
    args = parser.parse_args()

    cfg = load_config(args.config, args.overrides)
    setup_hf_home(cfg)
    rng = random.Random(cfg["seed"])
    col = Collector(cfg, load_tokenizer(cfg), caps_from(cfg))

    for name, fn in [("urdu-instruct", lambda: add_urdu_instruct(col, rng)),
                     ("aya", lambda: add_aya_urdu(col, rng)),
                     ("alpaca-parallel", lambda: add_alpaca_parallel(col, rng, cfg)),
                     ("dolly", lambda: add_dolly(col, rng)),
                     ("no_robots", lambda: add_no_robots(col, rng)),
                     ("xlsum", lambda: add_xlsum(col, rng, cfg))]:
        fn()
        log.info("%s done: %s", name, {b: len(v) for b, v in col.kept.items()})

    examples = [ex for rows in col.kept.values() for ex in rows]
    rng.shuffle(examples)
    for i, ex in enumerate(examples):
        ex["id"] = f"sft-{i:06d}"
    n_val = int(len(examples) * get(cfg, "sft_data.val_fraction"))
    splits = {"val": examples[:n_val], "train": examples[n_val:]}

    out = repo_path(get(cfg, "sft_data.out_dir"))
    for name, rows in splits.items():
        write_jsonl(({k: ex[k] for k in ("id", "source", "task", "lang", "messages")} for ex in rows),
                    out / f"{name}.jsonl")
    save_config(cfg, out / "config.yaml")

    lang_group = Counter("translation" if "-" in ex["lang"] else ex["lang"] for ex in examples)
    report = {
        "total": len(examples), "train": len(splits["train"]), "val": len(splits["val"]),
        "by_language": dict(lang_group),
        "share": {k: round(v / len(examples), 3) for k, v in lang_group.items()},
        "by_task_and_lang": {f"{t}/{l}": n for (t, l), n in
                             sorted(Counter((ex["task"], ex["lang"]) for ex in examples).items())},
        "buckets": {b: {"cap": col.caps[b], "kept": len(col.kept[b]),
                        "rejected": dict(col.rejected[b]),
                        "tokens": length_summary([ex["n_tokens"] for ex in col.kept[b]])}
                    for b in col.caps},
        "tokens": length_summary([ex["n_tokens"] for ex in examples]),
        "decontaminated_against": get(cfg, "sft_data.eval_set"),
    }
    write_json(report, repo_path("results/m2/sft_data.json"))
    md = samples_markdown(col.kept, 3, random.Random(cfg["seed"] + 1))
    path = repo_path("results/m2/samples.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(md, encoding="utf-8", newline="\n")
    log.info("total %d (train %d, val %d), shares %s", len(examples), len(splits["train"]),
             len(splits["val"]), report["share"])


if __name__ == "__main__":
    main()
