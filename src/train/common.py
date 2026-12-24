"""Pieces shared by CPT and SFT training: precision, model + LoRA, trainer arguments, saving."""
import os
from pathlib import Path

from src.common.log import get_logger

log = get_logger("train")


def world_size() -> int:
    return int(os.environ.get("WORLD_SIZE", "1"))


def is_main_process() -> bool:
    return int(os.environ.get("RANK", "0")) == 0


def precision_flags() -> dict:
    """fp32 master weights + mixed-precision autocast: bf16 where supported, else fp16 (T4)."""
    import torch

    if not torch.cuda.is_available():
        return {"bf16": False, "fp16": False}
    if torch.cuda.is_bf16_supported():
        return {"bf16": True, "fp16": False}
    return {"bf16": False, "fp16": True}


def load_trainable_model(model_id: str, method: str, lora_cfg: dict | None):
    """Load a causal LM in fp32 and wrap it with LoRA (method='lora') or leave it fully trainable."""
    import torch
    from transformers import AutoModelForCausalLM

    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float32, attn_implementation="sdpa")
    model.config.use_cache = False
    if method == "lora":
        from peft import LoraConfig, get_peft_model

        model = get_peft_model(model, LoraConfig(
            r=lora_cfg["r"], lora_alpha=lora_cfg["alpha"], lora_dropout=lora_cfg["dropout"],
            target_modules=lora_cfg["target_modules"], task_type="CAUSAL_LM",
            # base Qwen never trained the chat tokens: let LoRA learn their embeddings so the model can stop
            trainable_token_indices=lora_cfg.get("trainable_tokens") or None))
        model.print_trainable_parameters()
    elif method != "full":
        raise ValueError(f"unknown method {method!r}")
    return model


def trainer_args(output_dir, t: dict, grad_accum: int, run_name: str, seed: int, epochs: float = 1.0, **extra):
    from transformers import TrainingArguments

    os.environ.setdefault("TENSORBOARD_LOGGING_DIR", str(Path(output_dir) / "tensorboard"))
    return TrainingArguments(
        output_dir=str(Path(output_dir) / "checkpoints"),
        run_name=run_name,
        num_train_epochs=epochs,
        max_steps=t.get("max_steps", -1),     # -1: train the full epoch(s); >0: smoke tests
        per_device_train_batch_size=t["micro_batch"],
        per_device_eval_batch_size=t["micro_batch"],
        gradient_accumulation_steps=grad_accum,
        learning_rate=t["learning_rate"],
        lr_scheduler_type=t["lr_scheduler_type"],
        warmup_steps=t["warmup"],
        weight_decay=t["weight_decay"],
        max_grad_norm=t["max_grad_norm"],
        gradient_checkpointing=t["gradient_checkpointing"],
        gradient_checkpointing_kwargs={"use_reentrant": False},
        logging_steps=t["logging_steps"],
        logging_first_step=True,
        eval_strategy="steps",
        eval_steps=t["eval_steps"],
        save_strategy="steps",
        save_steps=t["save_steps"],
        save_total_limit=t["save_total_limit"],
        prediction_loss_only=True,
        remove_unused_columns=False,
        ddp_find_unused_parameters=False,
        dataloader_num_workers=2,
        report_to=t["report_to"],
        seed=seed,
        data_seed=seed,
        **precision_flags(),
        **extra,
    )


def last_checkpoint(output_dir):
    from transformers.trainer_utils import get_last_checkpoint

    ckpt_dir = Path(output_dir) / "checkpoints"
    return get_last_checkpoint(str(ckpt_dir)) if ckpt_dir.exists() else None


def save_outputs(model, tokenizer, output_dir, method: str, merged: bool = True) -> None:
    """Save the LoRA adapter (if any) and, unless merged=False, a merged bf16 model (~1 GB)
    ready for SFT / evaluation / the Hub."""
    import torch

    out = Path(output_dir)
    if method == "lora":
        model.save_pretrained(out / "adapter")
        tokenizer.save_pretrained(out / "adapter")
        log.info("saved %s", out / "adapter")
    if not merged:
        return
    full = model.merge_and_unload() if method == "lora" else model
    full.config.use_cache = True
    full.to(torch.bfloat16).save_pretrained(out / "merged", safe_serialization=True)
    tokenizer.save_pretrained(out / "merged")
    log.info("saved %s", out / "merged")
