"""Print (and save) the software and hardware this run sees.

Usage:  python -m src.tools.check_env [--out results/m0/env_local.json]
"""
import argparse
import importlib
import platform
import shutil
import sys

from src.common.io import write_json
from src.common.paths import REPO_ROOT, repo_path, setup_hf_home

LIBRARIES = [
    "torch", "transformers", "tokenizers", "peft", "trl", "datasets", "accelerate",
    "huggingface_hub", "safetensors", "numpy", "regex", "yaml", "sacrebleu", "ftfy",
]


def library_versions() -> dict:
    out = {}
    for name in LIBRARIES:
        try:
            out[name] = getattr(importlib.import_module(name), "__version__", "?")
        except ImportError:
            out[name] = None
    return out


def gpu_info() -> dict:
    try:
        import torch
    except ImportError:
        return {"available": False}
    if not torch.cuda.is_available():
        return {"available": False, "torch_cuda_build": torch.version.cuda}
    gpus = []
    for i in range(torch.cuda.device_count()):
        p = torch.cuda.get_device_properties(i)
        gpus.append({"name": p.name, "vram_gb": round(p.total_memory / 2**30, 1),
                     "capability": f"{p.major}.{p.minor}"})
    return {"available": True, "torch_cuda_build": torch.version.cuda,
            "bf16_supported": torch.cuda.is_bf16_supported(), "devices": gpus}


def disk_free_gb(path) -> float:
    return round(shutil.disk_usage(path).free / 2**30, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=None, help="optional JSON output path")
    args = parser.parse_args()

    hf_home = setup_hf_home()
    info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_count": __import__("os").cpu_count(),
        "libraries": library_versions(),
        "gpu": gpu_info(),
        "hf_home": str(hf_home),
        "disk_free_gb": {"repo": disk_free_gb(REPO_ROOT), "hf_home": disk_free_gb(hf_home)},
        "a1_corpus_present": all(
            (REPO_ROOT / "LLM_assignment1/data/clean" / f).exists()
            for f in ("train.txt", "val.txt", "test.txt")),
    }
    for key, value in info.items():
        print(f"{key:18} {value}")
    if args.out:
        write_json(info, repo_path(args.out))


if __name__ == "__main__":
    main()
