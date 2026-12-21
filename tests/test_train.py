"""Tests for SFT tokenisation and loss masking with the real Qwen tokenizer (skipped if not cached)."""
import pytest

from src.common.paths import setup_hf_home
from src.train.sft_data import IGNORE, PadCollator, tokenize_conversation

SYSTEM = {"role": "system", "content": "You are a helpful assistant."}


@pytest.fixture(scope="module")
def tok():
    setup_hf_home()
    from transformers import AutoTokenizer

    try:
        return AutoTokenizer.from_pretrained("Qwen/Qwen2.5-0.5B", local_files_only=True)
    except OSError:
        pytest.skip("Qwen tokenizer not in the local cache")


def labelled_text(tok, enc) -> str:
    return tok.decode([t for t, l in zip(enc["input_ids"], enc["labels"]) if l != IGNORE])


def test_only_assistant_reply_and_im_end_are_labelled(tok):
    msgs = [SYSTEM, {"role": "user", "content": "پاکستان کا دارالحکومت کیا ہے؟"},
            {"role": "assistant", "content": "پاکستان کا دارالحکومت اسلام آباد ہے۔"}]
    enc = tokenize_conversation(tok, msgs, 512)
    assert labelled_text(tok, enc) == "پاکستان کا دارالحکومت اسلام آباد ہے۔<|im_end|>"
    assert enc["labels"][0] == IGNORE  # system prompt is not trained on


def test_multi_turn_labels_every_assistant_turn(tok):
    msgs = [SYSTEM, {"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello!"},
            {"role": "user", "content": "Bye"}, {"role": "assistant", "content": "Goodbye."}]
    enc = tokenize_conversation(tok, msgs, 512)
    assert labelled_text(tok, enc) == "Hello!<|im_end|>Goodbye.<|im_end|>"


def test_truncation_that_removes_all_answers_drops_the_example(tok):
    msgs = [SYSTEM, {"role": "user", "content": "word " * 300}, {"role": "assistant", "content": "ok"}]
    assert tokenize_conversation(tok, msgs, 64) is None


def test_pad_collator():
    batch = PadCollator(pad_id=0)([{"input_ids": [5, 6, 7], "labels": [IGNORE, 6, 7]},
                                   {"input_ids": [8], "labels": [8]}])
    assert batch["input_ids"].tolist() == [[5, 6, 7], [8, 0, 0]]
    assert batch["labels"].tolist() == [[IGNORE, 6, 7], [8, IGNORE, IGNORE]]
    assert batch["attention_mask"].tolist() == [[1, 1, 1], [1, 0, 0]]
