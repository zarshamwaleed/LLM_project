"""Word n-gram overlap between training documents and evaluation documents.

Two tests:
- `overlaps`: any shared 13-gram (GPT-3's rule). Used for short evaluation
  items (judge prompts, references), where one shared 13-gram is a real leak.
- `is_near_duplicate`: at least `min_fraction` of a document's 13-grams occur
  in evaluation documents. Used for CPT pools. The A1 corpus has many
  bot-generated Wikipedia stubs (asteroids, railway stations) built from the
  same sentence templates; under the any-overlap rule 17% of the Urdu pool was
  dropped for sharing a template sentence (median overlap 12.5% of the
  document), which is genre, not leakage.
"""
from typing import Iterable


def _h(gram: tuple) -> int:
    # Python's hash() is salted per process. That is fine here: an index is
    # always built and queried in the same process, and it is ~20x faster
    # than a cryptographic hash over tens of millions of n-grams.
    return hash(gram)


def ngram_hashes(text: str, n: int) -> set[int]:
    words = text.split()
    if len(words) < n:
        return {_h(tuple(words))} if words else set()
    return {_h(tuple(words[i:i + n])) for i in range(len(words) - n + 1)}


class NgramIndex:
    def __init__(self, n: int = 13):
        self.n = n
        self.hashes: set[int] = set()

    def add_all(self, texts: Iterable[str]) -> "NgramIndex":
        for text in texts:
            self.hashes |= ngram_hashes(text, self.n)
        return self

    def overlap_fraction(self, text: str) -> float:
        """Share of the text's n-grams that also occur in the indexed documents."""
        words = text.split()
        n = self.n
        if len(words) < n:
            return float(bool(words) and _h(tuple(words)) in self.hashes)
        grams = [_h(tuple(words[i:i + n])) for i in range(len(words) - n + 1)]
        return sum(g in self.hashes for g in grams) / len(grams)

    def is_near_duplicate(self, text: str, min_fraction: float) -> bool:
        return self.overlap_fraction(text) >= min_fraction

    def overlaps(self, text: str) -> bool:
        words = text.split()
        n = self.n
        if len(words) < n:
            return bool(words) and _h(tuple(words)) in self.hashes
        return any(_h(tuple(words[i:i + n])) in self.hashes for i in range(len(words) - n + 1))
