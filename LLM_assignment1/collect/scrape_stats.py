"""Summarise the VOA Urdu crawl as evidence of our own collection.

Reads data/raw/voa/crawl_log.jsonl and articles.jsonl and writes
logs/voa_crawl_summary.md: requests, HTTP statuses, crawl period, request
rate, articles kept, text size and the date range of the articles.

Usage:  python collect/scrape_stats.py
"""
import collections
import datetime
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VOA = os.path.join(ROOT, "data", "raw", "voa")


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def main():
    log = list(read_jsonl(os.path.join(VOA, "crawl_log.jsonl")))
    statuses = collections.Counter(str(e.get("status")) for e in log)
    times = sorted(datetime.datetime.fromisoformat(e["utc"]) for e in log)
    hours = (times[-1] - times[0]).total_seconds() / 3600 if len(times) > 1 else 0

    n_articles = text_bytes = 0
    dates = []
    for a in read_jsonl(os.path.join(VOA, "articles.jsonl")):
        n_articles += 1
        text_bytes += len(a["text"].encode("utf-8"))
        if a["date"]:
            dates.append(a["date"][:10])
    dates.sort()

    lines = [
        "# VOA Urdu crawl summary (own collection evidence)",
        "",
        "| Item | Value |",
        "|---|---|",
        "| Site | https://www.urduvoa.com (article pages `/a/...`, listed in the site's sitemaps) |",
        "| Licence | Public domain: VOA-produced text is US-government work |",
        "| robots.txt | obeyed; copy saved in `data/raw/voa/robots.txt` |",
        "| Politeness | 1 connection at first, then 4, then 6 (to finish in time); each connection waits >= 1 s "
        "between requests; identifying User-Agent; robots.txt sets no crawl delay |",
        f"| Crawl period (UTC) | {times[0]:%Y-%m-%d %H:%M} to {times[-1]:%Y-%m-%d %H:%M} ({hours:.1f} h) |",
        f"| Requests | {len(log):,} ({len(log) / max(hours, 1e-9) / 3600:.2f} per second) |",
        f"| HTTP statuses | {', '.join(f'{k}: {v:,}' for k, v in statuses.most_common())} |",
        f"| Articles kept | {n_articles:,} (pages with < 200 characters of text skipped) |",
        f"| Article text | {text_bytes / 1e6:.1f} MB UTF-8 |",
        f"| Article dates | {dates[0] if dates else '-'} to {dates[-1] if dates else '-'} |",
    ]
    out = os.path.join(ROOT, "logs", "voa_crawl_summary.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
