"""Perplexity on the held-out Urdu and English sets (R6, RQ1).

Documents are packed exactly like CPT data (each followed by <|endoftext|>,
cut into seq_len blocks), and PPL = exp(mean next-token loss over all
predicted tokens). All compared models share the Qwen tokenizer, so token PPL
is comparable; bits per UTF-8 byte is reported as well, as a
tokenizer-independent number.

Usage:
  python -m src.eval.perplexity --model Qwen/Qwen2.5-0.5B --label base
  python -m src.eval.perplexity --model models/cpt_MAIN/merged --label cpt_main
  python -m src.eval.perplexity --model Qwen/Qwen2.5-0.5B --adapter models/cpt_A2/adapter --label A2
"""
import argparse
import math
import time

from src.common.config import get, load_config
from src.common.io import read_jsonl, write_json
from src.common.log import get_logger
from src.common.paths import repo_path, setup_hf_home
from src.data.packing import pack, tokenize
from src.eval.models import load_model

log = get_logger("perplexity")


def perplexity(model, tokenizer, texts: list[str], seq_len: int, batch_size: int,
               max_blocks: int | None = None) -> dict:
    import torch

    token_lists = tokenize(tokenizer, texts)
    all_tokens = sum(len(t) + 1 for t in token_lists)
    blocks = pack(token_lists, seq_len, tokenizer.convert_tokens_to_ids("<|endoftext|>"))
    if max_blocks:
        blocks = blocks[:max_blocks]
    total_nll, total_tokens = 0.0, 0
    with torch.no_grad():
        for i in range(0, len(blocks), batch_size):
            ids = torch.from_numpy(blocks[i:i + batch_size]).long().to(model.device)
            logits = model(input_ids=ids).logits.float()
            nll = torch.nn.functional.cross_entropy(
                logits[:, :-1].reshape(-1, logits.size(-1)), ids[:, 1:].reshape(-1), reduction="sum")
            total_nll += nll.item()
            total_tokens += ids[:, 1:].numel()
    # Bytes covered by the scored blocks (the packed remainder / --max-blocks cut is not scored).
    scored_bytes = sum(len(t.encode("utf-8")) for t in texts) * len(blocks) * seq_len / all_tokens
    mean = total_nll / total_tokens
    return {
        "ppl": round(math.exp(mean), 4), "loss": round(mean, 5),
        "tokens": total_tokens, "blocks": int(len(blocks)),
        "bits_per_byte": round(total_nll / math.log(2) / scored_bytes, 5),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="configs/eval.yaml")
    p.add_argument("--model", required=True)
    p.add_argument("--adapter", default=None)
    p.add_argument("--label", required=True)
    p.add_argument("--sets", nargs="*", default=None, help="subset of perplexity.sets (default: all)")
    p.add_argument("--max-blocks", type=int, default=None, help="cap per set, for quick checks")
    p.add_argument("--out-dir", default="results/ppl")
    args = p.parse_args()

    cfg = load_config(args.config)
    setup_hf_home(cfg)
    model, tokenizer = load_model(args.model, args.adapter, tokenizer_id=get(cfg, "models.base"))
    pc = get(cfg, "perplexity")
    result = {"label": args.label, "model": args.model, "adapter": args.adapter,
              "seq_len": pc["seq_len"], "sets": {}}
    for name, path in pc["sets"].items():
        if args.sets and name not in args.sets:
            continue
        texts = [row["text"] for row in read_jsonl(repo_path(path))]
        start = time.time()
        r = perplexity(model, tokenizer, texts, pc["seq_len"], pc["batch_size"], args.max_blocks)
        r["seconds"] = round(time.time() - start, 1)
        result["sets"][name] = r
        log.info("%s %s: PPL %.3f over %d tokens (%.0fs)", args.label, name, r["ppl"], r["tokens"], r["seconds"])
    write_json(result, repo_path(args.out_dir) / f"{args.label}.json")


if __name__ == "__main__":
    main()
