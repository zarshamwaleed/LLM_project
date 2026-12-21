"""Build the submission archive dist/assignment1.zip (code, tokenizer, data card, report, evidence).

The large files (data/clean/train.txt, val.txt, test.txt, train.bin, val.bin) go to the shared drive instead.

Usage:  python package.py
"""
import glob
import os
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
ITEMS = [
    "README.md", "DATA_CARD.md", "requirements.txt", "run_pipeline.ps1", "package.py",
    "src/*.py", "collect/*.py", "clean/*.py", "tests/*.py",
    "tokenizer/urdu_bpe.json", "tokenizer/urdu_bpe.train_log.json",
    "report/report.pdf", "report/report.html", "report/build_report.py", "report/text.json",
    "report/MACHINE.md", "report/NORMALIZATION.md", "report/figures/*", "report/analysis/*",
    "data/raw/SOURCES.md", "data/raw/voa/robots.txt", "data/raw/voa/crawl_log.jsonl",
    "data/clean/corpus_stats.json", "data/clean/train.stats.json", "data/clean/val.stats.json",
    "data/clean/stage1/*.stats.json",
    "logs/downloads.jsonl", "logs/voa_crawl_summary.md", "logs/reference_check.json", "logs/sample_1mb.txt",
]
LARGE = ["data/clean/train.txt", "data/clean/val.txt", "data/clean/test.txt", "data/clean/train.bin",
         "data/clean/val.bin"]


def main():
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", "assignment1.zip")
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for pattern in ITEMS:
            paths = sorted(glob.glob(os.path.join(ROOT, pattern)))
            if not paths:
                print("missing:", pattern)
            for p in paths:
                if os.path.isfile(p):
                    z.write(p, os.path.join("assignment1", os.path.relpath(p, ROOT)))
                    n += 1
    print(f"{n} files, {os.path.getsize(out) / 1e6:.1f} MB -> {out}")
    print("Upload to the shared drive:")
    for p in LARGE:
        print(f"  {os.path.getsize(os.path.join(ROOT, p)) / 1e6:10,.1f} MB  {p}")


if __name__ == "__main__":
    main()
