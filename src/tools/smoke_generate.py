"""Load the base and instruct models and generate a short reply in Urdu and English.

Checks that models download, load and generate on this machine, and records
facts we need later: parameter count, tied embeddings, and whether the ChatML
special tokens have trained embeddings in the *base* model (if they do not,
LoRA-only SFT may never learn to emit <|im_end|>; see PLAN.md, M5).

Usage:  python -m src.tools.smoke_generate [--max-new-tokens 48]
"""
import argparse
import time

from src.common.config import get, load_config
from src.common.io import write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.common.seed import set_seed

log = get_logger("smoke_generate")

PROMPTS = {
    "ur": "پاکستان کا دارالحکومت کون سا شہر ہے؟",
    "en": "What is the capital city of Pakistan?",
}
SPECIAL = ["<|endoftext|>", "<|im_start|>", "<|im_end|>"]


def embedding_report(model, tokenizer) -> dict:
    """Norm of each special token's input embedding vs. the typical token norm."""
    import torch

    emb = model.get_input_embeddings().weight.detach().float()
    norms = emb.norm(dim=1)
    # Only rows that real text uses; Qwen pads the matrix past len(tokenizer).
    text_rows = norms[: len(tokenizer)]
    report = {"median_token_norm": round(text_rows.median().item(), 4)}
    for tok in SPECIAL:
        report[tok] = round(norms[tokenizer.convert_tokens_to_ids(tok)].item(), 4)
    report["embedding_rows"] = emb.shape[0]
    report["tokenizer_size"] = len(tokenizer)
    del emb, norms
    torch.cuda.empty_cache() if torch.cuda.is_available() else None
    return report


def generate(model, tokenizer, prompt: str, chat: bool, max_new_tokens: int) -> dict:
    import torch

    if chat:
        text = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True)
    else:
        text = f"Question: {prompt}\nAnswer:"
    inputs = tokenizer(text, return_tensors="pt").to(model.device)
    start = time.time()
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False,
                             pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id)
    seconds = time.time() - start
    new = out[0, inputs["input_ids"].shape[1]:]
    return {"prompt": text, "output": tokenizer.decode(new, skip_special_tokens=True),
            "new_tokens": int(new.shape[0]), "seconds": round(seconds, 2),
            "tokens_per_s": round(new.shape[0] / seconds, 1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="configs/base.yaml")
    parser.add_argument("--max-new-tokens", type=int, default=48)
    parser.add_argument("--out", default="results/m0/smoke_generate.json")
    args = parser.parse_args()

    cfg = load_config(args.config)
    setup_hf_home(cfg)
    set_seed(cfg["seed"])
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    results = {"device": device}
    for role in ("base", "instruct"):
        name = get(cfg, f"models.{role}")
        log.info("loading %s on %s", name, device)
        tokenizer = AutoTokenizer.from_pretrained(name)
        model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device)
        model.eval()
        entry = {
            "model": name,
            "parameters": sum(p.numel() for p in model.parameters()),
            "tie_word_embeddings": bool(model.config.tie_word_embeddings),
            "max_position_embeddings": model.config.max_position_embeddings,
            "special_token_embeddings": embedding_report(model, tokenizer),
            "generations": {},
        }
        for lang, prompt in PROMPTS.items():
            for chat in (False, True):
                key = f"{lang}_{'chat' if chat else 'plain'}"
                entry["generations"][key] = generate(model, tokenizer, prompt, chat, args.max_new_tokens)
                log.info("%s %s -> %r", role, key, entry["generations"][key]["output"][:120])
        results[role] = entry
        del model

    write_json(results, repo_path(args.out))
    log.info("wrote %s", args.out)


if __name__ == "__main__":
    main()
