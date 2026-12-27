#!/bin/bash
cd /root/work/LLM_project && . /root/venv/bin/activate
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1
LOG=/root/sft_local.log
rm -rf models/sfttest_S1; [ -f models/sft_S1/merged/config.json ] || rm -f results/sft/S1.json
say() { echo "=== $(date '+%F %T') $*" | tee -a $LOG; }
retry() { for n in 1 2 3; do "$@" >> $LOG 2>&1 && return 0; say "FAILED (try $n): $*"; sleep 30; done; return 1; }
for run in S1 S2; do
  [ -f results/sft/$run.json ] && [ -f models/sft_$run/merged/config.json ] || { say "train $run"; retry python -m src.train.sft sft.run=$run || exit 1; }
done
mkdir -p results/generations
gen() { [ -f results/generations/.done_$1 ] && return 0; say "generate $1"; retry python -m src.eval.generate --label "$@" && touch results/generations/.done_$1; }
gen base --model Qwen/Qwen2.5-0.5B --mode base || exit 1
gen instruct --model Qwen/Qwen2.5-0.5B-Instruct || exit 1
gen S2 --model models/sft_S2/merged || exit 1
gen S1 --model models/sft_S1/merged || exit 1
say "metrics"; retry python -m src.eval.metrics --label base --label instruct --label S2 --label S1 || exit 1
for r in S1 S2; do [ -f results/ppl/sft_$r.json ] || { say "ppl sft_$r"; retry python -m src.eval.perplexity --model models/sft_$r/merged --label sft_$r || exit 1; }; done
rm -f results_sft.zip && python -c "import shutil;shutil.make_archive('results_sft','zip','.', 'results')"
mkdir -p /mnt/c/LLM_work/out && cp -r results results_sft.zip /mnt/c/LLM_work/out/ && cp -r models/sft_S1/merged /mnt/c/LLM_work/out/sft_S1_merged && cp -r models/sft_S2/merged /mnt/c/LLM_work/out/sft_S2_merged
say "ALL DONE"
