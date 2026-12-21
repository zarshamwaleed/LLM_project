"""Scrape VOA Urdu (www.urduvoa.com) news articles: our own collection for Part A.

Why VOA Urdu: text produced by the Voice of America is US-government work and in
the public domain, and robots.txt allows article pages (/a/...).

Politeness: obeys robots.txt (which sets no crawl delay), uses at most
--workers connections, each waiting at least DELAY seconds between its
requests, identifies itself in the User-Agent, and resumes where it stopped,
so no page is fetched twice.

Outputs in data/raw/voa/:
  robots.txt        copy of robots.txt at crawl time
  urls.txt          article URLs from the sitemaps, newest first
  articles.jsonl    one article per line: url, title, date, text, fetched_utc
  crawl_log.jsonl   one line per request: url, status, bytes, utc time (evidence)

Usage:  python collect/scrape_voa.py --target-mb 60 --workers 4
"""
import argparse
import datetime
import gzip
import json
import os
import re
import threading
import time
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor

import requests
from bs4 import BeautifulSoup

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "raw", "voa")
SITE = "https://www.urduvoa.com"
USER_AGENT = "NUST-CS417-student-corpus/1.0 (course assignment; contact: raomuhammadfaizananwar@gmail.com)"
DELAY = 1.0  # seconds between requests
MIN_CHARS = 200  # skip video-only pages with almost no text
JUNK = "script, style, figure, aside, .wsw__embed, .media-block, .infographics, .media-pholder"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def get(session, url):
    r = session.get(url, timeout=30)
    time.sleep(DELAY)
    return r


def save_robots(session):
    r = get(session, SITE + "/robots.txt")
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"# fetched {now()} from {SITE}/robots.txt, HTTP {r.status_code}\n{r.text}")
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(r.text.splitlines())
    return rp


def sitemap_urls(session):
    """Article URLs from the numbered sitemaps; sitemap 1 is the newest."""
    path = os.path.join(OUT, "urls.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read().split()
    index = get(session, SITE + "/sitemap.xml").text
    urls = []
    for loc in re.findall(r"<loc>([^<]+_\d+\.xml\.gz)</loc>", index):
        data = get(session, loc).content
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        urls += [u.decode() for u in re.findall(rb"<loc>([^<]+/a/[^<]+)</loc>", data)]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(urls) + "\n")
    return urls


def extract(html):
    """Return (title, date, text) of an article page, or None if it has no body."""
    soup = BeautifulSoup(html, "html.parser")
    body = soup.select_one("div.wsw")
    if body is None:
        return None
    for junk in body.select(JUNK):
        junk.decompose()
    paragraphs = [p.get_text(" ", strip=True) for p in body.find_all(["p", "h2", "h3", "li"])]
    paragraphs = [p for p in paragraphs if p]
    if not paragraphs:
        paragraphs = [line.strip() for line in body.get_text("\n").splitlines() if line.strip()]
    h1 = soup.select_one("h1")
    time_tag = soup.select_one("time[datetime]")
    title = h1.get_text(" ", strip=True) if h1 else ""
    date = time_tag["datetime"] if time_tag else ""
    return title, date, "\n".join(paragraphs)


def already_done(path, key="url"):
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    done.add(json.loads(line)[key])
                except (ValueError, KeyError):
                    pass  # half-written last line after a crash
    return done


def text_bytes(path):
    total = 0
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    total += len(json.loads(line)["text"].encode("utf-8"))
                except (ValueError, KeyError):
                    pass
    return total


_local = threading.local()


def thread_session():
    """One requests.Session per worker thread (sessions are not thread-safe)."""
    if not hasattr(_local, "session"):
        _local.session = requests.Session()
        _local.session.headers["User-Agent"] = USER_AGENT
    return _local.session


def fetch(url, robots):
    """Fetch one article. Returns (log entry, article record or None)."""
    entry = {"url": url, "utc": now()}
    if not robots.can_fetch(USER_AGENT, url):
        entry["status"] = "disallowed-by-robots"
        return entry, None
    try:
        r = get(thread_session(), url)
    except requests.RequestException as e:
        entry["status"] = f"error: {type(e).__name__}"
        time.sleep(10)
        return entry, None
    entry.update(status=r.status_code, bytes=len(r.content), kept_chars=0)
    page = extract(r.text) if r.status_code == 200 else None
    if not page or len(page[2]) < MIN_CHARS:
        return entry, None
    title, date, text = page
    entry["kept_chars"] = len(text)
    return entry, {"url": url, "title": title, "date": date, "text": text, "fetched_utc": entry["utc"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-mb", type=float, default=120, help="stop after this much article text")
    ap.add_argument("--workers", type=int, default=1, help="parallel connections, each waits DELAY s between requests")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    session = thread_session()
    robots = save_robots(session)
    urls = sitemap_urls(session)
    articles_path = os.path.join(OUT, "articles.jsonl")
    log_path = os.path.join(OUT, "crawl_log.jsonl")
    done = already_done(log_path)
    todo = [u for u in urls if u not in done]
    collected = text_bytes(articles_path)
    target = int(args.target_mb * 1e6)
    print(f"{len(urls)} article urls, {len(done)} already fetched, {collected / 1e6:.1f} MB collected, "
          f"{args.workers} workers")

    batch = args.workers * 25
    with open(articles_path, "a", encoding="utf-8") as articles, \
            open(log_path, "a", encoding="utf-8") as log, \
            ThreadPoolExecutor(args.workers) as pool:
        for start in range(0, len(todo), batch):
            if collected >= target:
                break
            for entry, article in pool.map(lambda u: fetch(u, robots), todo[start:start + batch]):
                log.write(json.dumps(entry) + "\n")
                if article:
                    articles.write(json.dumps(article, ensure_ascii=False) + "\n")
                    collected += len(article["text"].encode("utf-8"))
            articles.flush()
            log.flush()
            print(f"{now()}  url {len(done) + start + batch}/{len(urls)}  {collected / 1e6:.1f} MB", flush=True)
    print(f"done: {collected / 1e6:.1f} MB of article text")


if __name__ == "__main__":
    main()
