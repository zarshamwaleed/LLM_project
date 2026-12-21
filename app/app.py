"""Bilingual (Urdu-English) chat demo for the fine-tuned Qwen2.5-0.5B (D4).

Runs locally or as a Hugging Face Space (CPU is enough for a 0.5B model).
Self-contained: it does not import the project's src/ package.

Model choice (first that applies):
  1. MODEL_ID environment variable (a Hub repo id or a local path)
  2. models/sft_S1/merged, if this runs inside the project repo
  3. Qwen/Qwen2.5-0.5B-Instruct (fallback, so the demo also works before training)

Usage:  python app/app.py        then open http://127.0.0.1:7860
"""
import os
from pathlib import Path
from threading import Thread

import gradio as gr
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

# Must match chat.system_prompt in configs/base.yaml (the model was trained with it; a test checks this).
SYSTEM_PROMPT = ("You are a helpful assistant who speaks Urdu and English. Reply in the same "
                 "language as the user's message, unless the user asks for a translation.")
LOCAL_MODEL = Path(__file__).resolve().parents[1] / "models" / "sft_S1" / "merged"
FALLBACK = "Qwen/Qwen2.5-0.5B-Instruct"

EXAMPLES = [
    "پاکستان کا سب سے لمبا دریا کون سا ہے؟",
    "صحت مند رہنے کے لیے پانچ مشورے دیں۔",
    "Translate to Urdu: Education is the key to a better future.",
    "اس جملے کا انگریزی میں ترجمہ کریں: 'آج موسم بہت خوشگوار ہے۔'",
    "Explain in simple words what a language model is.",
    "Write a short poem about the monsoon rain.",
]

# Right-to-left Urdu and left-to-right English in one chat: let each paragraph pick its own direction.
CSS = """
.message, .message * { unicode-bidi: plaintext; text-align: start; }
.message { font-size: 1.05rem; line-height: 1.7; }
"""


def pick_model() -> str:
    if os.environ.get("MODEL_ID"):
        return os.environ["MODEL_ID"]
    if (LOCAL_MODEL / "config.json").exists():
        return str(LOCAL_MODEL)
    return FALLBACK


MODEL_ID = pick_model()
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=DTYPE).to(DEVICE).eval()
STOP_IDS = [tokenizer.convert_tokens_to_ids(t) for t in ("<|im_end|>", "<|endoftext|>")]


def text_of(content) -> str:
    """Gradio history content can be a string or a list of parts; keep the text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(text_of(c) for c in content)
    if isinstance(content, dict):
        return content.get("text", "")
    return ""


def build_messages(message: str, history: list[dict]) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for turn in history:
        if turn.get("role") in ("user", "assistant"):
            messages.append({"role": turn["role"], "content": text_of(turn["content"])})
    messages.append({"role": "user", "content": message})
    return messages


def respond(message: str, history: list[dict], temperature: float, max_new_tokens: int):
    prompt = tokenizer.apply_chat_template(build_messages(message, history), tokenize=False,
                                           add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to(DEVICE)
    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
    kwargs = dict(**inputs, streamer=streamer, max_new_tokens=int(max_new_tokens),
                  repetition_penalty=1.1, eos_token_id=STOP_IDS, pad_token_id=tokenizer.eos_token_id)
    if temperature > 0:
        kwargs.update(do_sample=True, temperature=float(temperature), top_p=0.9)
    else:
        kwargs.update(do_sample=False)
    Thread(target=model.generate, kwargs=kwargs, daemon=True).start()
    reply = ""
    for piece in streamer:
        reply += piece
        yield reply


demo = gr.ChatInterface(
    fn=respond,
    title="اردو–English Assistant · Qwen2.5-0.5B (CPT + SFT)",
    description=(f"A 0.5B-parameter bilingual assistant: continual pre-training on Urdu text, then instruction tuning. "
                 f"Ask in Urdu or English; it answers in the same language. Model: `{MODEL_ID}`. "
                 "Small models make mistakes: check important facts."),
    examples=[[e, 0.3, 384] for e in EXAMPLES],  # with additional inputs, each example lists every input
    additional_inputs=[
        gr.Slider(0.0, 1.2, value=0.3, step=0.1, label="Temperature (0 = greedy)"),
        gr.Slider(32, 1024, value=384, step=32, label="Max new tokens"),
    ],
    additional_inputs_accordion=gr.Accordion("Generation settings", open=False),
    fill_height=True,
)

if __name__ == "__main__":
    demo.launch(css=CSS)
