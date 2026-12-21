"""Module 0 smoke test: imports, Urdu regex support, tiktoken encodings."""
import platform
import sys

import bs4
import matplotlib
import numpy as np
import regex
import requests
import tiktoken
import tqdm

print("python", sys.version.split()[0], platform.platform())
for mod in (regex, np, tqdm, requests, bs4, tiktoken, matplotlib):
    print(f"{mod.__name__:12s} {mod.__version__}")

# regex must understand Unicode properties; GPT-2's \p{L}+ splits a word at its diacritics.
word = "اُردُو"  # اُردُو
print("GPT-2 style \\p{L}+ pieces:", len(regex.findall(r"\p{L}+", word)))
print("[\\p{L}\\p{M}]+ pieces:   ", len(regex.findall(r"[\p{L}\p{M}]+", word)))

# uint16 holds every id below 50,000.
assert np.iinfo(np.uint16).max >= 49_999

text = "کتاب"  # کتاب
print("UTF-8 bytes of کتاب:", len(text.encode("utf-8")))
for name in ("gpt2", "o200k_base"):
    print(f"{name:11s} tokens for کتاب:", len(tiktoken.get_encoding(name).encode(text)))
print("OK")
