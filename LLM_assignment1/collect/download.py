"""Download a published corpus file into data/raw/<source>/, with resume and a log.

Each finished download appends one JSON line to logs/downloads.jsonl with the
URL, size, SHA-256 and UTC time, which feeds the source table in DATA_CARD.md.

Usage:  python collect/download.py <source-name> <url> [filename]
"""
import datetime
import hashlib
import json
import os
import sys

import requests
from tqdm import tqdm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
HEADERS = {"User-Agent": "NUST-CS417-student-corpus/1.0 (course assignment; contact: raomuhammadfaizananwar@gmail.com)"}
CHUNK = 1 << 20


def download(source, url, filename=None):
    out_dir = os.path.join(ROOT, "data", "raw", source)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, filename or url.rstrip("/").split("/")[-1])
    part = path + ".part"

    done = os.path.getsize(part) if os.path.exists(part) else 0
    headers = dict(HEADERS, Range=f"bytes={done}-") if done else HEADERS
    with requests.get(url, headers=headers, stream=True, timeout=60) as r:
        r.raise_for_status()
        if done and r.status_code != 206:  # server ignored Range: start over
            done = 0
        total = done + int(r.headers.get("Content-Length", 0))
        with open(part, "ab" if done else "wb") as f, tqdm(
            total=total, initial=done, unit="B", unit_scale=True, desc=source, mininterval=5
        ) as bar:
            for chunk in r.iter_content(CHUNK):
                f.write(chunk)
                bar.update(len(chunk))
    os.replace(part, path)

    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            sha.update(chunk)
    record = {
        "source": source,
        "url": url,
        "file": os.path.relpath(path, ROOT),
        "bytes": os.path.getsize(path),
        "sha256": sha.hexdigest(),
        "downloaded_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    }
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    with open(os.path.join(ROOT, "logs", "downloads.jsonl"), "a", encoding="utf-8") as log:
        log.write(json.dumps(record) + "\n")
    print(json.dumps(record))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit("usage: python collect/download.py <source-name> <url> [filename]")
    download(*sys.argv[1:])
