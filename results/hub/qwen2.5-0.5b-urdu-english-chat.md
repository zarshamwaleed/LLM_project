---
license: cc-by-nc-sa-4.0
language: [ur, en]
base_model: m-faizananwar/qwen2.5-0.5b-urdu-cpt
library_name: transformers
pipeline_tag: text-generation
tags: [urdu, bilingual, continual-pretraining, sft]
---

# Qwen2.5-0.5B Urdu–English chat (CPT + SFT)

Semester project (CS 417): adapting the compact [Qwen/Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B)
into a bilingual Urdu–English assistant with **continual pre-training (CPT)** on Urdu text mixed with an English
replay buffer, followed by **supervised fine-tuning (SFT)** with the ChatML template. Code, data pipeline and the
full report: https://github.com/zarshamwaleed/LLM_project.

## Usage

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
tok = AutoTokenizer.from_pretrained("m-faizananwar/qwen2.5-0.5b-urdu-english-chat")
model = AutoModelForCausalLM.from_pretrained("m-faizananwar/qwen2.5-0.5b-urdu-english-chat")
messages = [{"role": "system", "content": "You are a helpful assistant who speaks Urdu and English. Reply in the same language as the user's message, unless the user asks for a translation."},
            {"role": "user", "content": "پاکستان کا قومی پھول کون سا ہے؟"}]
ids = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
out = model.generate(ids, max_new_tokens=256, repetition_penalty=1.1)
print(tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True))
```
Use the system prompt above: the model was trained with it.

## Training data

- **Continual pre-training:** 55M tokens, 75% Urdu (our cleaned Urdu corpus: Urdu Wikipedia, Wikisource, VOA Urdu, UFAL Urdu corpus, CC-100) and 25% English replay (FineWeb-Edu).
- **Instruction tuning:** 26,983 conversations (47% Urdu, 35% English, 18% translation) from urdu-instruct, Aya, Urdu/English Alpaca, Dolly, No Robots and XL-Sum.

## Training

LoRA (r=64, α=128, all linear layers), merged after each stage. CPT: 1 epoch over 1,024-token packed blocks,
lr 2e-4 cosine, 64K tokens per step. SFT: 2 epochs, lr 1e-4, loss on assistant tokens only, max 1,536 tokens.
Trained on one NVIDIA RTX 4060 (8 GB). In SFT the chat tokens <|im_start|> and <|im_end|> were also trained, so the model learns to stop.
Judge scores below come from Claude Opus 5.5 run inside Claude Code (not through the Anthropic API), using the repo's judge prompt.

## Evaluation


### Held-out perplexity

| model | Urdu PPL | Urdu bits/byte | English PPL | English bits/byte |
|---|---|---|---|---|
| base | 14.620 | 1.449 | 14.901 | 0.826 |
| cpt_A1 | 7.422 | 1.083 | 14.721 | 0.822 |
| cpt_A2 | 7.037 | 1.054 | 14.868 | 0.825 |
| cpt_A3 | 6.852 | 1.040 | 15.068 | 0.829 |
| cpt_A4 | 6.743 | 1.031 | 16.128 | 0.850 |
| cpt_MAIN | 5.135 | 0.884 | 15.037 | 0.829 |
| instruct | 15.624 | 1.485 | 15.749 | 0.843 |
| sft_S1 | 5.784 | 0.948 | 15.991 | 0.847 |
| sft_S2 | 9.187 | 1.198 | 16.059 | 0.849 |

### CPT runs (validation PPL before → after)

| run | Urdu share | tokens | Urdu before | Urdu after | English before | English after | hours |
|---|---|---|---|---|---|---|---|
| A1 | 0.500 | 11000545 | 14.801 | 7.482 | 14.600 | 14.454 | 4.690 |
| A2 | 0.750 | 11003834 | 14.801 | 7.100 | 14.600 | 14.571 | 1.410 |
| A3 | 0.900 | 11001305 | 14.801 | 6.913 | 14.600 | 14.788 | 1.400 |
| A4 | 1.000 | 11000464 | 14.801 | 6.820 | 14.599 | 15.801 | 0.980 |
| MAIN | 0.750 | 55002797 | 14.801 | 5.234 | 14.599 | 14.746 | 4.590 |

### Automatic metrics on the 60 prompts

| model | language consistency | lang. consistency (Urdu summaries) | chrF++ en→ur | chrF++ ur→en | truncated | repetition |
|---|---|---|---|---|---|---|
| base | 0.783 | 1.000 | 7.060 | 12.660 | 0.150 | 0.033 |
| instruct | 0.767 | 0.000 | 10.710 | 14.020 | 0.067 | 0.053 |
| S1 | 1.000 | 1.000 | 15.890 | 40.820 | 0.033 | 0.032 |
| S2 | 1.000 | 1.000 | 17.460 | 36.490 | 0.100 | 0.078 |

### LLM-as-a-Judge overall score (1-5), mean [95% bootstrap CI]

| model | all | QA Urdu | QA English | Summary Urdu | Summary English | Translate en→ur | Translate ur→en |
|---|---|---|---|---|---|---|---|
| base | 1.63 [1.40, 1.88] | 1.100 | 2.300 | 1.400 | 2.900 | 1.000 | 1.100 |
| instruct | 1.72 [1.43, 2.03] | 1.000 | 3.100 | 1.000 | 3.000 | 1.000 | 1.200 |
| S1 | 1.88 [1.57, 2.22] | 2.000 | 2.600 | 1.400 | 1.600 | 1.100 | 2.600 |
| S2 | 1.80 [1.52, 2.13] | 1.800 | 2.000 | 1.400 | 1.800 | 1.200 | 2.600 |

### Pairwise comparisons (win rate of the first model, ties count 0.5)

| comparison | wins | losses | ties | win rate [95% CI] |
|---|---|---|---|---|
| S1 vs instruct | 34 | 13 | 13 | 0.68 [0.57, 0.78] |
| S1 vs S2 | 19 | 16 | 25 | 0.53 [0.43, 0.62] |

## Limitations

- 0.5B parameters: expect factual errors (hallucinations), especially on niche topics; check important facts.
- Urdu in Arabic script only (no Roman Urdu); digits are normalised to ASCII in training.
- Code-switching and answering in the wrong language still happen; long answers can repeat themselves.
- Not safety-tuned beyond what the base model and the SFT data provide.

## Licence

Non-commercial: the training data includes CC BY-NC-SA sources (UFAL Urdu corpus, XL-Sum) and CC BY-NC data
(No Robots, Alpaca). The base model is Apache-2.0.
