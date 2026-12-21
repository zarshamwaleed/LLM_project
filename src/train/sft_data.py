"""Tokenise chat examples for SFT with loss on assistant tokens only.

Qwen's chat template renders turns incrementally, so the text of the
conversation up to an assistant turn (with the generation prompt) is an exact
prefix of the full text. That gives the character span of every assistant
reply (+ its <|im_end|>, so the model learns to stop); tokens inside those
spans get labels, everything else (system prompt, user turns, role headers)
gets -100. An example whose spans cannot be located is skipped, never
silently trained on the wrong tokens.
"""
IM_END = "<|im_end|>"
IGNORE = -100


def assistant_spans(tokenizer, messages: list[dict], full: str) -> list[tuple[int, int]] | None:
    spans = []
    for i, m in enumerate(messages):
        if m["role"] != "assistant":
            continue
        prefix = tokenizer.apply_chat_template(messages[:i], tokenize=False, add_generation_prompt=True)
        start = len(prefix)
        end = start + len(m["content"]) + len(IM_END)
        if not full.startswith(prefix) or full[start:end] != m["content"] + IM_END:
            return None
        spans.append((start, end))
    return spans


def tokenize_conversation(tokenizer, messages: list[dict], max_length: int) -> dict | None:
    full = tokenizer.apply_chat_template(messages, tokenize=False)
    spans = assistant_spans(tokenizer, messages, full)
    if not spans:
        return None
    enc = tokenizer(full, add_special_tokens=False, return_offsets_mapping=True)
    ids = enc["input_ids"]
    labels = [tok if any(s <= a < e for s, e in spans) else IGNORE
              for tok, (a, _) in zip(ids, enc["offset_mapping"])]
    ids, labels = ids[:max_length], labels[:max_length]
    if all(x == IGNORE for x in labels):
        return None  # truncation removed every answer token
    return {"input_ids": ids, "labels": labels}


class ChatDataset:
    def __init__(self, rows: list[dict]):
        self.rows = rows

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        return self.rows[i]


class PadCollator:
    """Right-pad a batch: input_ids with the pad token, labels with -100."""

    def __init__(self, pad_id: int):
        self.pad_id = pad_id

    def __call__(self, batch: list[dict]) -> dict:
        import torch

        n = max(len(b["input_ids"]) for b in batch)
        ids = torch.full((len(batch), n), self.pad_id, dtype=torch.long)
        labels = torch.full((len(batch), n), IGNORE, dtype=torch.long)
        mask = torch.zeros((len(batch), n), dtype=torch.long)
        for k, b in enumerate(batch):
            L = len(b["input_ids"])
            ids[k, :L] = torch.tensor(b["input_ids"])
            labels[k, :L] = torch.tensor(b["labels"])
            mask[k, :L] = 1
        return {"input_ids": ids, "labels": labels, "attention_mask": mask}
