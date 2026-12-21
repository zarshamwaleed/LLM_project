"""Supervised fine-tuning with the ChatML template (R5, RQ2).

Loss on assistant tokens only (src/train/sft_data.py). S1 starts from the
merged MAIN CPT model, S2 from the untouched base model, with identical data,
hyperparameters and seed, so their difference answers RQ2. Writes
  models/sft_<run>/adapter, models/sft_<run>/merged
  results/sft/<run>.json   settings, eval loss, log history, sanity generations

Usage:
  python -m src.train.sft sft.run=S1
  torchrun --nproc_per_node 2 -m src.train.sft sft.run=S2
"""
import argparse
import time

from src.common.config import get, load_config, save_config
from src.common.io import read_jsonl, write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.common.seed import set_seed
from src.train.common import (is_main_process, last_checkpoint, load_trainable_model, save_outputs,
                              trainer_args, world_size)
from src.train.sft_data import ChatDataset, PadCollator, tokenize_conversation

log = get_logger("sft")


def load_split(path, tokenizer, max_length, limit=None) -> tuple[ChatDataset, int]:
    rows, skipped = [], 0
    for ex in read_jsonl(path):
        enc = tokenize_conversation(tokenizer, ex["messages"], max_length)
        if enc is None:
            skipped += 1
            continue
        rows.append(enc)
        if limit and len(rows) >= limit:
            break
    return ChatDataset(rows), skipped


def sanity_generations(model, tokenizer, cfg) -> list[dict]:
    from src.eval.generate import build_prompt, generate_all

    model.eval()
    model.config.use_cache = True
    system = get(cfg, "chat.system_prompt").strip()
    prompts = get(cfg, "sft.sanity_prompts")
    texts = [build_prompt(tokenizer, system, p, "chat") for p in prompts]
    gen = {"max_new_tokens": 128, "do_sample": False, "repetition_penalty": 1.1, "batch_size": len(texts)}
    outs = generate_all(model, tokenizer, texts, gen, "chat")
    return [{"prompt": p, **o} for p, o in zip(prompts, outs)]


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="configs/sft.yaml")
    p.add_argument("overrides", nargs="*")
    args = p.parse_args()

    cfg = load_config(args.config, args.overrides)
    setup_hf_home(cfg)
    set_seed(cfg["seed"])
    from transformers import AutoTokenizer, Trainer

    s = cfg["sft"]
    run, t = s["run"], s["train"]
    start_model = s["base_model"] or s["runs"][run]
    start_model = str(repo_path(start_model)) if repo_path(start_model).exists() else start_model
    data_dir = repo_path(s["data_dir"])
    out = repo_path(s["output_dir"].format(run=run))

    tokenizer = AutoTokenizer.from_pretrained(get(cfg, "models.base"))
    train, skipped_train = load_split(data_dir / "train.jsonl", tokenizer, s["max_length"])
    val, skipped_val = load_split(data_dir / "val.jsonl", tokenizer, s["max_length"], t["val_max_examples"])
    per_step = t["micro_batch"] * world_size()
    grad_accum = max(1, round(t["examples_per_step"] / per_step))
    log.info("run %s from %s: %d train / %d val conversations (skipped %d / %d), grad accum %d",
             run, start_model, len(train), len(val), skipped_train, skipped_val, grad_accum)

    model = load_trainable_model(start_model, s["method"], s.get("lora"))
    trainer = Trainer(model=model,
                      args=trainer_args(out, t, grad_accum, f"sft_{run}", cfg["seed"], epochs=t["epochs"]),
                      train_dataset=train, eval_dataset=val,
                      data_collator=PadCollator(tokenizer.pad_token_id or tokenizer.eos_token_id),
                      processing_class=tokenizer)
    resume = last_checkpoint(out)
    before = None if resume else trainer.evaluate()
    start = time.time()
    trainer.train(resume_from_checkpoint=resume)
    after = trainer.evaluate()

    if is_main_process():
        samples = sanity_generations(trainer.model, tokenizer, cfg)
        for smp in samples:
            log.info("sanity: %s -> %r (%s)", smp["prompt"], smp["output"][:120], smp["finish"])
        save_outputs(trainer.model, tokenizer, out, s["method"], s.get("save_merged", True))
        save_config(cfg, out / "config.yaml")
        write_json({
            "run": run, "start_model": start_model, "method": s["method"], "lora": s.get("lora"),
            "train": t, "max_length": s["max_length"], "gpus": world_size(), "grad_accum": grad_accum,
            "examples": {"train": len(train), "val": len(val),
                         "skipped_train": skipped_train, "skipped_val": skipped_val},
            "eval_before": before, "eval_after": after,
            "train_runtime_s": round(time.time() - start, 1), "resumed_from": resume,
            "sanity_generations": samples,
            "log_history": trainer.state.log_history,
        }, repo_path("results/sft") / f"{run}.json")


if __name__ == "__main__":
    main()
