# Building a Bilingual Urdu–English Compact Language Model via Continual Pre-Training and Instruction Tuning

**CS 417 Semester Project.** Zarsham Waleed (466539), Okasha Rehman (453764), Muhammad Faizan Anwar (455259),
Muhammad Haadhee Sheeraz Mian (478359). Code: https://github.com/zarshamwaleed/LLM_project

## Abstract

Small language models are cheap to run, but they handle Urdu poorly. We adapt Qwen2.5-0.5B, a small open model, into
an assistant that understands and answers in both Urdu and English. Training has two stages. First, the model reads a
large amount of Urdu text, mixed with some English so that it does not forget English (continued pre-training).
Second, it learns to follow instructions from about 27,000 example conversations (instruction tuning). We ask two
questions. Does more Urdu in the first stage help Urdu at the cost of English? And does the first stage make the final
assistant better than instruction tuning alone? We find that the first stage roughly halves the model's difficulty
with Urdu text while leaving English almost unchanged, unless English is removed entirely. The two-stage model is
clearly better at Urdu and gives cleaner answers, but a judge model rates its overall answers only slightly higher
than those of the one-stage model, and all models still make many factual errors.

## 1. Introduction

Models with fewer than one billion parameters can run on an ordinary computer, which makes them attractive for
languages with fewer resources, such as Urdu. Out of the box, however, they serve Urdu badly. The official
instruction-tuned version of our base model answered none of our ten Urdu summarisation requests in Urdu, and its
Urdu answers to factual questions were often ungrammatical and wrong. Its tokenizer also splits Urdu into many small
pieces, about three tokens per word, so Urdu text costs more computation than English.

Teaching a model a new language has a known risk: training on new text can overwrite what the model already knows.
Our approach therefore mixes Urdu with English while continuing pre-training, then teaches the model to hold a
conversation and to reply in the language of the question.

## 2. Data

### 2.1 Text for continued pre-training

The Urdu text comes from the corpus we built in Assignment 1: about 1.3 GB of cleaned Urdu from Urdu Wikipedia,
CC-100, the UFAL Urdu corpus, Voice of America Urdu and Urdu Wikisource. We cleaned it a second time to remove broken
characters, web markup, links and very short documents, then took a random sample of about 54,600 documents. The
English text is a sample of FineWeb-Edu, a collection of educational web pages. We measured all mixing ratios in
tokens, the units the model actually reads, because Urdu takes twice as many bytes per character as English and a
byte-based ratio would have been misleading. We removed any training document that largely overlapped with our test
material, so that the evaluation measures what the model learned rather than what it memorised.

| Set | Documents | Tokens | Source |
|---|---:|---:|---|
| Urdu training text | 54,578 | 53.6M | Assignment 1 corpus |
| English training text | 21,889 | 17.9M | FineWeb-Edu |
| Urdu test text | 500 | 0.47M | Assignment 1 test split |
| English test text | 500 | 0.38M | FineWeb-Edu, held apart |

### 2.2 Conversations for instruction tuning

We assembled 28,403 example conversations from public datasets: Urdu questions and answers, Urdu and English
instructions, English–Urdu translation pairs and news summaries. The mix is roughly half Urdu, a third English and the
rest translation. Every example uses the same short system instruction, which tells the model to reply in the
language of the user's message. We checked that each answer is in the expected language, so the data itself teaches
the model to stay in the right language.

### 2.3 Evaluation prompts

We wrote or selected 60 test prompts, evenly split between questions, summaries and translations, with half in each
language. Each prompt records the language the answer should be in, and the questions come with reference answers.

## 3. Method

**Stage 1: continued pre-training.** The model keeps learning to predict the next word on the mixed Urdu and English
text, exactly as in its original training.

**Stage 2: instruction tuning.** The model learns from the example conversations, and only its own replies count
towards what it learns, not the user's messages.

Both stages use LoRA, a standard technique that trains a small set of added weights instead of the whole model. This
keeps training within the memory of a single consumer graphics card. One detail mattered a great deal: the base model
had never learned the special token that marks the end of a reply. In our first attempt the tuned models therefore
never stopped writing. Allowing that token to be trained fixed the problem, and almost all answers then ended
naturally.

All training ran on one NVIDIA RTX 4060 graphics card and took about 21 hours in total. We first tried Kaggle's free
cloud GPUs, but they were too slow to finish the main run within Kaggle's session time limit.

## 4. Experimental design

**Question 1: does more Urdu help Urdu at the cost of English?** We trained four versions of Stage 1 that differ only
in their share of Urdu: 50%, 75%, 90% and 100%. Everything else, including the amount of text, the settings and the
random seed, is the same. We then trained the main Stage 1 model with 75% Urdu on five times as much text.

**Question 2: does Stage 1 make the final assistant better?** We instruction-tuned two models with identical data and
settings. One starts from the main Stage 1 model (our final model, "S1"). The other starts from the original base
model ("S2"). Any difference between them comes from Stage 1.

**How we measure.** We use three kinds of evidence:

- **Perplexity on held-out text.** This measures how surprised a model is by text it has not seen. Lower is better.
  All our models share the same tokenizer, so their scores are directly comparable.
- **Automatic checks on the 60 prompts.** Whether the answer is in the right language, how closely translations match
  a reference (the chrF++ score), and how often answers are cut off or repeat themselves.
- **A judge model.** Claude Opus 5.5 rated every answer from 1 to 5 against a fixed rubric (correctness, fluency,
  language and instruction following, plus an overall score), and compared pairs of answers side by side. The judge
  did not see which model wrote which answer, and the order of each pair was randomised. It ran inside Claude Code
  rather than through the Anthropic API.

## 5. Results

### 5.1 Answering in the right language

| Model | Right language | Urdu summaries in Urdu | Translation en→ur | Translation ur→en | Answers cut off |
|---|---:|---:|---:|---:|---:|
| Base model | 78% | 100% | 7.1 | 12.7 | 15% |
| Official instruct model | 77% | 0% | 10.7 | 14.0 | 7% |
| S2: instruction tuning only | 100% | 100% | 17.5 | 36.5 | 10% |
| S1: both stages (ours) | 100% | 100% | 15.9 | 40.8 | 3% |

Translation columns show the chrF++ score (higher is better). Both of our tuned models always answer in the expected
language, while the official instruct model wrote none of its Urdu summaries in Urdu. Our models also translate far
better than either baseline.

### 5.2 Question 1: more Urdu, less English?

![Validation loss per language during each Stage 1 run](figures/cpt_loss.png)

| Model | Share of Urdu | Urdu perplexity | English perplexity |
|---|---:|---:|---:|
| Base model | 0% | 14.6 | 14.9 |
| Version A1 | 50% | 7.4 | 14.7 |
| Version A2 | 75% | 7.0 | 14.9 |
| Version A3 | 90% | 6.9 | 15.1 |
| Version A4 | 100% | 6.7 | 16.1 |
| Main model (5× more text) | 75% | 5.1 | 15.0 |

![Change in perplexity compared with the base model, by share of Urdu](figures/rq1_tradeoff.png)

More Urdu does help Urdu, but with clearly diminishing returns. Even the 50% version halves the model's Urdu
perplexity, and each further increase gains less. English, by contrast, barely moves as long as some English remains
in the mix: up to 90% Urdu it stays within about 1% of the base model. Only removing English completely causes clear
forgetting, about 8% worse. Our choice of 75% Urdu therefore keeps almost all of the Urdu gain at no cost to English,
and training on more text improves Urdu further.

### 5.3 Question 2: does Stage 1 help the final assistant?

![Training progress of the two instruction-tuned models](figures/sft_loss.png)

| Model | Average judge score (1–5) | Questions, Urdu | Questions, English | Translation ur→en |
|---|---:|---:|---:|---:|
| Base model | 1.6 | 1.1 | 2.3 | 1.1 |
| Official instruct model | 1.7 | 1.0 | 3.1 | 1.2 |
| S2: instruction tuning only | 1.8 | 1.8 | 2.0 | 2.6 |
| S1: both stages (ours) | 1.9 | 2.0 | 2.6 | 2.6 |

![Judge scores by model and task](figures/judge_scores.png)

In side-by-side comparisons, the judge preferred our final model to the official instruct model in 34 of 60 cases and
the instruct model in 13, with the rest tied. Against S2, the result was much closer: 19 wins, 16 losses and 25 ties.

Stage 1 helps, but not equally on every measure. Its clearest benefits are a far lower Urdu perplexity (5.8 against
9.2), better Urdu-to-English translation, and answers that are less often cut off or repetitive. The judge's overall
preference for S1 over S2 is small and could be due to chance with only 60 prompts; often both models were wrong in
the same way. Compared with the official instruct model, our model is clearly better in Urdu and at translation, but
the instruct model remains better at English questions and English summaries. Factual correctness is low for every
model, which is expected at this size.

### 5.4 Typical mistakes

The judge gave our final model a low overall score on most prompts. The main failure is invented facts:

- **Made-up facts.** Asked for Pakistan's highest mountain, the model named a non-existent "Marathon" mountain
  instead of K2. It described Allama Iqbal as a chieftain with the wrong dates, and credited the national anthem to
  an invented author instead of Hafeez Jalandhari.
- **Fluent but wrong translations.** "She loves to play the piano" became "she eats the piano", and the idiom "never
  judge a book by its cover" was mistranslated.
- **Unfaithful summaries.** A news report on new US sanctions against North Korea was summarised as the US supplying
  arms to North Korea.
- **Rare repetition and mixing.** A few answers repeat themselves, and one translation slipped an English word into
  Urdu. No answer was in the wrong language.
- **Slight English forgetting.** The final model is a little worse on English text than the base model, and English
  summaries are its weakest task.

## 6. Limitations

- **Small test set.** Sixty prompts are enough to show large differences but not small ones, so we do not read much
  into close results.
- **A single automatic judge.** A judge model may favour fluent or longer answers. We hid model names and randomised
  the order, but we did not check a sample of its ratings against human judgement.
- **Translation test data** comes from the same source as part of our training data, which favours our models over
  the official instruct model on that task. It does not affect the comparison between S1 and S2.
- **Tokenizer.** We kept the model's original tokenizer, which handles Urdu inefficiently.
- **Budget.** A single graphics card limited us to LoRA and modest amounts of text; larger runs may change the size of
  the effects.
- **Licence.** Some training data is for non-commercial use only, so the released models are licensed for
  non-commercial use.

## 7. Reproducibility

Every step is a script with a configuration file and a fixed random seed, and each writes its results to the
`results/` folder. The README gives one command per step. The trained models are published on Hugging Face under m-faizananwar, and a demo that
runs the chat model in the browser is at https://huggingface.co/spaces/m-faizananwar/urdu-english-chat.
