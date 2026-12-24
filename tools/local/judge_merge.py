import json, sys
sys.path.insert(0, '.')
from src.eval.judge import map_winner
JM = sys.argv[1]
mp = json.load(open('C:/LLM_work/judge_work/mapping.json'))
v = {}
for k in range(4):
    for x in open(f'C:/LLM_work/judge_work/verdicts{k}.jsonl', encoding='utf-8'):
        if x.strip(): r = json.loads(x); v[r['id']] = r
out = {}
for oid, job in mp.items():
    r = v[oid]; p = job.split('|')
    if p[0] == 'score':
        _, label, iid = p
        row = {'id': iid, 'reasoning': r['reasoning'], **{c: r[c] for c in ["correctness","fluency","language_consistency","instruction_following","overall"]}, '_judge_model': JM, '_usage': None}
        out.setdefault(f'score_{label}.jsonl', []).append(row)
    else:
        _, a, b, iid, swap = p; swap = bool(int(swap))
        row = {'id': iid, 'winner': map_winner(r['winner'], swap, a, b), 'shown_winner': r['winner'], 'swapped': swap, 'reasoning': r['reasoning'], '_judge_model': JM, '_usage': None}
        out.setdefault(f'pair_{a}_vs_{b}.jsonl', []).append(row)
import os; d = f'results/judge/{JM}'; os.makedirs(d, exist_ok=True)
for f, rows in out.items():
    with open(f'{d}/{f}', 'w', encoding='utf-8', newline='\n') as fo:
        for row in rows: fo.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(f, len(rows))
