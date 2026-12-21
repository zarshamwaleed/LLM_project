"""Unit tests for src/common. Run:  python -m pytest tests -q"""
import textwrap

import pytest

from src.common.config import deep_merge, get, load_config
from src.common.io import iter_documents, read_jsonl, write_documents, write_jsonl
from src.common.langid import arabic_ratio, detect_language, has_urdu_letters, script_counts
from src.common.urdu import normalize_urdu


# ---------------------------------------------------------------- config
def test_deep_merge_merges_dicts_and_replaces_lists():
    base = {"a": {"x": 1, "y": 2}, "l": [1, 2]}
    out = deep_merge(base, {"a": {"y": 3}, "l": [9]})
    assert out == {"a": {"x": 1, "y": 3}, "l": [9]}
    assert base == {"a": {"x": 1, "y": 2}, "l": [1, 2]}  # not mutated


def test_load_config_extends_and_overrides(tmp_path):
    (tmp_path / "parent.yaml").write_text("seed: 1\ntrain: {lr: 0.1, epochs: 2}\n", encoding="utf-8")
    (tmp_path / "child.yaml").write_text("extends: parent.yaml\ntrain: {lr: 0.2}\n", encoding="utf-8")
    cfg = load_config(tmp_path / "child.yaml", ["train.epochs=5", "new.key=[1,2]"])
    assert cfg["seed"] == 1
    assert cfg["train"] == {"lr": 0.2, "epochs": 5}
    assert get(cfg, "new.key") == [1, 2]
    assert get(cfg, "missing.key", "d") == "d"


def test_circular_extends_is_an_error(tmp_path):
    (tmp_path / "a.yaml").write_text("extends: b.yaml\n", encoding="utf-8")
    (tmp_path / "b.yaml").write_text("extends: a.yaml\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(tmp_path / "a.yaml")


def test_repo_configs_load():
    cfg = load_config("configs/m0_throughput.yaml")
    assert cfg["models"]["base"] == "Qwen/Qwen2.5-0.5B"
    assert cfg["throughput"]["mode"] == "lora"


# ---------------------------------------------------------------- io
def test_documents_roundtrip(tmp_path):
    docs = ["پہلی دستاویز\nدوسری سطر", "second doc"]
    path = tmp_path / "c.txt"
    assert write_documents(docs, path) == 2
    assert list(iter_documents(path)) == docs


def test_iter_documents_skips_empty_and_handles_missing_final_separator(tmp_path):
    path = tmp_path / "c.txt"
    path.write_text("<|endoftext|>\na\n<|endoftext|>\n<|endoftext|>\nb\n", encoding="utf-8")
    assert list(iter_documents(path)) == ["a", "b"]


def test_jsonl_roundtrip_keeps_urdu(tmp_path):
    rows = [{"text": "اردو"}, {"n": 1}]
    path = tmp_path / "x.jsonl"
    write_jsonl(rows, path)
    assert "اردو" in path.read_text(encoding="utf-8")
    assert list(read_jsonl(path)) == rows


# ---------------------------------------------------------------- langid
UR = "پاکستان کا دارالحکومت اسلام آباد ہے اور یہ ایک خوبصورت شہر ہے۔"
EN = "The capital of Pakistan is Islamabad, and it is a beautiful city."


def test_script_counts():
    c = script_counts("abc اردو 123")
    assert c == {"arabic": 4, "latin": 3, "other": 0}


@pytest.mark.parametrize("text, lang", [
    (UR, "ur"),
    (EN, "en"),
    (UR + " " + EN, "mixed"),
    ("ok", "unknown"),
    ("12345 !!! ؟؟", "unknown"),
])
def test_detect_language(text, lang):
    assert detect_language(text) == lang


def test_urdu_with_some_english_terms_is_still_urdu():
    assert detect_language(UR + " AI") == "ur"


def test_arabic_ratio_and_urdu_letters():
    assert arabic_ratio(UR) == 1.0
    assert arabic_ratio("") == 0.0
    assert has_urdu_letters(UR)
    assert not has_urdu_letters("العربية الفصحى")  # Arabic, no Urdu-only letters


# ---------------------------------------------------------------- A1 normaliser
def test_normalize_urdu_matches_assignment1_rules():
    # Arabic yeh/kaf -> Urdu, Urdu digits -> ASCII, extra spaces collapsed.
    assert normalize_urdu("كتاب  ي ۱۲۳") == "کتاب ی 123"
    text = textwrap.dedent(UR)
    assert normalize_urdu(normalize_urdu(text)) == normalize_urdu(text)
