"""File I/O helpers. Everything is UTF-8 with "\n" line endings, also on Windows."""
import json
from pathlib import Path
from typing import Iterable, Iterator

A1_SEPARATOR = "<|endoftext|>"


def iter_documents(path, separator: str = A1_SEPARATOR) -> Iterator[str]:
    """Stream documents from an Assignment 1 corpus file.

    Documents are separated by a line that holds only `separator`. Empty
    documents are skipped; the separator itself is never returned.
    """
    lines: list[str] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line == separator:
                if lines:
                    yield "\n".join(lines)
                lines = []
            else:
                lines.append(line)
    if lines:
        yield "\n".join(lines)


def write_documents(docs: Iterable[str], path, separator: str = A1_SEPARATOR) -> int:
    """Write documents in the Assignment 1 format; return how many were written."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for doc in docs:
            f.write(doc.rstrip("\n") + "\n" + separator + "\n")
            n += 1
    return n


def read_jsonl(path) -> Iterator[dict]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def write_jsonl(rows: Iterable[dict], path) -> int:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(obj, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
