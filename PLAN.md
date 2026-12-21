# Implementation Plan: Bilingual (Urdu–English) Qwen2.5-0.5B via CPT + SFT

Source of requirements: `Semester Project.pdf`. Reused assets: `LLM_assignment1/` (Urdu corpus, normaliser).

---

## 1. What we must deliver (from the PDF)

| # | Requirement | Where it is covered |
|---|---|---|
| R1 | Clean, deduplicate, normalise the A1 Urdu corpus (HTML, noisy chars, malformed Unicode) | M1 |
| R2 | 20–30% English replay buffer (FineWeb / Wikipedia) | M1 |
| R3 | Bilingual SFT dataset (open-source Urdu instructions + English instructions) | M2 |
| R4 | CPT of `Qwen/Qwen2.5-0.5B` with next-token prediction, LoRA/QLoRA or full FT, train/val loss curves | M4 |
| R5 | SFT of the CPT checkpoint with ChatML; reply in Urdu to Urdu, English to English | M5 |
| R6 | Urdu perplexity on a held-out set, before vs after CPT | M3, M6 |
| R7 | LLM-as-a-Judge on 50+ bilingual prompts (QA, summarisation, translation) vs Base and Instruct | M3, M6 |
| RQ1 | Does more Urdu data improve Urdu fluency at the cost of English? (controlled experiment) | M1, M4, M6 |
| RQ2 | Does CPT→SFT beat direct SFT of the base model? (controlled experiment) | M5, M6 |
| D1 | Clean, reproducible repo (transformers, peft, trl) | all |
| D2 | LoRA adapters or merged checkpoints on Hugging Face Hub | M7 |
| D3 | Technical report, 4–6 pages | M8 |
| D4 | Gradio / Streamlit live demo | M7 |

The PDF says "three dimensions" but lists only two (PPL and LLM-as-a-Judge). We cover a third anyway:
**English retention + language consistency** (English PPL, and the share of answers given in the prompt's language).
Ask the instructor whether they had something else in mind.

---

## 2. What we reuse from Assignment 1

| Asset | Path | Use in this project |
|---|---|---|
| Cleaned Urdu train split (1,250 MB, 691k docs, 151M words) | `LLM_assignment1/data/clean/train.txt` | Source pool for the CPT Urdu share (we sample from it) |
| Val split (13 MB, 6,968 docs) | `.../val.txt` | CPT validation loss (Urdu) |
| Test split (12.4 MB, 6,873 docs), never trained on | `.../test.txt` | **Held-out Urdu PPL set (R6)** |
| Urdu normaliser | `LLM_assignment1/src/normalize.py` | Normalise Urdu SFT data + eval prompts the same way as CPT data |
| Data card + cleaning stats | `DATA_CARD.md`, `corpus_stats.json` | Dataset-statistics section of the report |
| Our BPE tokenizer | `tokenizer/urdu_bpe.json` | **Not used for training** (Qwen has its own tokenizer). Used only for a report comparison: Qwen tokens-per-word on Urdu vs our tokenizer (1.19) |
| `train.bin` / `val.bin` | | **Not usable**: encoded with our BPE ids, not Qwen ids |

Format notes: documents are separated by a line `<|endoftext|>`. All digits are ASCII; Arabic heh → gol heh; Latin-script lines were removed.
A quick audit found little residual noise (val: 2 lines with U+FFFD, 7 with URLs; test: 12 U+FFFD, 18 URLs, 1 HTML-like tag), so M1 is a light extra pass, not a rebuild.

---

## 3. Key design decisions (defaults; change them in `configs/`)

| Decision | Default | Why |
|---|---|---|
| Compute | **Kaggle (T4 16 GB, ~30 GPU-h/week)** or Colab. Local RTX 3050 (4 GB) only for smoke tests | 4 GB is not enough to train a 0.5B model at a useful speed |
| Precision | fp16 AMP on T4; bf16 if A100/L4 | T4 has no bf16. Watch for NaN with fp16 |
| CPT method | **LoRA r=64, α=128, all linear layers** (q,k,v,o,gate,up,down), merged after CPT | Fits T4 easily, cheap enough to run 4–5 ablation arms. Full FT is the upgrade if we get an A100 |
| Tokenizer | Keep Qwen2.5 tokenizer (no vocab extension) | Vocab extension needs embedding training, which is too risky for our budget. Report the tokenizer's Urdu fertility as a known limit |
| Seq length / packing | 1024 tokens, documents packed with `<|endoftext|>` between them | Standard CPT; good throughput on T4 |
| Mix ratios | Defined on **Qwen tokens**, not bytes | Urdu is 2 bytes/char in UTF-8, so a byte ratio would be misleading |
| Main mix | **75% Urdu / 25% English** | Middle of the required 20–30% replay band |
| SFT | ChatML (Qwen's built-in template), loss on assistant tokens only, fresh LoRA on the merged CPT model | Required by R5 |
| Judge | A strong multilingual API model, chosen in M3 (needs an API key) | Must read Urdu well |
| Experiment tracking | TensorBoard (or W&B), all runs seeded, configs saved with every run | Loss curves for the report, reproducibility |

Token budgets are set in M0 after measuring (a) Qwen's bytes-per-token on Urdu and (b) training throughput (tokens/s) on a T4.
Working assumption: **~10M tokens per ablation arm** and **~40–60M tokens for the main CPT run**.

---

## 4. Experiment matrix

### CPT arms (RQ1): same token budget, hyperparameters, seed, and eval sets; only the mix changes

| Arm | Urdu : English | Budget |
|---|---|---|
| A0 | no CPT (untouched base) | 0 |
| A1 | 50 : 50 | ~10M tokens |
| A2 | 75 : 25 | ~10M tokens |
| A3 | 90 : 10 | ~10M tokens |
| A4 | 100 : 0 | ~10M tokens |
| **MAIN** | 75 : 25 | ~40–60M tokens (A2's setup with more tokens) |

Measured on each arm: Urdu PPL (A1 `test.txt` subset), English PPL (held-out English set), optional small English benchmark (e.g. ARC-Easy / HellaSwag subset via `lm-eval`).
Main plot for RQ1: x = Urdu share, y1 = Urdu PPL, y2 = English PPL.

### SFT runs (RQ2): identical SFT data, hyperparameters, steps, and seed

| Run | Starting point | Role |
|---|---|---|
| S1 | MAIN CPT (merged) | **Final model** |
| S2 | Base Qwen2.5-0.5B | Direct-SFT control for RQ2 |
| (S3, stretch) | A1 or A3 CPT | Does the CPT mix carry over into instruction following? |

### Final comparison table (R6, R7)
Base · Instruct · CPT-only (PPL only) · S2 (SFT-only) · **S1 (ours)**:
Urdu PPL, English PPL, judge scores (overall + per task × language), S1-vs-S2 and S1-vs-Instruct pairwise win rates, language-consistency rate, chrF++ on translation.

---

## 5. Repository layout (target)

```
LLM_project/
  PLAN.md
  README.md                 # setup + how to reproduce every step
  requirements.txt          # pinned: torch, transformers, peft, trl, datasets, accelerate, sacrebleu, gradio ...
  configs/                  # YAML: data mixes, cpt, sft, eval (one file per run)
  src/
    common/                 # io, seeding, config loading, language-id helpers, A1 normaliser import
    data/                   # clean_cpt.py, build_replay.py, build_mix.py, build_sft.py, stats.py
    train/                  # cpt.py, sft.py, merge.py
    eval/                   # perplexity.py, generate.py, judge.py, metrics.py, report_tables.py
  eval_sets/                # bilingual_prompts.jsonl (50+ prompts with references), ppl manifests
  notebooks/                # thin Kaggle/Colab wrappers that call the src/ scripts
  app/                      # Gradio demo
  results/                  # metrics JSON, generations, judge outputs, figures (small files only)
  report/                   # technical report source + figures
  data/  models/            # git-ignored
  LLM_assignment1/          # read-only input
```

---

## 6. Modules

Each module has a clear output that the next one consumes, plus a "done when" check.
Dependencies: `M0 → (M1, M2, M3 in parallel) → M4 → M5 → M6 → (M7, M8)`.
M3 comes before training on purpose: baselines (Base, Instruct) are evaluated first, which tests the harness and gives the reference numbers.

### M0: Setup and infrastructure
- Git repo, `.gitignore` (data/, models/, .venv, caches), folder skeleton above, pinned `requirements.txt`.
- **Disk:** D: has ~4.4 GB free, C: ~6.7 GB. Set `HF_HOME` to a folder with space. Consider moving A1's raw dumps (`data/raw/*`, ~1.7 GB), `stage1/` (~1.3 GB), `train.bin` and `dist/` off this drive (they are not needed for this project).
- Accounts: Hugging Face (write token), Kaggle (GPU + private datasets), judge API key.
- Shared helpers: config loader, seeding, logging, Urdu/English script-ratio language detector, import of A1 `normalize()`.
- Measurements that fix the token budgets: Qwen bytes/token and tokens/word on A1 `val.txt` (vs our BPE's 6.93 bytes/token, 1.19 tokens/word); a short LoRA throughput test on Kaggle T4.
- **Done when:** env installs cleanly, Qwen2.5-0.5B loads and generates locally, budget numbers are written to `results/budget.json`.

### M1: CPT data pipeline (R1, R2, RQ1 data)
- `clean_cpt.py`: extra cleaning pass over A1 splits: fix/drop malformed Unicode (U+FFFD, mojibake via `ftfy`), strip HTML tags and entities, remove URLs/emails, re-apply A1 `normalize()`, drop very short docs, optional MinHash near-duplicate removal; log removed counts per step (as in A1's data card).
- Sample the Urdu pool from `train.txt` (document-level, seeded). Optionally down-weight short Wikipedia stub-like docs.
- `build_replay.py`: stream English from FineWeb-Edu (`HuggingFaceFW/fineweb-edu`, `sample-10BT`) or English Wikipedia; light cleaning; separate **held-out English eval set**.
- `build_mix.py`: tokenise with Qwen tokenizer, mix by token ratio per arm (A1–A4, MAIN), pack into 1024-token blocks, save as HF datasets (uint32 ids; Qwen vocab > 65,535). Fixed val sets: Urdu from `val.txt`, English held-out.
- Eval manifests: fixed Urdu PPL set from `test.txt` (e.g. 500 docs / ~500k tokens) and English PPL set; check for zero overlap with any training data.
- `stats.py`: docs, tokens, bytes per source and per mix → JSON for the report.
- **Done when:** one packed dataset per arm exists with verified token ratios, eval sets are frozen, the stats JSON is written, and compressed data is uploaded as a private Kaggle dataset.

### M2: SFT data pipeline (R3)
- Candidate sources, each checked for availability and licence before use:
  - Urdu: `CohereForAI/aya_dataset` (Urdu subset), Urdu splits of `CohereForAI/aya_collection_language_split`, other Urdu instruction sets found on the HF Hub
  - Summarisation: `csebuetnlp/xlsum` (urdu + english), **train split only**
  - Translation: `Helsinki-NLP/opus-100` (en-ur) turned into instructions in both directions
  - English: `databricks/databricks-dolly-15k`, `yahma/alpaca-cleaned`, `HuggingFaceH4/no_robots`
- Convert everything to `{"messages": [...]}` with a bilingual system prompt ("reply in the user's language").
- Filters: dedup, length limits, **response language = prompt language** (script ratio; translation tasks excepted), A1 `normalize()` on Urdu text, drop broken or empty answers.
- Target mix (tunable): ~45% Urdu, ~35% English, ~20% translation/cross-lingual; ~20–40k examples; 95/5 train/val.
- Decontaminate against M3's judge prompts and references.
- **Done when:** `data/sft/{train,val}` exist, the stats JSON is written (per source, language, task, length), and a manual spot check of ~50 examples passes.

### M3: Evaluation harness and eval set (R6, R7; built before training)
- `perplexity.py`: token-level PPL on fixed 1024-token chunks; works for base, merged models, and base+adapter. All models share the Qwen tokenizer, so PPLs are comparable.
- `eval_sets/bilingual_prompts.jsonl`: **60 prompts** = 3 tasks (QA, summarisation, translation) × 2 languages × 10. Summarisation from XL-Sum **test**; translation from FLORES-200 devtest or OPUS-100 test (en→ur and ur→en); QA hand-written or curated (factual + reasoning + Pakistan-specific). Each prompt stores a reference answer where one exists.
- `generate.py`: one decoding setup for all models (e.g. temp 0.7, top-p 0.9, max 512 new tokens, fixed seed). ChatML for chat models; a fixed completion-style template for the untouched base model (documented in the report).
- `judge.py`: rubric (1–5 for correctness/helpfulness, fluency, language consistency) + pairwise mode with randomised A/B order to reduce position bias; cache every judge call to JSONL.
- `metrics.py`: language-consistency rate, chrF++ (sacrebleu) for translation, response-length stats.
- Run on **Base and Instruct** now → `results/baselines/`.
- **Done when:** baseline PPL, judge scores, and generations exist and a manual read of ~10 judge decisions agrees with the judge.

### M4: Continual pre-training (R4, RQ1)
- `src/train/cpt.py`: HF `Trainer` (or TRL), LoRA config from YAML, fp16, gradient checkpointing, cosine LR (2e-4, 3% warmup), ~64k tokens per optimiser step, eval on Urdu-val and English-val every N steps, checkpoint + **resume** (Kaggle sessions end after ~9–12 h), TensorBoard logs.
- `merge.py`: merge LoRA into base, save fp16 model.
- Order: local smoke test (tiny model or few steps on RTX 3050) → arms A1–A4 → MAIN.
- After each run: PPL (Urdu + English) with M3's harness → `results/cpt/<arm>.json`; export loss curves.
- **Done when:** all arms and MAIN are trained, merged, and evaluated, and the RQ1 plot is drawn.

### M5: Supervised fine-tuning (R5, RQ2)
- `src/train/sft.py`: TRL `SFTTrainer`, ChatML via the tokenizer's chat template, loss on assistant tokens only, LoRA (r=32–64), lr ~1e-4, 2–3 epochs, max length 1024–2048, eval loss on SFT-val.
- Check that the model emits `<|im_end|>` and stops. If it does not (special-token embeddings stay frozen under LoRA), make the embeddings trainable or adjust the setup.
- Runs: **S1** (MAIN CPT → SFT) and **S2** (base → SFT) with identical configs; S3 is a stretch goal.
- **Done when:** S1 and S2 are merged, chat correctly in both languages, and loss curves are saved.

### M6: Evaluation and analysis (R6, R7, RQ1, RQ2)
- Run M3's harness on all models: Base, Instruct, CPT-MAIN (PPL), S2, S1.
- RQ1: Urdu PPL and English PPL vs Urdu share (A0–A4); state settings; justify the 75:25 choice.
- RQ2: S1 vs S2 judge scores per task × language, pairwise win rate, language consistency, chrF++; bootstrap confidence intervals (60 prompts is a small sample).
- Failure-case analysis: hallucinations, code-switching / wrong-language replies, English forgetting, repetition loops; 6–10 annotated examples.
- **Done when:** `results/final/` holds all tables and figures used in the report.

### M7: Model release and live demo (D2, D4)
- Push to HF Hub: CPT-MAIN merged, S1 merged (+ LoRA adapters), model cards (data, licences: UFAL is CC BY-NC-SA, so mark the weights non-commercial; eval results; limitations).
- `app/app.py`: Gradio chat with streaming, RTL display for Urdu, example prompts in both languages, sliders for temperature/max tokens. A 0.5B model runs on CPU, so a free HF Space can host it.
- **Done when:** the Hub links work and the demo runs both locally and on Spaces.

### M8: Technical report and repo polish (D1, D3)
- 4–6 pages: intro, data (stats tables from M1/M2 + A1 data card), method and hyperparameters, loss curves, results (PPL, judge, RQ1, RQ2), failure cases, limitations, reproducibility.
- README with one command per step, and final cleanup of the repo.
- **Done when:** someone else can reproduce the pipeline from the README.

---

## 7. Splitting the work (4-person group)

| Phase | Person 1 | Person 2 | Person 3 | Person 4 |
|---|---|---|---|---|
| 1 | M0 (repo, env, budget test) | M1 (CPT data) | M2 (SFT data) | M3 (eval harness + prompts) |
| 2 | M4 (CPT runs) | M4 support / RQ1 analysis | M5 (SFT runs) | M3 baselines, judge validation |
| 3 | M6 analysis | M7 (Hub + demo) | M8 (report) | M8 (report) / failure cases |

---

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Kaggle/Colab time limits | Checkpoint + resume; small ablation budgets; run arms in parallel on different accounts |
| fp16 NaNs on T4 | Keep LoRA weights fp32, lower LR, gradient clipping 1.0; fallback to fp32 base weights |
| Low disk space locally | Heavy work happens on Kaggle; move A1 raw dumps off D:; set `HF_HOME` |
| Weak or unavailable Urdu SFT data | Several sources + translation pairs; language-consistency filter |
| Judge bias / noise | Fixed rubric, randomised pairwise order, manual agreement check, bootstrap CIs |
| Eval contamination | Eval sets drawn from test splits only; n-gram decontamination of SFT data |
| Model does not stop generating | Check `<|im_end|>` behaviour in M5; trainable embeddings if needed |

---

## 9. Open decisions for the group
1. Which GPU do we actually have (Kaggle T4 only, or Colab Pro / university A100)? This fixes the budgets and LoRA vs full FT.
2. Which judge model and API budget?
3. Deadline. Then we turn the phases into dates.
4. What is the PDF's missing "third dimension"? Our default: English retention + language consistency.
