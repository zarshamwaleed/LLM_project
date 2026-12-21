"""YAML config loading with inheritance and command-line overrides.

A config may start with `extends: other.yaml` (path relative to the config file).
The child is deep-merged on top of the parent: dicts merge key by key, every
other value (lists included) is replaced.

Overrides use dotted keys, values parsed as YAML:  `train.lr=1e-4  data.mix=[0.75,0.25]`
"""
import copy
from pathlib import Path

import yaml

from .paths import repo_path


def deep_merge(base: dict, override: dict) -> dict:
    """Return a new dict: `override` merged on top of `base`."""
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def _load(path: Path, seen: set) -> dict:
    path = path.resolve()
    if path in seen:
        raise ValueError(f"circular `extends` at {path}")
    seen.add(path)
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    parent = cfg.pop("extends", None)
    if parent is None:
        return cfg
    return deep_merge(_load(path.parent / parent, seen), cfg)


def set_by_dotted_key(cfg: dict, dotted: str, value) -> None:
    keys = dotted.split(".")
    node = cfg
    for key in keys[:-1]:
        node = node.setdefault(key, {})
        if not isinstance(node, dict):
            raise KeyError(f"{dotted}: '{key}' is not a mapping")
    node[keys[-1]] = value


def get(cfg: dict, dotted: str, default=None):
    """Read a dotted key, e.g. get(cfg, "paths.data")."""
    node = cfg
    for key in dotted.split("."):
        if not isinstance(node, dict) or key not in node:
            return default
        node = node[key]
    return node


def load_config(path, overrides: list[str] | None = None) -> dict:
    """Load a YAML config (following `extends`) and apply `key=value` overrides."""
    cfg = _load(repo_path(path), set())
    for item in overrides or []:
        if "=" not in item:
            raise ValueError(f"override must look like key=value, got {item!r}")
        key, raw = item.split("=", 1)
        set_by_dotted_key(cfg, key.strip(), yaml.safe_load(raw))
    cfg["_config_path"] = str(path)
    return cfg


def save_config(cfg: dict, path) -> None:
    """Write the resolved config next to a run's outputs, for reproducibility."""
    path = repo_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
