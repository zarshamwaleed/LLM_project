# Bilingual (Urdu–English) Compact LM: CPT + SFT of Qwen2.5-0.5B

CS 417 semester project. We adapt `Qwen/Qwen2.5-0.5B` into an Urdu–English instruction-following assistant in two stages:
**continual pre-training (CPT)** on our Assignment 1 Urdu corpus mixed with an English replay buffer, then **supervised fine-tuning (SFT)** with the ChatML template.
The full plan, module list and experiment matrix are in [PLAN.md](PLAN.md).

## Status

| Module | What | Status |
|---|---|---|
| M0 | Setup, environment, tokenizer and throughput measurements, token budgets | done |
| M1 | CPT data: cleaning, English replay, mixes, held-out eval sets | done |
| M2 | SFT data | done |
| M3 | Evaluation harness + bilingual prompt set, baselines | done |
| M4 | Continual pre-training (ablation arms A1-A4 + MAIN) | done (one RTX 4060, see below) |
| M5 | Supervised fine-tuning (S1: CPT→SFT, S2: direct SFT) | done |
| M6 | Evaluation and analysis (RQ1, RQ2, failure cases) | done: `results/final/summary.md`, `report/figures/` |
| M7 | Hugging Face Hub release + demo | done: 3 public model repos, plus a browser demo ([Space](https://huggingface.co/spaces/m-faizananwar/urdu-english-chat)) |
| M8 | Technical report | done: `report/report.md`, `report/LLM_Project_Report.docx` / `.pdf`, LaTeX in `report/latex/` |

## Layout

| Path | What |
|---|---|
| `configs/` | YAML configs; each extends `base.yaml` and can be overridden with `key=value` on the command line |
| `src/common/` | paths, config loading, seeding, logging, I/O, Urdu/English script detection, A1 normaliser |
| `src/tools/` | M0 utilities: environment check, tokenizer measurement, smoke generation, throughput benchmark, budget |
| `src/data/`, `src/train/`, `src/eval/` | data pipelines, training, evaluation (M1–M6) |
| `notebooks/` | thin Kaggle/Colab wrappers that call the `src/` scripts |
| `results/` | small JSON results and figures (tracked) |
| `tests/` | unit tests |
| `LLM_assignment1/` | Assignment 1 (Urdu corpus + normaliser); its `data/` is not in git |
| `data/`, `models/`, `.cache/` | built data, checkpoints, Hugging Face cache (git-ignored) |

## Setup (local, Windows)

```powershell
python -m venv .venv
# CPU build of PyTorch (training runs on Kaggle/Colab GPUs; the local 4 GB GPU is too small)
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONIOENCODING = "utf-8"
```

The Hugging Face cache goes to `.cache/huggingface` unless `HF_HOME` is set.

The Assignment 1 corpus (`train.txt`, `val.txt`, `test.txt`) must be in `LLM_assignment1/data/clean/`
(shared drive link in `LLM_assignment1/README.md`).

## Setup (Kaggle / Colab)

PyTorch is preinstalled there; install only the pinned training libraries:

```bash
git clone https://github.com/zarshamwaleed/LLM_project.git && cd LLM_project
pip install -q -r requirements-train.txt
```

## M0: environment and budgets

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m src.tools.check_env --out results/m0/env_local.json
.\.venv\Scripts\python.exe -m src.tools.measure_tokenizer          # Qwen vs our A1 BPE on A1 val.txt
.\.venv\Scripts\python.exe -m src.tools.smoke_generate             # base + instruct load and generate
.\.venv\Scripts\python.exe -m src.tools.budget                     # token budgets (assumed speed)
```

On Kaggle, run `notebooks/kaggle_m0_benchmark.ipynb`, commit the JSON files it writes to `results/m0/`, then
`python -m src.tools.budget --throughput results/m0/throughput_tesla_t4_lora.json` to replace the assumed speed with the measured one.

Key numbers: Qwen's tokenizer needs **3.1 tokens per Urdu word** (2.66 bytes/token), 2.6x more than our A1 BPE (1.2);
the A1 training split holds ~474M Qwen tokens.

## M1: CPT data

```powershell
.\.venv\Scripts\python.exe -m src.data.build_urdu        # Urdu pool + val + held-out PPL set from the A1 corpus
.\.venv\Scripts\python.exe -m src.data.build_replay      # English replay pool + val + PPL set (FineWeb-Edu, streamed)
.\.venv\Scripts\python.exe -m src.data.build_mixes --verify A2   # manifests for A1-A4 and MAIN, end-to-end check
.\.venv\Scripts\python.exe -m src.data.export_data       # data/export/{cpt,sft}_data.zip -> one private Kaggle dataset
```

| Output (`data/cpt/`) | Docs | Qwen tokens | Source |
|---|---:|---:|---|
| `urdu/pool.jsonl` | 55,259 | 53.6M | random 19% sample of A1 `train.txt`, re-cleaned |
| `urdu/val.jsonl` | 299 | 0.30M | A1 `val.txt` |
| `urdu/ppl_eval.jsonl` | 500 | 0.47M | A1 `test.txt` (held out) |
| `english/pool.jsonl` | 21,889 | 17.9M | FineWeb-Edu sample-10BT |
| `english/val.jsonl` | 339 | 0.30M | FineWeb-Edu |
| `english/ppl_eval.jsonl` | 500 | 0.38M | FineWeb-Edu (held out) |

Runs (`data/cpt/mixes/*.json`, ratios in Qwen tokens): A1 50:50, A2 75:25, A3 90:10, A4 100:0 (11M tokens each), MAIN 75:25 (55M).
Smaller runs use a prefix of the same shuffled pools, so every run's data is a subset of the larger runs'.

Cleaning on top of A1 (`src/data/clean_cpt.py`): mojibake repair, HTML tags/entities, URLs/e-mails, lines with U+FFFD,
A1 normaliser, documents < 200 chars or < 70% Arabic script dropped. Pool documents that are near-duplicates (>= 50% of their
13-grams) of an evaluation document are removed. Per-step statistics: `results/m1/*.json`.

## M2: SFT data

```powershell
.\.venv\Scripts\python.exe -m src.eval.build_eval_set    # M3's eval set first: SFT data is decontaminated against it
.\.venv\Scripts\python.exe -m src.data.build_sft         # data/sft/{train,val}.jsonl
```

28,403 chat examples (26,983 train / 1,420 val, 8.8M tokens with the template; max 1,536 tokens):
**47% Urdu, 35% English, 18% translation**. Every example carries the same bilingual system prompt (`configs/base.yaml`).

| Source | Licence | Examples | Use |
|---|---|---:|---|
| `large-traversaal/urdu-instruct` | CC BY-SA 4.0 | 7,000 + 4,000 | Urdu QA, reasoning, generation, ...; en↔ur translation |
| `CohereLabs/aya_dataset` (Urdu) | Apache-2.0 | 403 | human-written Urdu |
| `Telugu-LLM-Labs/urdu_alpaca_yahma_cleaned_filtered` | (Alpaca, CC BY-NC 4.0) | 4,000 + 3,000 + 1,000 | Urdu / English / translation (disjoint rows) |
| `databricks/databricks-dolly-15k` | CC BY-SA 3.0 | 4,000 | English |
| `HuggingFaceH4/no_robots` | CC BY-NC 4.0 | 2,000 | English |
| `csebuetnlp/xlsum` (train) | CC BY-NC-SA 4.0 | 2,000 + 1,000 | Urdu / English summarisation |

Filters: prompt and answer must be in the expected language (translation: target side), duplicates, length,
and decontamination against the eval set (13-gram overlap or a verbatim eval translation sentence: 21 removed).
OPUS-100 en-ur was dropped: it is mostly Quran translations. Statistics: `results/m2/sft_data.json`; spot check: `results/m2/samples.md`.

## M3: evaluation

60 prompts (`eval_sets/bilingual_prompts.jsonl`): QA (our own, with references), summarisation (XL-Sum test), translation
(urdu-instruct test), each 10 Urdu-side + 10 English-side.

```powershell
python -m src.eval.perplexity --model Qwen/Qwen2.5-0.5B --label base            # Urdu + English held-out PPL
python -m src.eval.generate   --model Qwen/Qwen2.5-0.5B-Instruct --label instruct
python -m src.eval.generate   --model Qwen/Qwen2.5-0.5B --label base --mode base # completion template for the base model
python -m src.eval.metrics    --label instruct --label base                      # language consistency, chrF++, truncation
python -m src.eval.judge score --label instruct                                  # LLM-as-a-Judge, 1-5 rubric
python -m src.eval.judge pairwise --a S1 --b S2                                  # A/B with randomised order
```

The judge defaults to `claude-opus-5-5` with structured JSON output; set credentials with `ant auth login` or `ANTHROPIC_API_KEY`.
Verdicts are cached in `results/judge/`, so reruns only pay for new items.

## M4 + M5: training

**How the reported runs were made.** All reported runs were trained on one NVIDIA RTX 4060 (8 GB) under WSL2 Ubuntu,
about 21 GPU hours in total. `tools/local/run_cpt_local.sh` and `tools/local/run_sft_local.sh` are the resumable runners
used (baselines, A1-A4, MAIN, then S1, S2, generation, metrics and perplexity); they run with
`HF_HUB_OFFLINE=1` once the base models are cached. Kaggle's 2x T4 measured only ~810 tokens/s, too slow for the 55M-token
MAIN run within the 12-hour session limit.

**Settings that matter on small GPUs** (already in the configs): perplexity batch 2 (`configs/eval.yaml`), CPT
micro-batch 2 (`configs/cpt.yaml`) and SFT micro-batch 1 (`configs/sft.yaml`); gradient accumulation keeps the
effective batch unchanged. Larger micro-batches overflowed 8 GB of GPU memory and slowed training several-fold.

**Stop-token fix.** `configs/sft.yaml` sets `lora.trainable_tokens: [151644, 151645]` (`<|im_start|>`, `<|im_end|>`),
passed to PEFT as `trainable_token_indices`. The base model never learned these tokens and LoRA on the projections
alone cannot raise the `<|im_end|>` logit; without it the tuned models never stopped generating.

**Judge.** The reported judge verdicts were produced by Claude Opus 5.5 agents inside Claude Code, using the exact
prompts of `src/eval/judge.py` with model names hidden (`tools/local/judge_prep.py`), and merged into the judge's cache
format (`tools/local/judge_merge.py`), so `python -m src.eval.judge` summarises them without API calls.

The Kaggle route below still works:

1. `python -m src.data.export_data` and upload `data/export/cpt_data.zip` + `sft_data.zip` as **one private Kaggle dataset**.
2. `notebooks/kaggle_cpt.ipynb`: baseline PPL, ablation arms A1-A4, MAIN run, PPL after CPT. *Save Version* when done.
3. `notebooks/kaggle_sft_eval.ipynb` (inputs: the dataset + the CPT notebook's output): SFT runs S1 and S2,
   generation for base / instruct / S2 / S1, metrics, PPL after SFT, optional judge.
4. Download the `results_*.zip` files, unzip into the repo, commit `results/`.

The same scripts run anywhere:

```bash
python -m src.train.cpt cpt.run=A2 cpt.save_merged=false          # one GPU
torchrun --nproc_per_node 2 -m src.train.cpt cpt.run=MAIN          # two GPUs (DDP)
python -m src.train.sft sft.run=S1                                 # from models/cpt_MAIN/merged
python -m src.train.sft sft.run=S2                                 # from the base model (RQ2 control)
```

| | CPT (`configs/cpt.yaml`) | SFT (`configs/sft.yaml`) |
|---|---|---|
| Method | LoRA r=64, α=128, dropout 0.05, all linear layers | same |
| LR / schedule | 2e-4, cosine, 3% warmup | 1e-4, cosine, 3% warmup |
| Batch | 64 × 1,024 tokens per step | 32 conversations per step |
| Length | 1,024 (packed) | ≤ 1,536, loss on assistant tokens only |
| Epochs | 1 over the mix | 2 |
| Precision | fp32 weights + bf16 autocast (fp16 on T4), gradient checkpointing | same |

Each run writes `models/<run>/adapter`, `models/<run>/merged` (bf16) and `results/{cpt,sft}/<run>.json`
(settings, validation loss before/after per language, full log history for the loss curves).
Runs resume from their last checkpoint automatically.

## M6: analysis

```powershell
.\.venv\Scripts\python.exe -m src.analysis.report     # reads results/ (already committed)
```

Writes the report figures (`report/figures/`: CPT loss curves per run, the RQ1 Urdu-vs-English perplexity trade-off,
judge scores with 95% bootstrap CIs, SFT loss curves), every results table (`results/final/summary.md`), and
`results/final/failure_candidates.md`: S1 answers flagged for wrong language, truncation, repetition or a low judge
score, to annotate for the failure-case analysis. Missing runs are skipped, so it can be rerun at any stage.

## M7: Hugging Face Hub + demo

```powershell
.\.venv\Scripts\python.exe app\app.py      # local demo at http://127.0.0.1:7860 (uses models/sft_S1/merged if present)
hf auth login                              # or set HF_TOKEN (write access)
.\.venv\Scripts\python.exe -m src.release.push_to_hub --user <hf-username> --dry-run   # preview the model cards
.\.venv\Scripts\python.exe -m src.release.push_to_hub --user <hf-username>             # models + Space, private
```

Publishes the merged CPT model, the merged chat model (S1), its LoRA adapter and a Gradio Space (`app/`, CPU) whose
`MODEL_ID` points at the chat model. Hugging Face now requires a PRO plan to host Gradio Spaces, so the Space step fails
on a free account. The published demo is instead a free static Space
([m-faizananwar/urdu-english-chat](https://huggingface.co/spaces/m-faizananwar/urdu-english-chat)) that runs an ONNX copy of the
chat model in the browser with Transformers.js
([m-faizananwar/qwen2.5-0.5b-urdu-english-chat-onnx](https://huggingface.co/m-faizananwar/qwen2.5-0.5b-urdu-english-chat-onnx):
half precision for WebGPU, 4-bit fallback). Its source is in `space_app/` (React + Vite; `npm install && npm run build`, then upload `dist/` to the Space); the conversion scripts are `tools/local/onnx_fp16.py` and `tools/local/onnx_q4.py`. Repos are created **private**; switch them to public on the Hub (or pass `--public`)
when you are ready to share. Model cards are generated from the results tables. Licence: CC BY-NC-SA 4.0
(non-commercial training data).
