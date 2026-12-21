"""Shared pieces of the CPT data pipeline: budgets, token counting, pool files.

A "pool" is a JSONL file of documents in random order, each row
{"id", "text", "n_tokens"} (Qwen tokens, without the end-of-text token).
A training mix takes a prefix of the Urdu pool and a prefix of the English pool,
so smaller runs see a subset of what larger runs see (nested samples).
"""
import statistics

from src.common.config import get
from src.common.io import read_json, read_jsonl, write_jsonl
from src.common.paths import repo_path


def load_tokenizer(cfg: dict):
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(get(cfg, "models.base"))


def count_tokens(tokenizer, texts: list[str], batch_size: int = 256) -> list[int]:
    counts = []
    for i in range(0, len(texts), batch_size):
        enc = tokenizer(texts[i:i + batch_size], add_special_tokens=False)["input_ids"]
        counts.extend(len(ids) for ids in enc)
    return counts


def load_budget(cfg: dict) -> dict:
    path = repo_path(get(cfg, "cpt_data.budget_file"))
    if not path.exists():
        raise FileNotFoundError(f"{path} missing: run `python -m src.tools.budget` (M0) first")
    return read_json(path)


def run_tokens(cfg: dict, spec) -> int:
    """Resolve a run's token count: 'arm' / 'main' from the budget, or an integer."""
    if isinstance(spec, int):
        return spec
    budget = load_budget(cfg)
    if spec == "arm":
        return budget["ablation_arm"]["tokens"]
    if spec == "main":
        return budget["main"]["tokens"]
    raise ValueError(f"tokens must be 'arm', 'main' or an integer, got {spec!r}")


def pool_targets(cfg: dict) -> dict:
    """Tokens each pool must hold: the most any run needs, times the margin."""
    margin = get(cfg, "cpt_data.pool_margin", 1.0)
    urdu = english = 0
    for spec in get(cfg, "cpt_data.runs").values():
        total = run_tokens(cfg, spec["tokens"])
        urdu = max(urdu, total * spec["urdu_share"])
        english = max(english, total * (1 - spec["urdu_share"]))
    return {"urdu": int(urdu * margin), "english": int(english * margin)}


def write_pool(path, texts: list[str], counts: list[int], id_prefix: str) -> int:
    rows = ({"id": f"{id_prefix}-{i:07d}", "text": t, "n_tokens": n}
            for i, (t, n) in enumerate(zip(texts, counts)))
    return write_jsonl(rows, path)


def read_pool(path) -> list[dict]:
    return list(read_jsonl(path))


def length_summary(counts: list[int]) -> dict:
    if not counts:
        return {}
    s = sorted(counts)
    return {"docs": len(s), "tokens": sum(s), "mean": round(statistics.fmean(s), 1),
            "median": s[len(s) // 2], "p95": s[int(len(s) * 0.95)], "max": s[-1]}


def take_until(texts: list[str], counts: list[int], target: int) -> tuple[list[str], list[int]]:
    """Prefix of the documents whose token total (each +1 for end-of-text) reaches `target`."""
    total = 0
    for i, n in enumerate(counts):
        if total >= target:
            return texts[:i], counts[:i]
        total += n + 1
    return texts, counts
