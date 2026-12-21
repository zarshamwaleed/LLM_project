# Bilingual (Urdu–English) Compact LM: CPT + SFT of Qwen2.5-0.5B

CS 417 semester project. We adapt `Qwen/Qwen2.5-0.5B` into an Urdu–English instruction-following assistant in two stages:
**continual pre-training (CPT)** on our Assignment 1 Urdu corpus mixed with an English replay buffer, then **supervised fine-tuning (SFT)** with the ChatML template.
The full plan, module list and experiment matrix are in [PLAN.md](PLAN.md).

## Status

| Module | What | Status |
|---|---|---|
| M0 | Setup, environment, tokenizer and throughput measurements, token budgets | done (GPU benchmark: run `notebooks/kaggle_m0_benchmark.ipynb`) |
| M1 | CPT data: cleaning, English replay, mixes, held-out eval sets | done (upload `data/export/cpt_data.zip` to Kaggle) |
| M2 | SFT data | |
| M3 | Evaluation harness + bilingual prompt set, baselines | |
| M4 | Continual pre-training (ablation arms + main run) | |
| M5 | Supervised fine-tuning (CPT→SFT and direct SFT) | |
| M6 | Evaluation and analysis (RQ1, RQ2, failure cases) | |
| M7 | Hugging Face Hub release + Gradio demo | |
| M8 | Technical report | |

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
.\.venv\Scripts\python.exe -m src.data.export_cpt        # data/export/cpt_data.zip -> private Kaggle dataset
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
