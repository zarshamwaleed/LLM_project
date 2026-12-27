#!/bin/bash
# Full CPT pipeline on the local RTX 4060 (same steps as notebooks/kaggle_cpt.ipynb). Resumable: rerun to continue.
cd /root/work/LLM_project && . /root/venv/bin/activate
export PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1
LOG=/root/cpt_local.log
rm -rf models/speedtest_A1; [ -d models/cpt_A1/adapter ] || rm -f results/cpt/A1.json
say() { echo "=== $(date '+%F %T') $*" | tee -a $LOG; }
retry() { for n in 1 2 3; do "$@" >> $LOG 2>&1 && return 0; say "FAILED (try $n): $*"; sleep 30; done; return 1; }
ppl() { [ -f results/ppl/$1.json ] && return 0; shift_label=$1; shift; say "ppl $shift_label"; retry python -m src.eval.perplexity --label $shift_label "$@"; }
ppl base --model Qwen/Qwen2.5-0.5B
ppl instruct --model Qwen/Qwen2.5-0.5B-Instruct
for run in A1 A2 A3 A4; do
  [ -f results/cpt/$run.json ] || { say "train $run"; retry python -m src.train.cpt cpt.run=$run cpt.save_merged=false || exit 1; }
  ppl cpt_$run --model Qwen/Qwen2.5-0.5B --adapter models/cpt_$run/adapter
done
[ -f results/cpt/MAIN.json ] || { say "train MAIN"; retry python -m src.train.cpt cpt.run=MAIN || exit 1; }
ppl cpt_MAIN --model models/cpt_MAIN/merged
rm -f results_cpt.zip && python -c "import shutil;shutil.make_archive('results_cpt','zip','.', 'results')"
mkdir -p /mnt/c/LLM_work/out && cp -r results results_cpt.zip /mnt/c/LLM_work/out/ && cp -r models/cpt_MAIN/merged /mnt/c/LLM_work/out/cpt_MAIN_merged
say "ALL DONE"
