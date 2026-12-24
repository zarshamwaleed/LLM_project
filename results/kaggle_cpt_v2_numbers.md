# Kaggle llm-urdu-cpt v2 (2x T4) - numbers copied from the run log
Throughput: ~810 tokens/s (A1: 11.0M tokens in 3h47m incl. evals), not the 3,000 tok/s the budgets assume.

| Model | Urdu PPL | English PPL | Urdu val loss | 
|---|---|---|---|
| Qwen2.5-0.5B (base) | 14.621 | 14.900 | 2.6951 |
| Qwen2.5-0.5B-Instruct | 15.623 | 15.749 | |
| cpt_A1 (50:50, 11M) | 7.853 | 14.764 | 2.0716 |
| cpt_A2 (75:25, 11M) | 7.442 | 14.901 | 2.0129 |

A3 started 03:38 (log time); the session hits Kaggle's 12 h limit before it ends. A4 and MAIN not run.
