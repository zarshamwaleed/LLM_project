"""Write DATA_CARD.md from the cleaning statistics.

Reads data/clean/stage1/*.stats.json, data/clean/corpus_stats.json,
logs/downloads.jsonl and data/raw/voa/crawl_log.jsonl.

Usage:  python clean/make_data_card.py
"""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STAGE1 = os.path.join(ROOT, "data", "clean", "stage1")
ORDER = ["voa", "wikisource", "wikipedia", "ufal", "cc100"]
DRIVE = "https://drive.google.com/drive/folders/1G8noP95E9Ekf45d4WAJtZVOfcVZ-XXrC?usp=sharing"

INFO = {
    "voa": ("VOA Urdu (**own scraping**)", "News", "https://www.urduvoa.com (article pages from its sitemaps)",
            "Public domain (US-government work)"),
    "wikisource": ("Urdu Wikisource dump 2026-10-01", "Literature, poetry",
                   "https://dumps.wikimedia.org/urwikisource/latest/", "CC BY-SA 4.0; works mostly public domain"),
    "wikipedia": ("Urdu Wikipedia dump 2026-10-01", "Encyclopedia", "https://dumps.wikimedia.org/urwiki/latest/",
                  "CC BY-SA 4.0 / GFDL"),
    "ufal": ("UFAL Urdu Monolingual Corpus (2014)", "Mixed: news, religion, literature, forums",
             "http://hdl.handle.net/11858/00-097C-0000-0023-65A9-5", "CC BY-NC-SA 3.0"),
    "cc100": ("CC-100 Urdu (first 350 MB of clean text)", "Web crawl", "https://data.statmt.org/cc-100/ur.txt.xz",
              "Common Crawl terms of use"),
}


def mb(n):
    return f"{n / 1e6:,.1f}"


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def main():
    s1 = {s: json.load(open(os.path.join(STAGE1, f"{s}.stats.json"), encoding="utf-8")) for s in ORDER}
    corpus = json.load(open(os.path.join(ROOT, "data", "clean", "corpus_stats.json"), encoding="utf-8"))
    s2 = corpus["per_source"]
    t = corpus["total"]

    downloads = {}
    for d in read_jsonl(os.path.join(ROOT, "logs", "downloads.jsonl")):
        if not d["file"].endswith("license.txt"):
            downloads[d["source"]] = d
    crawl = list(read_jsonl(os.path.join(ROOT, "data", "raw", "voa", "crawl_log.jsonl")))
    crawl_dates = sorted({c["utc"][:10] for c in crawl})

    def collected(s):
        if s == "voa":
            return f"{crawl_dates[0]} to {crawl_dates[-1]}" if crawl_dates[0] != crawl_dates[-1] else crawl_dates[0]
        return downloads[s]["downloaded_utc"][:10]

    def raw_size(s):
        if s == "voa":
            return f"{mb(s1[s]['bytes_raw'])} MB article text ({len(crawl):,} pages fetched)"
        return f"{mb(downloads[s]['bytes'])} MB compressed; {mb(s1[s]['bytes_raw'])} MB read"

    L = []
    L.append("# Data card: Urdu corpus for the CS 417 BPE tokenizer\n")
    L.append(f"**{mb(t['bytes'])} MB** of cleaned, normalised Urdu text (UTF-8) in **{t['docs']:,} documents**, "
             f"**{t['words']:,} words** and **{t['unique_words']:,} unique words** (whitespace-separated). "
             f"Split by document 98 / 1 / 1 with `random.Random({corpus['seed']})`; each document ends with "
             "`<|endoftext|>`. Built by `collect/`, `clean/clean_sources.py` and `clean/build_splits.py`. "
             f"Files: {DRIVE}\n")

    L.append("## Sources\n")
    L.append("| Source | Genre | URL | Licence | Collected | Raw size | Cleaned MB | Share |")
    L.append("|---|---|---|---|---|---|---:|---:|")
    for s in ORDER:
        name, genre, url, lic = INFO[s]
        L.append(f"| {name} | {genre} | {url} | {lic} | {collected(s)} | {raw_size(s)} | "
                 f"{mb(s2[s]['bytes_out'])} | {100 * s2[s]['bytes_out'] / t['bytes']:.1f}% |")
    L.append("\nOwn collection: `collect/scrape_voa.py` read the site's sitemaps, obeyed robots.txt (copy saved in "
             "`data/raw/voa/robots.txt`), identified itself in the User-Agent and used at most 6 connections, each "
             "waiting 1 s between requests. Every request is logged in `data/raw/voa/crawl_log.jsonl`; "
             "`logs/voa_crawl_summary.md` and `report/figures/` hold the evidence. No personal data, logins or paywalls.\n")

    L.append("## Totals\n")
    L.append("| Split | Text MB | File MB | Documents | Words |")
    L.append("|---|---:|---:|---:|---:|")
    for name, v in corpus["splits"].items():
        L.append(f"| `{name}.txt` | {mb(v['bytes'])} | {mb(corpus['file_bytes'][name])} | {v['docs']:,} | {v['words']:,} |")
    L.append(f"| **total** | **{mb(t['bytes'])}** | **{mb(sum(corpus['file_bytes'].values()))}** | **{t['docs']:,}** | "
             f"**{t['words']:,}** |\n")

    L.append("## Cleaning steps and what each removed (MB)\n")
    L.append("| Step | " + " | ".join(ORDER) + " | Total | Removed |")
    L.append("|---|" + "---:|" * (len(ORDER) + 2))
    rows = [
        ("Raw input read (wikitext / JSON text / plain text)", lambda s: s1[s]["bytes_raw"]),
        ("1. Extract: strip wiki markup, templates, tables, references", lambda s: s1[s]["bytes_extracted"]),
        ("2. Normalise (`normalize.py`)", lambda s: s1[s]["bytes_normalized"]),
        ("3. Filter lines mostly not Urdu script", lambda s: s1[s]["bytes_line_filtered"]),
        ("3b. Drop docs < 100 chars or without Urdu-only letters", lambda s: s1[s]["bytes_doc_filtered"]),
        ("4a. Remove exact duplicate documents", lambda s: s2[s]["bytes_in"] - s2[s]["dup_bytes"]),
        ("4b. Remove lines repeated in >= 3 docs (keep first)",
         lambda s: s2[s]["bytes_in"] - s2[s]["dup_bytes"] - s2[s]["boilerplate_line_bytes"]),
        ("4c. Drop docs < 100 chars after 4b", lambda s: s2[s]["bytes_out"]),
    ]
    prev = None
    for name, f in rows:
        vals = [f(s) for s in ORDER]
        removed = "" if prev is None else mb(prev - sum(vals))
        L.append(f"| {name} | " + " | ".join(mb(v) for v in vals) + f" | {mb(sum(vals))} | {removed} |")
        prev = sum(vals)
    dup_docs = sum(s2[s]["dup_docs"] for s in ORDER)
    L.append(f"\nDocuments: {sum(s1[s]['docs_in'] for s in ORDER):,} read, "
             f"{sum(s1[s]['docs_out'] for s in ORDER):,} after filters, {dup_docs:,} exact duplicates removed, "
             f"{t['docs']:,} final. Step 2 can add bytes, because Arabic presentation forms expand into base letters. "
             "Step 5, the split, removes nothing.\n")

    L.append("## Known gaps and biases\n")
    L.append(
        f"- **Encyclopedic text dominates** ({100 * s2['wikipedia']['bytes_out'] / t['bytes']:.0f}%). Many Urdu "
        "Wikipedia pages are short bot-generated stubs (villages, asteroids, towns) with near-identical "
        "sentence templates; step 4b removes the repeated lines, but the template style remains.\n"
        "- **UFAL is shuffled sentences.** It has no document boundaries, so every 30 consecutive sentences form a "
        "pseudo-document with no coherence across sentences. Its share is capped at 300 MB for this reason.\n"
        "- **Web text (CC-100) is noisy**: forums, ads and SEO pages remain after filtering; only the first "
        "350 MB of clean text is used.\n"
        "- **News comes from one outlet** (VOA, US-government funded, 2011–2025), so its topics and framing "
        "follow one editorial line.\n"
        "- **Missing registers:** almost no informal social-media Urdu, no Roman Urdu (filtered out by design: "
        "Latin-script lines are dropped), little spoken or dialectal language, and poetry only from Wikisource.\n"
        "- **Normalisation choices:** all digits are ASCII and Arabic heh is mapped to gol heh, so text typed with "
        "U+0647 for do-chashmi heh (پهر) becomes پہر.\n"
        "- **Licences:** UFAL is non-commercial (CC BY-NC-SA) and Wikipedia/Wikisource are share-alike. "
        "The corpus stays inside the course.\n")
    out = os.path.join(ROOT, "DATA_CARD.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
