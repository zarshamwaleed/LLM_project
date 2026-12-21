"""Tests for the CPT data pipeline (no network, no model download)."""
import numpy as np

from src.data.build_mixes import prefix_for
from src.data.clean_cpt import (CleanStats, clean_english, clean_urdu, drop_broken_lines,
                                fix_mojibake, strip_html, strip_urls)
from src.data.cpt_common import length_summary, take_until
from src.data.decontam import NgramIndex
from src.data.packing import pack

UR = ("پاکستان جنوبی ایشیا کا ایک ملک ہے جس کا دارالحکومت اسلام آباد ہے۔ "
      "یہاں کی قومی زبان اردو ہے اور سرکاری زبان انگریزی بھی ہے۔ ") * 3
EN = ("Pakistan is a country in South Asia. Its capital is Islamabad, and its national "
      "language is Urdu, while English is also an official language. ") * 3


# ---------------------------------------------------------------- cleaning rules
def test_strip_html_removes_tags_comments_entities_but_keeps_text():
    text = "<p>اردو&nbsp;زبان</p><!-- note --><br/>&amp; متن"
    out = strip_html(text)
    assert "<" not in out and "&nbsp;" not in out and "note" not in out
    assert "اردو" in out and "زبان" in out and "& متن" in out


def test_strip_html_leaves_comparisons_alone():
    assert strip_html("a < b and c > d") == "a < b and c > d"


def test_strip_urls_and_emails():
    out = strip_urls("دیکھیں https://example.com/a?b=1 یا www.test.pk اور mail@site.com پر")
    assert "http" not in out and "www" not in out and "@" not in out
    assert "دیکھیں" in out


def test_drop_broken_lines():
    assert drop_broken_lines("اچھی سطر\nخراب \uFFFD سطر\nاور") == "اچھی سطر\nاور"


def test_fix_mojibake_repairs_utf8_read_as_cp1252():
    broken = "اردو زبان".encode("utf-8").decode("cp1252", errors="replace")
    assert fix_mojibake(broken) == "اردو زبان"
    assert fix_mojibake("اردو زبان") == "اردو زبان"  # clean text untouched


def test_clean_urdu_keeps_good_doc_and_counts_steps():
    stats = CleanStats()
    out = clean_urdu("<b>" + UR + "</b> https://x.com", stats)
    assert out is not None and "<b>" not in out and "https" not in out
    assert stats.docs_out == 1 and stats.docs_changed["html"] == 1


def test_clean_urdu_drops_short_english_and_arabic():
    stats = CleanStats()
    assert clean_urdu("مختصر", stats) is None
    assert clean_urdu(EN, stats) is None
    # Arabic without heh (A1's normaliser maps Arabic heh to Urdu gol heh).
    assert clean_urdu("كان النص عربيا طويلا في الكتاب " * 20, stats) is None
    assert stats.docs_dropped == {"short": 1, "not_urdu": 2}


def test_clean_english():
    stats = CleanStats()
    assert clean_english(EN, stats) == EN.strip()
    assert clean_english(UR, stats) is None
    assert clean_english(EN * 200, stats, max_chars=1000) is None
    assert stats.docs_dropped == {"not_english": 1, "long": 1}


# ---------------------------------------------------------------- decontamination
def test_ngram_index_detects_shared_13_gram_only():
    eval_doc = " ".join(f"w{i}" for i in range(40))
    index = NgramIndex(13).add_all([eval_doc])
    assert index.overlaps("x y " + " ".join(f"w{i}" for i in range(10, 23)) + " z")
    assert not index.overlaps(" ".join(f"w{i}" for i in range(10, 22)))  # 12 words only
    assert not index.overlaps("completely different text " * 5)


def test_near_duplicate_needs_a_large_share_of_shared_ngrams():
    template = " ".join(f"t{i}" for i in range(13))  # one shared template sentence
    eval_doc = template + " " + " ".join(f"e{i}" for i in range(50))
    index = NgramIndex(13).add_all([eval_doc])
    genre_doc = template + " " + " ".join(f"g{i}" for i in range(87))  # 1 of 88 n-grams shared
    assert index.overlaps(genre_doc)
    assert index.overlap_fraction(genre_doc) == 1 / 88
    assert not index.is_near_duplicate(genre_doc, 0.5)
    assert index.is_near_duplicate(eval_doc, 0.5)


# ---------------------------------------------------------------- budgets and mixes
def test_take_until_and_prefix_for_count_eos():
    texts, counts = ["a", "b", "c"], [9, 9, 9]  # 10 tokens each with eos
    assert take_until(texts, counts, 15) == (["a", "b"], [9, 9])
    assert prefix_for(counts, 15) == (2, 20)
    assert prefix_for(counts, 0) == (0, 0)


def test_prefix_for_raises_when_pool_too_small():
    import pytest

    with pytest.raises(ValueError):
        prefix_for([5, 5], 100)


def test_length_summary():
    s = length_summary([1, 2, 3, 4])
    assert s["docs"] == 4 and s["tokens"] == 10 and s["max"] == 4


# ---------------------------------------------------------------- packing
def test_pack_appends_eos_and_drops_partial_block():
    blocks = pack([[1, 2, 3], [4, 5]], seq_len=3, eos_id=0)
    # flat: 1 2 3 0 4 5 0 -> 7 tokens -> 2 full blocks of 3
    assert blocks.dtype == np.int32
    assert blocks.tolist() == [[1, 2, 3], [0, 4, 5]]
