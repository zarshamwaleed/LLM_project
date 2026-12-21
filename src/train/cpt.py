"""Continual pre-training (R4, RQ1): next-token training of Qwen2.5-0.5B on one data mix.

Trains on the packed blocks of `data/cpt/mixes/<run>.json` for one epoch,
tracks validation loss on Urdu and English separately (both should be
watched: Urdu should fall, English should not rise much), and writes
  models/cpt_<run>/adapter   LoRA adapter
  models/cpt_<run>/merged    merged bf16 model (input to SFT and PPL eval)
  results/cpt/<run>.json     settings, data summary, eval losses before/after, full log history

Usage:
  python -m src.train.cpt cpt.run=A2
  torchrun --nproc_per_node 2 -m src.train.cpt cpt.run=MAIN cpt.data_dir=/kaggle/input/cpt-data
"""
import argparse
import math
import time

from src.common.config import get, load_config, save_config
from src.common.io import read_json, read_jsonl, write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.common.seed import set_seed
from src.data.packing import BlockDataset, load_mix_blocks, packed_blocks
from src.train.common import (is_main_process, last_checkpoint, load_trainable_model, save_outputs,
                              trainer_args, world_size)

log = get_logger("cpt")


def eval_sets(cfg, data_dir, tokenizer, seq_len) -> dict:
    e = get(cfg, "cpt.eval")
    out = {}
    for lang in ("urdu", "english"):
        texts = [row["text"] for row in read_jsonl(data_dir / e[lang])]
        out[lang] = BlockDataset(packed_blocks(tokenizer, texts, seq_len)[: e["max_blocks"]])
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="configs/cpt.yaml")
    p.add_argument("overrides", nargs="*")
    args = p.parse_args()

    cfg = load_config(args.config, args.overrides)
    setup_hf_home(cfg)
    set_seed(cfg["seed"])
    from transformers import AutoTokenizer, Trainer, default_data_collator

    c = cfg["cpt"]
    run, t = c["run"], c["train"]
    data_dir = repo_path(c["data_dir"])
    out = repo_path(c["output_dir"].format(run=run))
    manifest_path = data_dir / "mixes" / f"{run}.json"
    manifest = read_json(manifest_path)
    seq_len = manifest["seq_len"]

    tokenizer = AutoTokenizer.from_pretrained(get(cfg, "models.base"))
    # Only the main process writes the packed-block cache (two DDP ranks writing one file would race).
    cache = repo_path(c["cache_dir"]) if is_main_process() else None
    train = BlockDataset(load_mix_blocks(manifest_path, data_dir, tokenizer, cache))
    evals = eval_sets(cfg, data_dir, tokenizer, seq_len)

    per_step = t["micro_batch"] * seq_len * world_size()
    grad_accum = max(1, round(t["tokens_per_step"] / per_step))
    log.info("run %s: %d blocks (%.1fM tokens), %d GPU(s), micro batch %d, grad accum %d -> %d tokens/step",
             run, len(train), len(train) * seq_len / 1e6, world_size(), t["micro_batch"], grad_accum,
             per_step * grad_accum)

    model = load_trainable_model(get(cfg, "models.base"), c["method"], c.get("lora"))
    trainer = Trainer(model=model, args=trainer_args(out, t, grad_accum, f"cpt_{run}", cfg["seed"]),
                      train_dataset=train, eval_dataset=evals, data_collator=default_data_collator,
                      processing_class=tokenizer)

    resume = last_checkpoint(out)
    before = None if resume else trainer.evaluate()  # validation loss of the untouched base model
    start = time.time()
    result = trainer.train(resume_from_checkpoint=resume)
    after = trainer.evaluate()

    if is_main_process():
        save_outputs(trainer.model, tokenizer, out, c["method"], c.get("save_merged", True))
        save_config(cfg, out / "config.yaml")
        ppl = lambda m, k: round(math.exp(m[k]), 4) if m and k in m else None  # noqa: E731
        write_json({
            "run": run, "method": c["method"], "lora": c.get("lora"), "train": t,
            "gpus": world_size(), "grad_accum": grad_accum,
            "data": {k: manifest[k] for k in ("total_tokens", "urdu_tokens", "english_tokens",
                                             "urdu_share", "blocks")},
            "eval_before": before, "eval_after": after,
            "val_ppl": {"urdu_before": ppl(before, "eval_urdu_loss"), "urdu_after": ppl(after, "eval_urdu_loss"),
                        "english_before": ppl(before, "eval_english_loss"),
                        "english_after": ppl(after, "eval_english_loss")},
            "train_runtime_s": round(time.time() - start, 1),
            "train_tokens_per_s": round(len(train) * seq_len / max(1.0, result.metrics["train_runtime"]), 1),
            "resumed_from": resume,
            "log_history": trainer.state.log_history,
        }, repo_path("results/cpt") / f"{run}.json")
        log.info("done: Urdu val loss %s -> %.4f, English %s -> %.4f",
                 before and round(before["eval_urdu_loss"], 4), after["eval_urdu_loss"],
                 before and round(before["eval_english_loss"], 4), after["eval_english_loss"])


if __name__ == "__main__":
    main()
