"""Generate answers to the 60 evaluation prompts with one model (input to judge + metrics).

All models use the same decoding (configs/eval.yaml: greedy, repetition
penalty 1.1, max 512 new tokens). Chat models get the shared system prompt
through the ChatML template. The untouched base model cannot follow ChatML, so
`--mode base` uses a plain completion template and cuts the output at the next
"User:" turn; the report states this.

Usage:
  python -m src.eval.generate --model Qwen/Qwen2.5-0.5B-Instruct --label instruct
  python -m src.eval.generate --model Qwen/Qwen2.5-0.5B --label base --mode base
  python -m src.eval.generate --model models/sft_S1/merged --label S1
"""
import argparse
import time

from src.common.config import get, load_config
from src.common.io import read_jsonl, write_jsonl
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.common.seed import set_seed
from src.eval.models import load_model

log = get_logger("generate")
BASE_TEMPLATE = "{system}\n\nUser: {prompt}\nAssistant:"
BASE_STOP = "\nUser:"


def build_prompt(tokenizer, system: str, prompt: str, mode: str) -> str:
    if mode == "base":
        return BASE_TEMPLATE.format(system=system, prompt=prompt)
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def generate_all(model, tokenizer, prompts: list[str], gen: dict, mode: str) -> list[dict]:
    import torch

    tokenizer.padding_side = "left"
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    eos = [tokenizer.convert_tokens_to_ids(t) for t in ("<|im_end|>", "<|endoftext|>")]
    out = []
    for i in range(0, len(prompts), gen["batch_size"]):
        batch = prompts[i:i + gen["batch_size"]]
        enc = tokenizer(batch, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        start = time.time()
        with torch.no_grad():
            seqs = model.generate(**enc, max_new_tokens=gen["max_new_tokens"], do_sample=gen["do_sample"],
                                  repetition_penalty=gen["repetition_penalty"], eos_token_id=eos,
                                  pad_token_id=tokenizer.pad_token_id)
        seconds = (time.time() - start) / len(batch)
        for row in seqs[:, enc["input_ids"].shape[1]:]:
            ids = row.tolist()
            n = next((k + 1 for k, t in enumerate(ids) if t in eos), len(ids))
            text = tokenizer.decode(ids[:n], skip_special_tokens=True)
            finish = "stop" if n < len(ids) or (ids and ids[n - 1] in eos) else "length"
            if mode == "base" and BASE_STOP in text:
                text, finish = text.split(BASE_STOP, 1)[0], "stop"
            out.append({"output": text.strip(), "new_tokens": n, "finish": finish,
                        "seconds": round(seconds, 2)})
        log.info("generated %d/%d", min(i + gen["batch_size"], len(prompts)), len(prompts))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="configs/eval.yaml")
    p.add_argument("--model", required=True)
    p.add_argument("--adapter", default=None)
    p.add_argument("--label", required=True)
    p.add_argument("--mode", choices=["chat", "base"], default="chat")
    p.add_argument("--limit", type=int, default=None, help="first N prompts only (smoke test)")
    p.add_argument("--out-dir", default="results/generations")
    p.add_argument("overrides", nargs="*")
    args = p.parse_args()

    cfg = load_config(args.config, args.overrides)
    setup_hf_home(cfg)
    set_seed(cfg["seed"])
    items = list(read_jsonl(repo_path(get(cfg, "eval_set.out"))))[: args.limit]
    model, tokenizer = load_model(args.model, args.adapter, tokenizer_id=get(cfg, "models.base"))
    system = get(cfg, "chat.system_prompt").strip()
    prompts = [build_prompt(tokenizer, system, it["prompt"], args.mode) for it in items]
    results = generate_all(model, tokenizer, prompts, get(cfg, "generation"), args.mode)
    rows = [{"id": it["id"], "label": args.label, "mode": args.mode, **r} for it, r in zip(items, results)]
    write_jsonl(rows, repo_path(args.out_dir) / f"{args.label}.jsonl")
    log.info("wrote %d generations for %s", len(rows), args.label)


if __name__ == "__main__":
    main()
