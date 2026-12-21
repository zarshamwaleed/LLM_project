"""Turn the M0 measurements into CPT token budgets (results/budget.json).

budget = tokens/s x GPU hours x efficiency, rounded down to whole millions.
Efficiency covers evaluation, checkpointing and data loading (default 0.85).
Until a GPU throughput file exists, an assumed T4 speed is used and the output
is marked "assumed"; rerun with --throughput after the Kaggle benchmark.

Usage:
  python -m src.tools.budget [--throughput results/m0/throughput_tesla_t4_lora.json]
"""
import argparse
import math

from src.common.io import read_json, write_json
from src.common.log import get_logger
from src.common.paths import repo_path

log = get_logger("budget")

# Conservative guess for Qwen2.5-0.5B + LoRA + gradient checkpointing, fp16, one T4.
ASSUMED_T4_TOKENS_PER_S = 3000


def millions_floor(x: float) -> int:
    return int(math.floor(x / 1e6) * 1e6)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tokenizer-stats", default="results/m0/tokenizer_stats.json")
    p.add_argument("--throughput", default=None, help="JSON from src.tools.throughput (GPU run)")
    p.add_argument("--assume-tokens-per-s", type=float, default=ASSUMED_T4_TOKENS_PER_S)
    p.add_argument("--arm-hours", type=float, default=1.25, help="GPU hours per ablation arm")
    p.add_argument("--main-hours", type=float, default=6.0, help="GPU hours for the MAIN run")
    p.add_argument("--efficiency", type=float, default=0.85)
    p.add_argument("--arm-urdu-shares", default="0.5,0.75,0.9,1.0")
    p.add_argument("--main-urdu-share", type=float, default=0.75)
    p.add_argument("--tokens-per-step", type=int, default=65536, help="tokens per optimiser step")
    p.add_argument("--out", default="results/budget.json")
    a = p.parse_args()

    if a.throughput:
        tp = read_json(repo_path(a.throughput))
        tps, source = tp["tokens_per_s"], f"measured on {tp['device']} ({a.throughput})"
    else:
        tps, source = a.assume_tokens_per_s, "assumed (no GPU benchmark yet)"

    arm_tokens = millions_floor(tps * 3600 * a.arm_hours * a.efficiency)
    main_tokens = millions_floor(tps * 3600 * a.main_hours * a.efficiency)
    shares = [float(s) for s in a.arm_urdu_shares.split(",")]

    # All runs draw from one Urdu pool and one English pool (fixed seed), so each
    # pool must cover the most any single run needs.
    urdu_needed = max(main_tokens * a.main_urdu_share, arm_tokens * max(shares))
    english_needed = max(main_tokens * (1 - a.main_urdu_share), arm_tokens * (1 - min(shares)))

    stats = read_json(repo_path(a.tokenizer_stats))
    urdu_available = stats.get("a1_train_estimated_qwen_tokens")

    budget = {
        "status": "measured" if a.throughput else "assumed",
        "throughput_tokens_per_s": tps,
        "throughput_source": source,
        "efficiency": a.efficiency,
        "tokens_per_step": a.tokens_per_step,
        "ablation_arm": {"hours": a.arm_hours, "tokens": arm_tokens,
                         "steps": arm_tokens // a.tokens_per_step, "urdu_shares": shares},
        "main": {"hours": a.main_hours, "tokens": main_tokens,
                 "steps": main_tokens // a.tokens_per_step, "urdu_share": a.main_urdu_share},
        "pools": {
            "urdu_tokens_needed": int(urdu_needed),
            "english_tokens_needed": int(english_needed),
            "urdu_tokens_available_in_a1_train": urdu_available,
            "urdu_fraction_of_a1_train_used": (round(urdu_needed / urdu_available, 3)
                                               if urdu_available else None),
        },
        "qwen_urdu_bytes_per_token": stats["qwen"]["bytes_per_token"],
        "total_gpu_hours": a.arm_hours * len(shares) + a.main_hours,
    }
    write_json(budget, repo_path(a.out))
    log.info("budget (%s): arm=%dM tokens, main=%dM tokens, Urdu pool=%dM, English pool=%dM",
             budget["status"], arm_tokens // 10**6, main_tokens // 10**6,
             urdu_needed // 1e6, english_needed // 1e6)
    log.info("wrote %s", a.out)


if __name__ == "__main__":
    main()
