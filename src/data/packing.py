"""Turn a mix manifest into packed training blocks.

A mix = the first `urdu_docs` documents of the Urdu pool + the first
`english_docs` of the English pool, shuffled together with the mix seed.
Documents are tokenised, each followed by <|endoftext|>, concatenated, and cut
into blocks of `seq_len` tokens (the last partial block is dropped). This is
standard CPT packing; attention is not masked between documents in a block.
"""
import hashlib
import itertools
import random
from pathlib import Path

import numpy as np

from src.common.io import read_json, read_jsonl


def file_sha256(path, chunk=1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def read_prefix(path, n: int) -> list[str]:
    return [row["text"] for row in itertools.islice(read_jsonl(path), n)]


def mix_documents(manifest: dict, data_dir, verify: bool = True) -> list[str]:
    data_dir = Path(data_dir)
    if verify:
        for lang, info in manifest["pools"].items():
            actual = file_sha256(data_dir / info["file"])
            if actual != info["sha256"]:
                raise ValueError(f"{lang} pool differs from the one the manifest was built on")
    docs = (read_prefix(data_dir / manifest["pools"]["urdu"]["file"], manifest["urdu_docs"])
            + read_prefix(data_dir / manifest["pools"]["english"]["file"], manifest["english_docs"]))
    random.Random(manifest["seed"]).shuffle(docs)
    return docs


def tokenize(tokenizer, docs: list[str], batch_size: int = 512) -> list[list[int]]:
    out = []
    for i in range(0, len(docs), batch_size):
        out.extend(tokenizer(docs[i:i + batch_size], add_special_tokens=False)["input_ids"])
    return out


def pack(token_lists: list[list[int]], seq_len: int, eos_id: int) -> np.ndarray:
    """Concatenate documents (each + eos) and cut into [n_blocks, seq_len] int32 blocks."""
    total = sum(len(ids) + 1 for ids in token_lists)
    flat = np.empty(total, dtype=np.int32)
    pos = 0
    for ids in token_lists:
        flat[pos:pos + len(ids)] = ids
        pos += len(ids)
        flat[pos] = eos_id
        pos += 1
    n_blocks = total // seq_len
    return flat[: n_blocks * seq_len].reshape(n_blocks, seq_len)


def packed_blocks(tokenizer, docs: list[str], seq_len: int, cache=None) -> np.ndarray:
    """Tokenise + pack, reusing a cached .npy file if one is given and exists."""
    if cache is not None and Path(cache).exists():
        return np.load(cache)
    blocks = pack(tokenize(tokenizer, docs), seq_len, tokenizer.convert_tokens_to_ids("<|endoftext|>"))
    if cache is not None:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        np.save(cache, blocks)
    return blocks


def load_mix_blocks(manifest_path, data_dir, tokenizer, cache_dir=None) -> np.ndarray:
    manifest = read_json(manifest_path)
    cache = Path(cache_dir) / f"{manifest['run']}_{manifest['seq_len']}.npy" if cache_dir else None
    if cache is not None and cache.exists():
        return np.load(cache)
    docs = mix_documents(manifest, data_dir)
    return packed_blocks(tokenizer, docs, manifest["seq_len"], cache)


class BlockDataset:
    """Minimal map-style dataset over packed blocks, for transformers.Trainer."""

    def __init__(self, blocks: np.ndarray):
        self.blocks = blocks

    def __len__(self):
        return len(self.blocks)

    def __getitem__(self, i):
        import torch

        ids = torch.from_numpy(self.blocks[i].astype(np.int64))
        return {"input_ids": ids, "labels": ids.clone(), "attention_mask": torch.ones_like(ids)}
