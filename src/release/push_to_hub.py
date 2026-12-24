"""M7: publish the models (D2) and the demo Space (D4) on the Hugging Face Hub.

Targets (repo names under --user):
  qwen2.5-0.5b-urdu-cpt              merged MAIN CPT model (models/cpt_MAIN/merged)
  qwen2.5-0.5b-urdu-english-chat     merged final model S1 (models/sft_S1/merged)
  qwen2.5-0.5b-urdu-english-chat-lora  S1 LoRA adapter (applies on top of the CPT model)
  urdu-english-chat (Space)          the Gradio demo (app/), pointed at the chat model

Every model repo gets a generated model card (data, training, evaluation
tables from results/final/summary.md, limitations, licence). Repos are created
PRIVATE unless --public is given; make them public on the Hub when you are ready.

Credentials: `hf auth login` or the HF_TOKEN environment variable (write access).

Usage:
  python -m src.release.push_to_hub --user <hf-username> --dry-run      # write the cards only
  python -m src.release.push_to_hub --user <hf-username> --what cpt chat lora space
"""
import argparse
from pathlib import Path

from src.common.config import get, load_config
from src.common.io import read_json
from src.common.log import get_logger
from src.common.paths import repo_path

log = get_logger("push_to_hub")
GITHUB = "https://github.com/zarshamwaleed/LLM_project"
LICENSE = "cc-by-nc-sa-4.0"  # training data includes CC BY-NC-SA sources (UFAL corpus, XL-Sum)

TARGETS = {
    "cpt": ("qwen2.5-0.5b-urdu-cpt", "models/cpt_MAIN/merged", "model"),
    "chat": ("qwen2.5-0.5b-urdu-english-chat", "models/sft_S1/merged", "model"),
    "lora": ("qwen2.5-0.5b-urdu-english-chat-lora", "models/sft_S1/adapter", "model"),
    "space": ("urdu-english-chat", "app", "space"),
}


def results_section() -> str:
    path = repo_path("results/final/summary.md")
    if not path.exists():
        return "_Evaluation results: see the project repository._\n"
    body = path.read_text(encoding="utf-8").split("\n", 1)[1]  # drop the generated title
    return body.replace("## ", "### ")


def data_section() -> str:
    lines = []
    mixes = repo_path("results/m1/mixes.json")
    if mixes.exists():
        main = read_json(mixes)["runs"].get("MAIN", {})
        if main:
            lines.append(f"- **Continual pre-training:** {main['total_tokens'] / 1e6:.0f}M tokens, "
                         f"{main['urdu_share'] * 100:.0f}% Urdu (our cleaned Urdu corpus: Urdu Wikipedia, "
                         f"Wikisource, VOA Urdu, UFAL Urdu corpus, CC-100) and "
                         f"{(1 - main['urdu_share']) * 100:.0f}% English replay (FineWeb-Edu).")
    sft = repo_path("results/m2/sft_data.json")
    if sft.exists():
        s = read_json(sft)
        lines.append(f"- **Instruction tuning:** {s['train']:,} conversations "
                     f"({s['share'].get('ur', 0) * 100:.0f}% Urdu, {s['share'].get('en', 0) * 100:.0f}% English, "
                     f"{s['share'].get('translation', 0) * 100:.0f}% translation) from urdu-instruct, Aya, "
                     "Urdu/English Alpaca, Dolly, No Robots and XL-Sum.")
    return "\n".join(lines) + "\n"


def model_card(kind: str, repo_id: str, user: str, system_prompt: str) -> str:
    chat_repo = f"{user}/{TARGETS['chat'][0]}"
    cpt_repo = f"{user}/{TARGETS['cpt'][0]}"
    title = {"cpt": "Qwen2.5-0.5B, continually pre-trained on Urdu",
             "chat": "Qwen2.5-0.5B Urdu–English chat (CPT + SFT)",
             "lora": "Qwen2.5-0.5B Urdu–English chat: LoRA adapter"}[kind]
    base = "Qwen/Qwen2.5-0.5B" if kind == "cpt" else cpt_repo
    usage = {
        "cpt": f'''```python
from transformers import AutoModelForCausalLM, AutoTokenizer
tok = AutoTokenizer.from_pretrained("{repo_id}")
model = AutoModelForCausalLM.from_pretrained("{repo_id}")
ids = tok("پاکستان کی تاریخ", return_tensors="pt")
print(tok.decode(model.generate(**ids, max_new_tokens=60)[0]))
```
This is a **base (completion) model**, not a chat model: use [{chat_repo}](https://huggingface.co/{chat_repo}) to chat.''',
        "chat": f'''```python
from transformers import AutoModelForCausalLM, AutoTokenizer
tok = AutoTokenizer.from_pretrained("{repo_id}")
model = AutoModelForCausalLM.from_pretrained("{repo_id}")
messages = [{{"role": "system", "content": "{system_prompt}"}},
            {{"role": "user", "content": "پاکستان کا قومی پھول کون سا ہے؟"}}]
ids = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
out = model.generate(ids, max_new_tokens=256, repetition_penalty=1.1)
print(tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True))
```
Use the system prompt above: the model was trained with it.''',
        "lora": f'''```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
base = AutoModelForCausalLM.from_pretrained("{cpt_repo}")
model = PeftModel.from_pretrained(base, "{repo_id}").merge_and_unload()
tok = AutoTokenizer.from_pretrained("{repo_id}")
```
The adapter applies on top of the **CPT model** [{cpt_repo}](https://huggingface.co/{cpt_repo}), not on the original Qwen base.''',
    }[kind]
    return f"""---
license: {LICENSE}
language: [ur, en]
base_model: {base}
library_name: {"peft" if kind == "lora" else "transformers"}
pipeline_tag: text-generation
tags: [urdu, bilingual, continual-pretraining, {"lora" if kind == "lora" else "sft" if kind == "chat" else "cpt"}]
---

# {title}

Semester project (CS 417): adapting the compact [Qwen/Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B)
into a bilingual Urdu–English assistant with **continual pre-training (CPT)** on Urdu text mixed with an English
replay buffer, followed by **supervised fine-tuning (SFT)** with the ChatML template. Code, data pipeline and the
full report: {GITHUB}.

## Usage

{usage}

## Training data

{data_section()}
## Training

LoRA (r=64, α=128, all linear layers), merged after each stage. CPT: 1 epoch over 1,024-token packed blocks,
lr 2e-4 cosine, 64K tokens per step. SFT: 2 epochs, lr 1e-4, loss on assistant tokens only, max 1,536 tokens.
Trained on one NVIDIA RTX 4060 (8 GB). In SFT the chat tokens <|im_start|> and <|im_end|> were also trained, so the model learns to stop.
Judge scores below come from Claude Opus 5.5 run inside Claude Code (not through the Anthropic API), using the repo's judge prompt.

## Evaluation

{results_section()}
## Limitations

- 0.5B parameters: expect factual errors (hallucinations), especially on niche topics; check important facts.
- Urdu in Arabic script only (no Roman Urdu); digits are normalised to ASCII in training.
- Code-switching and answering in the wrong language still happen; long answers can repeat themselves.
- Not safety-tuned beyond what the base model and the SFT data provide.

## Licence

Non-commercial: the training data includes CC BY-NC-SA sources (UFAL Urdu corpus, XL-Sum) and CC BY-NC data
(No Robots, Alpaca). The base model is Apache-2.0.
"""


def space_readme(user: str) -> str:
    return f"""---
title: Urdu–English Chat (Qwen2.5-0.5B)
emoji: 💬
colorFrom: blue
colorTo: green
sdk: gradio
app_file: app.py
license: {LICENSE}
models: [{user}/{TARGETS['chat'][0]}]
---

Demo of [{user}/{TARGETS['chat'][0]}](https://huggingface.co/{user}/{TARGETS['chat'][0]}): ask in Urdu or English.
Project: {GITHUB}
"""


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--user", required=True, help="Hugging Face username or organisation")
    p.add_argument("--what", nargs="+", default=["cpt", "chat", "lora", "space"], choices=list(TARGETS))
    p.add_argument("--public", action="store_true", help="create public repos (default: private)")
    p.add_argument("--dry-run", action="store_true", help="only write the model cards to results/hub/")
    args = p.parse_args()

    cfg = load_config("configs/base.yaml")
    system_prompt = get(cfg, "chat.system_prompt").strip()
    cards_dir = repo_path("results/hub")
    cards_dir.mkdir(parents=True, exist_ok=True)
    api = None
    if not args.dry_run:
        from huggingface_hub import HfApi

        api = HfApi()
        log.info("logged in as %s", api.whoami()["name"])

    for what in args.what:
        name, folder, repo_type = TARGETS[what]
        repo_id = f"{args.user}/{name}"
        folder = repo_path(folder)
        readme = space_readme(args.user) if what == "space" else model_card(what, repo_id, args.user, system_prompt)
        card = cards_dir / f"{name}.md"
        card.write_text(readme, encoding="utf-8", newline="\n")
        log.info("card for %s -> %s", repo_id, card)
        if args.dry_run:
            continue
        if what != "space" and not (folder / ("adapter_config.json" if what == "lora" else "config.json")).exists():
            log.error("skip %s: %s is missing (train it first)", repo_id, folder)
            continue
        extra = {}
        if what == "space":
            extra = {"space_sdk": "gradio",
                     "space_variables": [{"key": "MODEL_ID", "value": f"{args.user}/{TARGETS['chat'][0]}"}]}
        api.create_repo(repo_id, repo_type=repo_type, private=not args.public, exist_ok=True, **extra)
        api.upload_folder(repo_id=repo_id, folder_path=str(folder), repo_type=repo_type,
                          commit_message=f"Upload {name}", ignore_patterns=["checkpoints/*", "*.pt", "__pycache__/*"])
        api.upload_file(path_or_fileobj=str(card), path_in_repo="README.md", repo_id=repo_id, repo_type=repo_type,
                        commit_message="Add card")
        log.info("published https://huggingface.co/%s%s", "spaces/" if what == "space" else "", repo_id)


if __name__ == "__main__":
    main()
