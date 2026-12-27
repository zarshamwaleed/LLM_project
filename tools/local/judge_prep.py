# build judge shards with the repo's exact rubric text and A/B swap logic
import json, random, sys
sys.path.insert(0, '.')
from src.common.config import get, load_config
from src.common.io import read_jsonl
from src.common.paths import repo_path
from src.eval.judge import SYSTEM, SCORE_RUBRIC, PAIR_RUBRIC, generations
cfg = load_config('configs/eval.yaml')
items = list(read_jsonl(repo_path(get(cfg, 'eval_set.out'))))
gens = {l: generations('results/generations', l) for l in ['base', 'instruct', 'S2', 'S1']}
jobs = []
for it in items:
    f = dict(task=it['task'], prompt=it['prompt'], reference=it['reference'] or '(none)', expected=it['expected_lang'])
    for l in ['base', 'instruct', 'S2', 'S1']:
        jobs.append({'job': f'score|{l}|{it["id"]}', 'kind': 'score', 'user': SCORE_RUBRIC.format(**f, response=gens[l][it['id']] or '(empty)')})
    for a, b in [('S1', 'S2'), ('S1', 'instruct')]:
        swap = random.Random(f"{cfg['seed']}-{it['id']}").random() < 0.5
        first, second = (gens[b], gens[a]) if swap else (gens[a], gens[b])
        jobs.append({'job': f'pair|{a}|{b}|{it["id"]}|{int(swap)}', 'kind': 'pair', 'user': PAIR_RUBRIC.format(**f, a=first[it['id']] or '(empty)', b=second[it['id']] or '(empty)')})
open('/c/LLM_work/judge_work/system.txt' if False else 'C:/LLM_work/judge_work/system.txt', 'w', encoding='utf-8').write(SYSTEM)
n = 4; per = -(-len(items) // n)
for k in range(n):
    ids = {it['id'] for it in items[k*per:(k+1)*per]}
    sh = [j for j in jobs if j['job'].split('|')[-1 if j['kind']=='score' else -2] in ids]
    with open(f'C:/LLM_work/judge_work/shard{k}.jsonl', 'w', encoding='utf-8') as fo:
        for j in sh: fo.write(json.dumps(j, ensure_ascii=False) + '\n')
    print('shard', k, len(sh), 'jobs', sum(len(j['user']) for j in sh), 'chars')
print('seed', cfg['seed'], 'items', len(items))
