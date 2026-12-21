"""Write one manifest per CPT run (A1-A4, MAIN) and check the token ratios.

A manifest records how many documents of each pool the run uses, the exact
token counts, and the SHA-256 of both pools, so the run on Kaggle provably
trains on the same data. Ratios are measured in Qwen tokens (each document
+1 for its end-of-text token).

Outputs: data/cpt/mixes/<run>.json, results/m1/mixes.json

Usage:
  python -m src.data.build_mixes [--config configs/cpt_data.yaml] [--verify A2] [key=value ...]
"""
import argparse

from src.common.config import get, load_config
from src.common.io import read_json, read_jsonl, write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.data.cpt_common import load_tokenizer, run_tokens
from src.data.packing import file_sha256, mix_documents, packed_blocks

log = get_logger("build_mixes")
TOLERANCE = 0.005  # allowed gap between target and actual Urdu share


def prefix_for(counts: list[int], target: int) -> tuple[int, int]:
    """Smallest prefix (docs, tokens incl. eos) whose tokens reach `target`."""
    total = 0
    for i, n in enumerate(counts):
        if total >= target:
            return i, total
        total += n + 1
    if total < target:
        raise ValueError(f"pool too small: {total} tokens < {target} needed")
    return len(counts), total


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/cpt_data.yaml")
    parser.add_argument("--verify", nargs="*", default=[],
                        help="runs to tokenise and pack end-to-end as a check")
    parser.add_argument("overrides", nargs="*")
    args = parser.parse_args()

    cfg = load_config(args.config, args.overrides)
    data_dir = repo_path(get(cfg, "cpt_data.out_dir"))
    seq_len = get(cfg, "cpt_data.seq_len")
    pools = {}
    for lang in ("urdu", "english"):
        path = data_dir / lang / "pool.jsonl"
        pools[lang] = {"file": f"{lang}/pool.jsonl", "sha256": file_sha256(path),
                       "counts": [row["n_tokens"] for row in read_jsonl(path)]}

    summary = {}
    for run, spec in get(cfg, "cpt_data.runs").items():
        total = run_tokens(cfg, spec["tokens"])
        ur_target = round(total * spec["urdu_share"])
        ur_docs, ur_tokens = prefix_for(pools["urdu"]["counts"], ur_target)
        en_docs, en_tokens = prefix_for(pools["english"]["counts"], total - ur_target)
        actual = ur_tokens / (ur_tokens + en_tokens)
        if abs(actual - spec["urdu_share"]) > TOLERANCE:
            raise ValueError(f"{run}: Urdu share {actual:.4f} misses target {spec['urdu_share']}")
        manifest = {
            "run": run, "seed": cfg["seed"], "seq_len": seq_len,
            "target_tokens": total, "target_urdu_share": spec["urdu_share"],
            "urdu_docs": ur_docs, "english_docs": en_docs,
            "urdu_tokens": ur_tokens, "english_tokens": en_tokens,
            "total_tokens": ur_tokens + en_tokens, "urdu_share": round(actual, 4),
            "blocks": (ur_tokens + en_tokens) // seq_len,
            "pools": {lang: {"file": p["file"], "sha256": p["sha256"]} for lang, p in pools.items()},
        }
        write_json(manifest, data_dir / "mixes" / f"{run}.json")
        summary[run] = {k: manifest[k] for k in
                        ("target_tokens", "total_tokens", "urdu_tokens", "english_tokens",
                         "urdu_share", "urdu_docs", "english_docs", "blocks")}
        log.info("%s: %.2fM tokens, Urdu share %.4f, %d blocks", run,
                 manifest["total_tokens"] / 1e6, actual, manifest["blocks"])

    if args.verify:
        setup_hf_home(cfg)
        tokenizer = load_tokenizer(cfg)
        for run in args.verify:
            manifest = read_json(data_dir / "mixes" / f"{run}.json")
            blocks = packed_blocks(tokenizer, mix_documents(manifest, data_dir), seq_len)
            ok = blocks.shape[0] == summary[run]["blocks"]
            summary[run]["verified_blocks"] = int(blocks.shape[0])
            log.info("%s verify: packed %d blocks (manifest %d) -> %s", run, blocks.shape[0],
                     summary[run]["blocks"], "OK" if ok else "MISMATCH")
            if not ok:
                raise SystemExit(1)

    write_json({"seq_len": seq_len, "pools_sha256": {k: v["sha256"] for k, v in pools.items()},
                "runs": summary}, repo_path("results/m1/mixes.json"))


if __name__ == "__main__":
    main()
