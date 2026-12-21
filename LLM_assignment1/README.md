# Urdu BPE Tokenizer from Scratch (CS 417, Assignment 1)

**Group:** Zarsham Waleed (466539), Okasha Rehman (453764), Muhammad Faizan Anwar (455259), Muhammad Haadhee Sheeraz Mian (478359)

A byte-level BPE tokenizer for Urdu with a 50,000-token vocabulary, trained on a cleaned Urdu corpus of more than 1 GB.
The tokenizer (`src/bpe.py`) and the normaliser (`src/normalize.py`) are written from scratch, using only the Python standard library, `regex` and `numpy`.

## Large files (shared drive)

`train.txt`, `val.txt`, `test.txt`, `train.bin` and `val.bin`:
https://drive.google.com/drive/folders/1G8noP95E9Ekf45d4WAJtZVOfcVZ-XXrC?usp=sharing

Put them in `data/clean/`. The `.bin` files are flat `uint16` NumPy arrays of token IDs (`np.fromfile(path, dtype=np.uint16)`).

## Layout

| Path | What |
|---|---|
| `src/normalize.py` | `normalize(text)`: Urdu Unicode normalisation |
| `src/bpe.py` | `BPETokenizer`: reference trainer, fast trainer, encode/decode, save/load |
| `src/train_tokenizer.py` | trains the tokenizer on `train.txt` |
| `src/encode_corpus.py` | encodes `train.txt` / `val.txt` to `uint16` `.bin` files |
| `src/analyze_tokenizer.py` | Part C analysis and comparison with GPT-2 / o200k_base |
| `collect/download.py` | downloads the published corpora (resumable, logs SHA-256) |
| `collect/scrape_voa.py` | our own scraper for VOA Urdu (robots.txt, rate limited, logged) |
| `collect/scrape_stats.py` | crawl evidence summary |
| `clean/sources.py` | per-source readers, wiki markup stripper |
| `clean/clean_sources.py` | cleaning stage 1: extract, normalise, filter (per source) |
| `clean/build_splits.py` | cleaning stage 2: deduplicate, split 98/1/1 (seed 1234) |
| `tests/` | unit tests, fast-vs-reference check |
| `run_pipeline.ps1` | runs everything after collection: clean, split, train, encode, analyse, data card, report |
| `package.py` | builds `dist/assignment1.zip` for submission |
| `report/build_report.py` | builds `report.html` / `report.pdf` from the run statistics |
| `tokenizer/urdu_bpe.json` | the trained tokenizer: all 49,743 merges in order |
| `DATA_CARD.md` | corpus data card |
| `report/report.pdf` | the report |

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONIOENCODING = "utf-8"   # Windows console only
```

## Rebuild the tokenizer from train.txt

Put `train.txt` and `val.txt` (from the shared drive) in `data/clean/`, then:

```powershell
# tests: normaliser, tokenizer, fast trainer == reference trainer on a 1 MB sample
.\.venv\Scripts\python.exe -m unittest tests.test_normalize tests.test_bpe
.\.venv\Scripts\python.exe tests\compare_reference.py data\clean\train.txt --vocab-size 1257

# train: 50,000 tokens = 256 bytes + <|endoftext|> + 49,743 merges
.\.venv\Scripts\python.exe src\train_tokenizer.py data\clean\train.txt tokenizer\urdu_bpe.json --vocab-size 50000

# encode the corpus for the next assignment
.\.venv\Scripts\python.exe src\encode_corpus.py tokenizer\urdu_bpe.json data\clean\train.txt data\clean\train.bin
.\.venv\Scripts\python.exe src\encode_corpus.py tokenizer\urdu_bpe.json data\clean\val.txt data\clean\val.bin

# Part C analysis
.\.venv\Scripts\python.exe src\analyze_tokenizer.py tokenizer\urdu_bpe.json data\clean\test.txt
```

Read the encoded files with `np.fromfile("train.bin", dtype=np.uint16)`.

## Rebuild the corpus from scratch (optional)

```powershell
.\.venv\Scripts\python.exe collect\download.py wikipedia https://dumps.wikimedia.org/urwiki/latest/urwiki-latest-pages-articles.xml.bz2
.\.venv\Scripts\python.exe collect\download.py wikisource https://dumps.wikimedia.org/urwikisource/latest/urwikisource-latest-pages-articles.xml.bz2
.\.venv\Scripts\python.exe collect\download.py cc100 https://data.statmt.org/cc-100/ur.txt.xz
.\.venv\Scripts\python.exe collect\download.py ufal https://lindat.mff.cuni.cz/repository/server/api/core/bitstreams/f0fc564f-13e1-4eae-887c-c4ab21672271/content urdu-plain-text-corpus.gz
.\.venv\Scripts\python.exe collect\scrape_voa.py --target-mb 60 --workers 4

foreach ($s in "voa", "wikisource", "wikipedia", "ufal") { .\.venv\Scripts\python.exe clean\clean_sources.py $s }
.\.venv\Scripts\python.exe clean\clean_sources.py cc100 --max-mb 200
.\.venv\Scripts\python.exe clean\build_splits.py
```

Note that the Wikipedia and Wikisource `latest` dumps change over time; we used the dumps of 2026-10-01 (SHA-256 in `logs/downloads.jsonl`).

## Usage

```python
import sys; sys.path.insert(0, "src")
from bpe import BPETokenizer
from normalize import normalize

tok = BPETokenizer.load("tokenizer/urdu_bpe.json")
ids = tok.encode(normalize("اُردُو ہماری قومی زبان ہے۔"))
assert tok.decode(ids) == normalize("اُردُو ہماری قومی زبان ہے۔")
```
