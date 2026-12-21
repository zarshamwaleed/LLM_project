"""Load a model for evaluation: a Hub id or local path, optionally with a LoRA adapter."""
from src.common.log import get_logger

log = get_logger("models")


def pick_device_dtype():
    import torch

    if torch.cuda.is_available():
        return "cuda", (torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
    return "cpu", torch.float32


def load_model(model_id: str, adapter: str | None = None, tokenizer_id: str | None = None):
    """Return (model, tokenizer) in eval mode. A LoRA adapter is merged for speed."""
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device, dtype = pick_device_dtype()
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_id or adapter or model_id)
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype)
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter).merge_and_unload()
    model.to(device).eval()
    log.info("loaded %s%s on %s (%s)", model_id, f" + {adapter}" if adapter else "", device, dtype)
    return model, tokenizer
