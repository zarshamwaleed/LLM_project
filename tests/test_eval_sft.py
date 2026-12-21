"""Tests for the SFT data helpers (M2) and the evaluation harness (M3). No network, no API."""
import json

from src.common.io import read_jsonl
from src.data.build_sft import alpaca_prompt, lang_ok, nz
from src.eval.generate import BASE_STOP, build_prompt
from src.eval.judge import PAIR_SCHEMA, SCORE_SCHEMA, map_winner, summarise_pairs, summarise_scores
from src.eval.metrics import compute, repetition


# ---------------------------------------------------------------- M2 helpers
def test_nz_normalises_only_text_with_urdu():
    assert nz("  كتاب ۱۲  ") == "کتاب 12"
    assert nz("Line one\n\nLine two ") == "Line one\n\nLine two"  # English paragraphs kept


def test_lang_ok_allows_short_answers():
    assert lang_ok("یہ ایک اردو جملہ ہے", "ur")
    assert not lang_ok("This is an English sentence", "ur")
    assert lang_ok("42", "ur")  # too short to tell: accepted


def test_alpaca_prompt():
    assert alpaca_prompt("Summarise this.", "Some text") == "Summarise this.\n\nSome text"
    assert alpaca_prompt("Say hi.", "  ") == "Say hi."


# ---------------------------------------------------------------- eval set
def test_eval_set_has_60_balanced_items():
    items = list(read_jsonl("eval_sets/bilingual_prompts.jsonl"))
    assert len(items) == 60
    assert len({it["id"] for it in items}) == 60
    for task in ("qa", "summarization", "translation"):
        assert sum(it["task"] == task for it in items) == 20
    for it in items:
        assert it["prompt"] and it["reference"]
        assert it["expected_lang"] in ("ur", "en")


# ---------------------------------------------------------------- generation
def test_base_prompt_template():
    text = build_prompt(None, "SYS", "سوال", "base")
    assert text == "SYS\n\nUser: سوال\nAssistant:"
    assert BASE_STOP == "\nUser:"


# ---------------------------------------------------------------- metrics
def test_repetition():
    assert repetition("a b c d e f") == 0.0
    assert repetition("a b c d a b c d a b c d") > 0.5


def test_compute_language_consistency_and_chrf():
    items = [
        {"id": "1", "task": "qa", "lang": "ur", "expected_lang": "ur", "reference": "x"},
        {"id": "2", "task": "translation", "lang": "ur-en", "expected_lang": "en",
         "reference": "Books are our best friends."},
    ]
    gens = {"1": {"output": "This answer is in the wrong language.", "finish": "stop"},
            "2": {"output": "Books are our best friends.", "finish": "length"}}
    r = compute(items, gens)
    assert r["groups"]["qa/ur"]["language_consistency"] == 0.0
    assert r["groups"]["translation/ur-en"]["chrf"] == 100.0
    assert r["groups"]["all"]["truncated"] == 0.5


# ---------------------------------------------------------------- judge (no API calls)
def test_map_winner_undoes_the_swap():
    assert map_winner("A", False, "S1", "S2") == "S1"
    assert map_winner("A", True, "S1", "S2") == "S2"
    assert map_winner("B", True, "S1", "S2") == "S1"
    assert map_winner("tie", True, "S1", "S2") == "tie"


def test_judge_schemas_are_strict_json_schemas():
    for schema in (SCORE_SCHEMA, PAIR_SCHEMA):
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])
        json.dumps(schema)


def test_summaries():
    items = [{"task": "qa", "lang": "ur"}, {"task": "qa", "lang": "en"}]
    scores = [{c: 4 for c in ("correctness", "fluency", "language_consistency", "instruction_following", "overall")},
              {c: 2 for c in ("correctness", "fluency", "language_consistency", "instruction_following", "overall")}]
    s = summarise_scores(items, scores)
    assert s["all"]["overall"] == 3.0 and s["qa/ur"]["overall"] == 4.0
    p = summarise_pairs(items, [{"winner": "S1"}, {"winner": "tie"}], "S1", "S2")
    assert p["all"]["S1_win_rate"] == 0.75


# ---------------------------------------------------------------- demo (M7)
def test_demo_system_prompt_matches_training_config():
    import ast

    from src.common.config import get, load_config

    tree = ast.parse(open("app/app.py", encoding="utf-8").read())
    value = next(ast.literal_eval(node.value) for node in tree.body
                 if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SYSTEM_PROMPT")
    assert value == get(load_config("configs/base.yaml"), "chat.system_prompt").strip()
