"""LLM-as-a-Judge for the bilingual evaluation set (R7, RQ2).

Two modes:
  score     rate each answer of one model 1-5 on four criteria + overall
  pairwise  compare two models' answers to the same prompt; A/B order is
            randomised per item (seeded) to cancel position bias, and the
            verdict is mapped back to model names

The judge sees the prompt, the reference answer (if any) and the response, and
returns JSON that matches a fixed schema (structured outputs), so every
verdict parses. Each verdict is cached in a JSONL file keyed by item id, so a
rerun only calls the API for missing items.

Default judge: Anthropic `claude-opus-5-5` (strong in Urdu). Credentials:
`ant auth login`, or set ANTHROPIC_API_KEY. Another provider can be added by
writing a function with the same signature as `call_anthropic`.

Usage:
  python -m src.eval.judge score --label S1
  python -m src.eval.judge pairwise --a S1 --b S2
"""
import argparse
import json
import random
from collections import defaultdict

from src.common.config import get, load_config
from src.common.io import read_jsonl, write_json
from src.common.log import get_logger
from src.common.paths import repo_path

log = get_logger("judge")
DEFAULT_JUDGE = "claude-opus-5-5"
CRITERIA = ["correctness", "fluency", "language_consistency", "instruction_following", "overall"]
SCORE = {"type": "integer", "enum": [1, 2, 3, 4, 5]}
SCORE_SCHEMA = {
    "type": "object",
    "properties": {"reasoning": {"type": "string"}, **{c: SCORE for c in CRITERIA}},
    "required": ["reasoning", *CRITERIA],
    "additionalProperties": False,
}
PAIR_SCHEMA = {
    "type": "object",
    "properties": {"reasoning": {"type": "string"}, "winner": {"type": "string", "enum": ["A", "B", "tie"]}},
    "required": ["reasoning", "winner"],
    "additionalProperties": False,
}

SYSTEM = """You evaluate answers written by small bilingual (Urdu-English) language models.
You read Urdu and English fluently. Judge only the response; the reference answer
shows what a good answer contains but other correct wordings are equally good.

Expected answer language: an Urdu prompt needs an Urdu answer, an English prompt an
English answer; a translation task needs the target language. Urdu written in Latin
script (Roman Urdu) or a switch into the other language counts as the wrong language.

Task-specific notes:
- qa: factual accuracy matters most; penalise invented facts (hallucinations).
- summarization: the summary must be faithful to the article (no added facts), short, and cover the main point.
- translation: meaning must be preserved completely; judge the target-language fluency.

Keep the reasoning to two or three sentences."""

SCORE_RUBRIC = """Score the response on each criterion from 1 (very poor) to 5 (excellent):
- correctness: factually right / faithful to the source / meaning preserved
- fluency: grammatical, natural text in the answer language
- language_consistency: written entirely in the expected answer language ({expected})
- instruction_following: does what was asked (task, length, format)
- overall: your overall judgement of answer quality

## Task: {task}
## Prompt
{prompt}

## Reference answer
{reference}

## Response to evaluate
{response}"""

PAIR_RUBRIC = """Two models answered the same prompt. Decide which response is better overall
(correctness first, then expected language ({expected}), fluency and instruction following).
Answer "tie" only if they are equally good or equally bad. Ignore length unless it hurts quality.

## Task: {task}
## Prompt
{prompt}

## Reference answer
{reference}

## Response A
{a}

## Response B
{b}"""


def call_anthropic(model: str, system: str, user: str, schema: dict) -> dict:
    import anthropic

    client = call_anthropic.client = getattr(call_anthropic, "client", None) or anthropic.Anthropic()
    response = client.beta.messages.create(
        model=model,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # if the judge model declines, the API retries on a fallback model
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"judge refused: {response.stop_details}")
    text = next(b.text for b in response.content if b.type == "text")
    verdict = json.loads(text)
    verdict["_judge_model"] = response.model
    verdict["_usage"] = {"input": response.usage.input_tokens, "output": response.usage.output_tokens}
    return verdict


def load_cache(path) -> dict:
    return {row["id"]: row for row in read_jsonl(path)} if path.exists() else {}


def append(path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def generations(gen_dir, label: str) -> dict:
    return {g["id"]: g["output"] for g in read_jsonl(repo_path(gen_dir) / f"{label}.jsonl")}


def run_score(items, gens, judge_model, cache_path) -> list[dict]:
    cache = load_cache(cache_path)
    for it in items:
        if it["id"] in cache:
            continue
        user = SCORE_RUBRIC.format(task=it["task"], prompt=it["prompt"], reference=it["reference"] or "(none)",
                                   expected=it["expected_lang"], response=gens[it["id"]] or "(empty)")
        verdict = call_anthropic(judge_model, SYSTEM, user, SCORE_SCHEMA)
        cache[it["id"]] = row = {"id": it["id"], **verdict}
        append(cache_path, row)
        log.info("%s overall=%d", it["id"], verdict["overall"])
    return [cache[it["id"]] for it in items]


def map_winner(shown: str, swapped: bool, a: str, b: str) -> str:
    """Translate the judge's 'A'/'B'/'tie' back to model labels. When swapped, b was shown as A."""
    if shown == "tie":
        return "tie"
    shown_a, shown_b = (b, a) if swapped else (a, b)
    return shown_a if shown == "A" else shown_b


def run_pairwise(items, gens_a, gens_b, a, b, judge_model, cache_path, seed) -> list[dict]:
    cache = load_cache(cache_path)
    for it in items:
        if it["id"] in cache:
            continue
        swap = random.Random(f"{seed}-{it['id']}").random() < 0.5
        first, second = (gens_b, gens_a) if swap else (gens_a, gens_b)
        user = PAIR_RUBRIC.format(task=it["task"], prompt=it["prompt"], reference=it["reference"] or "(none)",
                                  expected=it["expected_lang"], a=first[it["id"]] or "(empty)",
                                  b=second[it["id"]] or "(empty)")
        verdict = call_anthropic(judge_model, SYSTEM, user, PAIR_SCHEMA)
        shown = verdict["winner"]
        winner = map_winner(shown, swap, a, b)
        cache[it["id"]] = row = {"id": it["id"], "winner": winner, "shown_winner": shown, "swapped": swap,
                                 "reasoning": verdict["reasoning"], "_judge_model": verdict["_judge_model"],
                                 "_usage": verdict["_usage"]}
        append(cache_path, row)
        log.info("%s winner=%s", it["id"], winner)
    return [cache[it["id"]] for it in items]


def summarise_scores(items, verdicts) -> dict:
    groups = defaultdict(list)
    for it, v in zip(items, verdicts):
        for key in ("all", f"{it['task']}/{it['lang']}", f"task/{it['task']}"):
            groups[key].append(v)
    return {k: {"n": len(vs), **{c: round(sum(v[c] for v in vs) / len(vs), 3) for c in CRITERIA}}
            for k, vs in sorted(groups.items())}


def summarise_pairs(items, verdicts, a, b) -> dict:
    groups = defaultdict(list)
    for it, v in zip(items, verdicts):
        for key in ("all", f"{it['task']}/{it['lang']}"):
            groups[key].append(v["winner"])
    out = {}
    for k, ws in sorted(groups.items()):
        n = len(ws)
        out[k] = {"n": n, f"{a}_wins": ws.count(a), f"{b}_wins": ws.count(b), "ties": ws.count("tie"),
                  f"{a}_win_rate": round((ws.count(a) + 0.5 * ws.count("tie")) / n, 3)}
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("mode", choices=["score", "pairwise"])
    p.add_argument("--config", default="configs/eval.yaml")
    p.add_argument("--label", help="model label (score mode)")
    p.add_argument("--a", help="first model label (pairwise)")
    p.add_argument("--b", help="second model label (pairwise)")
    p.add_argument("--judge-model", default=DEFAULT_JUDGE)
    p.add_argument("--gen-dir", default="results/generations")
    p.add_argument("--out-dir", default="results/judge")
    args = p.parse_args()

    cfg = load_config(args.config)
    items = list(read_jsonl(repo_path(get(cfg, "eval_set.out"))))
    out = repo_path(args.out_dir) / args.judge_model
    if args.mode == "score":
        gens = generations(args.gen_dir, args.label)
        verdicts = run_score(items, gens, args.judge_model, out / f"score_{args.label}.jsonl")
        summary = summarise_scores(items, verdicts)
        write_json({"label": args.label, "judge": args.judge_model, "summary": summary},
                   out / f"score_{args.label}.summary.json")
        log.info("%s overall %.2f", args.label, summary["all"]["overall"])
    else:
        gens_a, gens_b = generations(args.gen_dir, args.a), generations(args.gen_dir, args.b)
        verdicts = run_pairwise(items, gens_a, gens_b, args.a, args.b, args.judge_model,
                                out / f"pair_{args.a}_vs_{args.b}.jsonl", cfg["seed"])
        summary = summarise_pairs(items, verdicts, args.a, args.b)
        write_json({"a": args.a, "b": args.b, "judge": args.judge_model, "summary": summary},
                   out / f"pair_{args.a}_vs_{args.b}.summary.json")
        log.info("%s vs %s: %s", args.a, args.b, summary["all"])


if __name__ == "__main__":
    main()
