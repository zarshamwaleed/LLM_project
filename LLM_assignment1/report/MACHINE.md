# Machine used (recorded 2026-10-11)

| Item | Value |
|---|---|
| CPU | 12th Gen Intel Core i5-12500H, 12 cores / 16 threads |
| RAM | 15.6 GB |
| Disk | D: 40 GB (20 GB free at start), C: 406 GB (42 GB free) |
| OS | Windows 11 Pro 10.0.26200 |
| Python | 3.13.4 (venv in `.venv`) |
| Libraries | regex 2026.9.29, numpy 2.5.4, tqdm 4.70.1, requests 2.34.2, beautifulsoup4 4.15.0, tiktoken 0.14.0 (Part C only), matplotlib 3.11.2 |

Tokenizer training (final run, `tokenizer/urdu_bpe.train_log.json`): **378 s (6.3 min) wall-clock** on train.txt
(1,260 MB, 1,486,531 distinct words): 58 s counting words with 15 processes, 320 s for the 49,743 merges.
Peak memory of the training process was under 1 GB (about 765 MB observed during the trial run on the same corpus).
Encoding: train.bin 73 s, val.bin 8 s.
