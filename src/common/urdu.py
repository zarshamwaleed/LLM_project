"""Assignment 1's Urdu normaliser, reused unchanged.

The CPT corpus was normalised with LLM_assignment1/src/normalize.py, so Urdu
SFT data and evaluation prompts go through the same function. The module is
loaded from its file path, so A1's other modules (bpe.py, ...) never shadow
anything on sys.path.
"""
import importlib.util

from .paths import REPO_ROOT

A1_NORMALIZE = REPO_ROOT / "LLM_assignment1" / "src" / "normalize.py"


def _load():
    if not A1_NORMALIZE.exists():
        raise FileNotFoundError(f"Assignment 1 normaliser not found at {A1_NORMALIZE}")
    spec = importlib.util.spec_from_file_location("a1_normalize", A1_NORMALIZE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_a1 = _load()


def normalize_urdu(text: str) -> str:
    """Canonical Urdu spelling (see LLM_assignment1/report/NORMALIZATION.md). Idempotent."""
    return _a1.normalize(text)
