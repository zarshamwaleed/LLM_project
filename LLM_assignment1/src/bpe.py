"""Byte-level BPE tokenizer for Urdu, written from scratch (Part B).

Vocabulary layout
  0..255     the 256 byte values
  256        <|endoftext|>, never split and never merged
  257..      merges, in the order they were learned (vocab_size 50,000 -> 49,743 merges)

Pre-tokenisation (PATTERN) splits text into words before pairs are counted, so
merges never cross a word boundary. GPT-2's pattern uses \\p{L}+ for words,
which cuts an Urdu word at every diacritic (combining mark, \\p{M}) and at ZWNJ.
Here a word is any run of letters, combining marks and ZWNJ:
    '(?:[sdmt]|ll|ve|re)        English contractions, as in GPT-2
    | ?[\\p{L}\\p{M}\\u200c]+     a word, with its leading space, diacritics kept inside
    | ?\\p{N}+                   a number, with its leading space
    | ?[^\\s\\p{L}\\p{M}\\p{N}\\u200c]+   punctuation and symbols (۔ ، ؟ emoji ...)
    |\\s+(?!\\S)                  whitespace, leaving the last space for the next word
    |\\s+                        any other whitespace
Every character falls in one of these classes, so the words always cover the
whole text and decode(encode(text)) == text.

Training ties: when two pairs have the same count, the greater pair wins,
comparing (bytes of left token, bytes of right token) as tuples of bytes.

Two trainers:
  train_reference  recounts every pair after every merge (slow, obviously correct)
  train            counts each distinct word once, weights it by frequency, keeps
                   an index pair -> words, and updates only the words that
                   contained the merged pair; a lazy max-heap picks the next pair.
encode() caches the ids of every word it has encoded.
"""
import heapq
import json
from collections import Counter, defaultdict

import regex

PATTERN = r"""'(?:[sdmt]|ll|ve|re)| ?[\p{L}\p{M}‌]+| ?\p{N}+| ?[^\s\p{L}\p{M}\p{N}‌]+|\s+(?!\S)|\s+"""
EOT = "<|endoftext|>"
EOT_ID = 256
FIRST_MERGE_ID = 257

_PRETOKENIZE = regex.compile(PATTERN)
# surrogatepass lets even lone surrogates (valid Python str, invalid UTF-8) round-trip.
_ERRORS = "surrogatepass"


def pretokenize(text):
    """Split text (without special tokens) into words."""
    return _PRETOKENIZE.findall(text)


def count_words(text):
    """Counter of words in text; <|endoftext|> separates documents and is not counted."""
    counts = Counter()
    for part in text.split(EOT):
        counts.update(_PRETOKENIZE.findall(part))
    return counts


def merge(ids, pair, new_id):
    """Replace every non-overlapping occurrence of pair in ids, left to right."""
    a, b = pair
    out = []
    i, n = 0, len(ids)
    while i < n:
        if i < n - 1 and ids[i] == a and ids[i + 1] == b:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


def _descending(b):
    """Key that sorts byte strings in reverse order, so a min-heap returns the greatest.

    Reversing each byte (255 - x) flips element order; the trailing 256 makes a
    prefix sort after its extensions, the reverse of how bytes compare.
    """
    return tuple(255 - x for x in b) + (256,)


class BPETokenizer:
    def __init__(self):
        self.merges = []  # [(left id, right id)], the merge i creates id 257 + i
        self.vocab = {i: bytes([i]) for i in range(256)}
        self.vocab[EOT_ID] = EOT.encode("utf-8")
        self.ranks = {}  # pair -> new id
        self.cache = {}  # word -> ids

    # ------------------------------------------------------------ training

    def _add_merge(self, pair):
        new_id = FIRST_MERGE_ID + len(self.merges)
        self.merges.append(pair)
        self.ranks[pair] = new_id
        self.vocab[new_id] = self.vocab[pair[0]] + self.vocab[pair[1]]
        return new_id

    def train_reference(self, text, vocab_size, verbose=False):
        """Reference trainer: every occurrence of every word, every pair recounted after every merge."""
        self.__init__()
        chunks = [list(w.encode("utf-8", _ERRORS)) for part in text.split(EOT) for w in pretokenize(part)]
        while FIRST_MERGE_ID + len(self.merges) < vocab_size:
            stats = {}
            for ids in chunks:
                for pair in zip(ids, ids[1:]):
                    stats[pair] = stats.get(pair, 0) + 1
            if not stats:
                break
            pair = max(stats, key=lambda p: (stats[p], self.vocab[p[0]], self.vocab[p[1]]))
            new_id = self._add_merge(pair)
            chunks = [merge(ids, pair, new_id) for ids in chunks]
            if verbose and len(self.merges) % 100 == 0:
                print(f"reference merge {len(self.merges)}: {self.vocab[new_id]!r} count {stats[pair]}")
        return self

    def train(self, text, vocab_size, verbose=False):
        """Fast trainer on a string."""
        return self.train_from_counts(count_words(text), vocab_size, verbose)

    def train_from_counts(self, word_counts, vocab_size, verbose=False):
        """Fast trainer on a {word: frequency} mapping."""
        self.__init__()
        words = [list(w.encode("utf-8", _ERRORS)) for w in word_counts]
        freqs = list(word_counts.values())

        # Pair counts weighted by word frequency, and pair -> ids of words that contain it.
        # Index lists may keep words that lost the pair; merge() then finds nothing to do.
        stats = defaultdict(int)
        index = defaultdict(list)
        for wi, ids in enumerate(words):
            f = freqs[wi]
            pairs = list(zip(ids, ids[1:]))
            for pair in pairs:
                stats[pair] += f
            for pair in set(pairs):
                index[pair].append(wi)

        # Max-heap of (count, left bytes, right bytes), built from a min-heap with inverted keys.
        # Counts only fall for old pairs, so stale entries are fixed when popped;
        # new pairs (which contain the new id) are pushed right after each merge.
        keys = [_descending(self.vocab[i]) for i in range(257)]
        heap = [(-c, keys[a], keys[b], (a, b)) for (a, b), c in stats.items()]
        heapq.heapify(heap)

        n_merges = vocab_size - FIRST_MERGE_ID
        progress = _progress(n_merges, verbose)
        while len(self.merges) < n_merges:
            pair = None
            while heap:
                neg, _, _, top = heapq.heappop(heap)
                count = stats.get(top, 0)
                if count == -neg:
                    pair = top
                    break
                if count > 0:
                    heapq.heappush(heap, (-count, keys[top[0]], keys[top[1]], top))
            if pair is None:
                break  # every word is a single token
            new_id = self._add_merge(pair)
            keys.append(_descending(self.vocab[new_id]))

            touched = set()
            for wi in set(index.pop(pair)):
                ids = words[wi]
                new = merge(ids, pair, new_id)
                if len(new) == len(ids):
                    continue
                f = freqs[wi]
                old_pairs = list(zip(ids, ids[1:]))
                new_pairs = list(zip(new, new[1:]))
                for p in old_pairs:
                    stats[p] -= f
                for p in new_pairs:
                    stats[p] += f
                for p in set(new_pairs).difference(old_pairs):
                    index[p].append(wi)
                    touched.add(p)
                words[wi] = new
            del stats[pair]
            for p in touched:
                if stats[p] > 0:
                    heapq.heappush(heap, (-stats[p], keys[p[0]], keys[p[1]], p))
            progress(self, pair)
        return self

    # ------------------------------------------------------------ encode / decode

    def _encode_word(self, word):
        ids = self.cache.get(word)
        if ids is None:
            ids = list(word.encode("utf-8", _ERRORS))
            while len(ids) >= 2:
                pair = min(zip(ids, ids[1:]), key=lambda p: self.ranks.get(p, float("inf")))
                if pair not in self.ranks:
                    break
                ids = merge(ids, pair, self.ranks[pair])
            self.cache[word] = ids
        return ids

    def encode_ordinary(self, text):
        """Encode text, treating <|endoftext|> as ordinary characters."""
        out = []
        for word in pretokenize(text):
            out.extend(self._encode_word(word))
        return out

    def encode(self, text):
        """Encode text; every <|endoftext|> becomes the single id 256."""
        out = []
        for i, part in enumerate(text.split(EOT)):
            if i:
                out.append(EOT_ID)
            out.extend(self.encode_ordinary(part))
        return out

    def decode_bytes(self, ids):
        return b"".join(self.vocab[i] for i in ids)

    def decode(self, ids):
        data = self.decode_bytes(ids)
        try:
            return data.decode("utf-8", _ERRORS)
        except UnicodeDecodeError:  # ids cut in the middle of a character
            return data.decode("utf-8", "replace")

    # ------------------------------------------------------------ save / load

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({
                "type": "byte-level BPE",
                "vocab_size": FIRST_MERGE_ID + len(self.merges),
                "pattern": PATTERN,
                "special_tokens": {EOT: EOT_ID},
                "merges": [list(p) for p in self.merges],
            }, f)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if data["pattern"] != PATTERN:
            raise ValueError("tokenizer file was trained with a different pre-tokenisation pattern")
        tok = cls()
        for a, b in data["merges"]:
            tok._add_merge((a, b))
        return tok

    @property
    def vocab_size(self):
        return len(self.vocab)


def _progress(total, verbose):
    """Return a callback that reports training progress with tqdm."""
    if not verbose:
        return lambda tok, pair: None
    from tqdm import tqdm
    bar = tqdm(total=total, unit="merge", mininterval=5)

    def update(tok, pair):
        bar.update(1)
        if len(tok.merges) == total:
            bar.close()
    return update
