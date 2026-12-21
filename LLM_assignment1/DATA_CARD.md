# Data card: Urdu corpus for the CS 417 BPE tokenizer

**1,275.2 MB** of cleaned, normalised Urdu text (UTF-8) in **704,860 documents**, **154,155,879 words** and **2,349,942 unique words** (whitespace-separated). Split by document 98 / 1 / 1 with `random.Random(1234)`; each document ends with `<|endoftext|>`. Built by `collect/`, `clean/clean_sources.py` and `clean/build_splits.py`. Files: https://drive.google.com/drive/folders/1G8noP95E9Ekf45d4WAJtZVOfcVZ-XXrC?usp=sharing

## Sources

| Source | Genre | URL | Licence | Collected | Raw size | Cleaned MB | Share |
|---|---|---|---|---|---|---:|---:|
| VOA Urdu (**own scraping**) | News | https://www.urduvoa.com (article pages from its sitemaps) | Public domain (US-government work) | 2026-10-11 | 61.4 MB article text (10,893 pages fetched) | 60.3 | 4.7% |
| Urdu Wikisource dump 2026-10-01 | Literature, poetry | https://dumps.wikimedia.org/urwikisource/latest/ | CC BY-SA 4.0; works mostly public domain | 2026-10-11 | 10.5 MB compressed; 49.3 MB read | 44.2 | 3.5% |
| Urdu Wikipedia dump 2026-10-01 | Encyclopedia | https://dumps.wikimedia.org/urwiki/latest/ | CC BY-SA 4.0 / GFDL | 2026-10-11 | 476.8 MB compressed; 2,135.2 MB read | 545.9 | 42.8% |
| UFAL Urdu Monolingual Corpus (2014) | Mixed: news, religion, literature, forums | http://hdl.handle.net/11858/00-097C-0000-0023-65A9-5 | CC BY-NC-SA 3.0 | 2026-10-11 | 223.8 MB compressed; 299.9 MB read | 299.7 | 23.5% |
| CC-100 Urdu (first 350 MB of clean text) | Web crawl | https://data.statmt.org/cc-100/ur.txt.xz | Common Crawl terms of use | 2026-10-11 | 926.8 MB compressed; 352.8 MB read | 325.1 | 25.5% |

Own collection: `collect/scrape_voa.py` read the site's sitemaps, obeyed robots.txt (copy saved in `data/raw/voa/robots.txt`), identified itself in the User-Agent and used at most 6 connections, each waiting 1 s between requests. Every request is logged in `data/raw/voa/crawl_log.jsonl`; `logs/voa_crawl_summary.md` and `report/figures/` hold the evidence. No personal data, logins or paywalls.

## Totals

| Split | Text MB | File MB | Documents | Words |
|---|---:|---:|---:|---:|
| `train.txt` | 1,249.8 | 1,260.1 | 691,019 | 151,082,741 |
| `val.txt` | 13.0 | 13.1 | 6,968 | 1,571,428 |
| `test.txt` | 12.4 | 12.5 | 6,873 | 1,501,710 |
| **total** | **1,275.2** | **1,285.8** | **704,860** | **154,155,879** |

## Cleaning steps and what each removed (MB)

| Step | voa | wikisource | wikipedia | ufal | cc100 | Total | Removed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Raw input read (wikitext / JSON text / plain text) | 61.4 | 49.3 | 2,135.2 | 299.9 | 352.8 | 2,898.6 |  |
| 1. Extract: strip wiki markup, templates, tables, references | 61.4 | 45.0 | 620.9 | 299.9 | 352.8 | 1,380.0 | 1,518.6 |
| 2. Normalise (`normalize.py`) | 61.3 | 44.7 | 616.3 | 300.1 | 352.3 | 1,374.7 | 5.2 |
| 3. Filter lines mostly not Urdu script | 61.3 | 44.5 | 602.1 | 300.0 | 351.8 | 1,359.8 | 14.9 |
| 3b. Drop docs < 100 chars or without Urdu-only letters | 61.0 | 44.5 | 582.4 | 300.0 | 350.0 | 1,337.8 | 22.0 |
| 4a. Remove exact duplicate documents | 60.7 | 44.4 | 582.2 | 300.0 | 349.7 | 1,337.0 | 0.9 |
| 4b. Remove lines repeated in >= 3 docs (keep first) | 60.3 | 44.2 | 554.6 | 299.7 | 325.2 | 1,284.0 | 52.9 |
| 4c. Drop docs < 100 chars after 4b | 60.3 | 44.2 | 545.9 | 299.7 | 325.1 | 1,275.2 | 8.8 |

Documents: 939,785 read, 769,038 after filters, 508 exact duplicates removed, 704,860 final. Step 2 can add bytes, because Arabic presentation forms expand into base letters. Step 5, the split, removes nothing.

## Known gaps and biases

- **Encyclopedic text dominates** (43%). Many Urdu Wikipedia pages are short bot-generated stubs (villages, asteroids, towns) with near-identical sentence templates; step 4b removes the repeated lines, but the template style remains.
- **UFAL is shuffled sentences.** It has no document boundaries, so every 30 consecutive sentences form a pseudo-document with no coherence across sentences. Its share is capped at 300 MB for this reason.
- **Web text (CC-100) is noisy**: forums, ads and SEO pages remain after filtering; only the first 350 MB of clean text is used.
- **News comes from one outlet** (VOA, US-government funded, 2011–2025), so its topics and framing follow one editorial line.
- **Missing registers:** almost no informal social-media Urdu, no Roman Urdu (filtered out by design: Latin-script lines are dropped), little spoken or dialectal language, and poetry only from Wikisource.
- **Normalisation choices:** all digits are ASCII and Arabic heh is mapped to gol heh, so text typed with U+0647 for do-chashmi heh (پهر) becomes پہر.
- **Licences:** UFAL is non-commercial (CC BY-NC-SA) and Wikipedia/Wikisource are share-alike. The corpus stays inside the course.
