"""Measure CPT training throughput (tokens/s) and peak memory on this machine.

Runs a few optimiser steps of next-token training on random token ids with
the same setup as CPT (LoRA or full, gradient checkpointing, mixed precision).
Content does not affect speed, so random ids are enough. On CUDA out-of-memory
the micro batch is halved and the test restarts, so the result also tells us the
largest micro batch that fits.

Usage:
  python -m src.tools.throughput [--config configs/m0_throughput.yaml] [key=value ...]
"""
import argparse
import re
import time

from src.common.config import get, load_config
from src.common.io import write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.common.seed import set_seed

log = get_logger("throughput")


def precision(mode: str, device: str):
    """Return (weight dtype, autocast dtype or None)."""
    import torch

    if device != "cuda":
        return torch.float32, None
    if torch.cuda.is_bf16_supported():
        return (torch.bfloat16 if mode == "lora" else torch.float32), torch.bfloat16
    # T4 and older: fp16 autocast. Full FT keeps fp32 master weights.
    return (torch.float16 if mode == "lora" else torch.float32), torch.float16


def build_model(cfg: dict, device: str):
    import torch
    from transformers import AutoModelForCausalLM

    t = cfg["throughput"]
    weight_dtype, _ = precision(t["mode"], device)
    model = AutoModelForCausalLM.from_pretrained(
        get(cfg, "models.base"), dtype=weight_dtype, attn_implementation="sdpa").to(device)
    model.config.use_cache = False
    if t["gradient_checkpointing"]:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    if t["mode"] == "lora":
        from peft import LoraConfig, get_peft_model

        lc = cfg["lora"]
        model = get_peft_model(model, LoraConfig(
            r=lc["r"], lora_alpha=lc["alpha"], lora_dropout=lc["dropout"],
            target_modules=lc["target_modules"], task_type="CAUSAL_LM"))
    elif t["mode"] != "full":
        raise ValueError(f"unknown mode {t['mode']!r}")
    model.train()
    return model, weight_dtype


def run(cfg: dict, micro_batch: int, device: str) -> dict:
    import torch

    t = cfg["throughput"]
    model, weight_dtype = build_model(cfg, device)
    _, amp = precision(t["mode"], device)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=t["lr"])
    scaler = torch.amp.GradScaler("cuda", enabled=(amp == torch.float16))
    vocab = model.get_input_embeddings().weight.shape[0] - 512  # stay clear of padding rows
    seq = t["seq_len"]
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()

    losses, start = [], None
    for step in range(t["warmup_steps"] + t["steps"]):
        if step == t["warmup_steps"]:
            if device == "cuda":
                torch.cuda.synchronize()
            start = time.time()
        ids = torch.randint(0, vocab, (micro_batch, seq), device=device)
        with torch.autocast(device_type=device, dtype=amp or torch.float32, enabled=amp is not None):
            loss = model(input_ids=ids, labels=ids).loss
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        scaler.step(opt)
        scaler.update()
        opt.zero_grad(set_to_none=True)
        losses.append(loss.item())
    if device == "cuda":
        torch.cuda.synchronize()
    seconds = time.time() - start

    tokens = t["steps"] * micro_batch * seq
    result = {
        "mode": t["mode"], "seq_len": seq, "micro_batch": micro_batch,
        "gradient_checkpointing": t["gradient_checkpointing"],
        "weight_dtype": str(weight_dtype).replace("torch.", ""),
        "autocast": str(amp).replace("torch.", "") if amp else None,
        "timed_steps": t["steps"], "seconds": round(seconds, 2),
        "sec_per_micro_step": round(seconds / t["steps"], 3),
        "tokens_per_s": round(tokens / seconds, 1),
        "trainable_params": sum(p.numel() for p in params),
        "total_params": sum(p.numel() for p in model.parameters()),
        "loss_first_last": [round(losses[0], 3), round(losses[-1], 3)],
        "finite_loss": all(map(lambda x: x == x and abs(x) != float("inf"), losses)),
    }
    if device == "cuda":
        result["peak_memory_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/m0_throughput.yaml")
    parser.add_argument("--out", default=None, help="default: results/m0/throughput_<device>_<mode>.json")
    parser.add_argument("overrides", nargs="*", help="key=value config overrides")
    args = parser.parse_args()

    cfg = load_config(args.config, args.overrides)
    setup_hf_home(cfg)
    set_seed(cfg["seed"])
    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    device_name = torch.cuda.get_device_name(0) if device == "cuda" else "cpu"
    micro_batch, oom_retries = cfg["throughput"]["micro_batch"], 0
    while True:
        try:
            log.info("device=%s mode=%s micro_batch=%d", device_name,
                     cfg["throughput"]["mode"], micro_batch)
            result = run(cfg, micro_batch, device)
            break
        except torch.cuda.OutOfMemoryError:
            if micro_batch == 1:
                raise
            micro_batch //= 2
            oom_retries += 1
            torch.cuda.empty_cache()
            log.warning("out of memory, retrying with micro_batch=%d", micro_batch)

    result.update({"device": device_name, "gpu_count": torch.cuda.device_count(),
                   "oom_retries": oom_retries, "torch": torch.__version__})
    log.info("result: %s", result)
    slug = re.sub(r"[^a-z0-9]+", "_", device_name.lower()).strip("_")
    out = args.out or f"results/m0/throughput_{slug}_{cfg['throughput']['mode']}.json"
    write_json(result, repo_path(out))
    log.info("wrote %s", out)


if __name__ == "__main__":
    main()
