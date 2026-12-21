"""Repository paths and cache location.

Call `setup_hf_home()` before importing transformers / datasets / huggingface_hub:
those libraries read HF_HOME once, at import time.
"""
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HF_HOME = ".cache/huggingface"


def repo_path(path) -> Path:
    """Return `path` as an absolute path; relative paths are taken from the repo root."""
    path = Path(path)
    return path if path.is_absolute() else REPO_ROOT / path


def setup_hf_home(cfg: dict | None = None) -> Path:
    """Point HF_HOME at the repo cache unless the environment already sets it.

    Kaggle and Colab set their own cache; locally we keep models on the repo drive.
    """
    if "HF_HOME" not in os.environ:
        rel = (cfg or {}).get("paths", {}).get("hf_home", DEFAULT_HF_HOME)
        os.environ["HF_HOME"] = str(repo_path(rel))
    Path(os.environ["HF_HOME"]).mkdir(parents=True, exist_ok=True)
    return Path(os.environ["HF_HOME"])
