import sys, numpy as np, onnxruntime as ort
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained('C:/LLM_work/onnx_S1')
SYS = "You are a helpful assistant who speaks Urdu and English. Reply in the same language as the user's message, unless the user asks for a translation."
for f in sys.argv[1:]:
    s = ort.InferenceSession(('C:/LLM_work/onnx_full/' + f if f == 'model.onnx' else 'C:/LLM_work/onnx_S1/onnx/' + f), providers=['CPUExecutionProvider'])
    ins = {i.name: i for i in s.get_inputs()}
    kv = [n for n in ins if n.startswith('past_key_values')]
    for q in ["What is the capital of Pakistan?", "پاکستان کا دارالحکومت کیا ہے؟", "Translate to Urdu: I love reading books.", "علامہ اقبال کون تھے؟"]:
        ids = tok.apply_chat_template([{"role": "system", "content": SYS}, {"role": "user", "content": q}], add_generation_prompt=True, return_tensors='np')
        ids = ids['input_ids'] if hasattr(ids, 'keys') else ids
        ids = np.asarray(ids, dtype=np.int64)
        past = {n: np.zeros((1, 2, 0, 64), dtype=np.float16 if 'float16' in ins[n].type else np.float32) for n in kv}
        out, cur, L = [], ids, ids.shape[1]
        for step in range(60):
            feed = {'input_ids': cur, 'attention_mask': np.ones((1, L), np.int64)}
            if 'position_ids' in ins: feed['position_ids'] = np.arange(L - cur.shape[1], L, dtype=np.int64)[None]
            feed.update(past)
            res = s.run(None, feed)
            names = [o.name for o in s.get_outputs()]
            lg = res[0][0, -1].astype(np.float32).copy()
            seen = np.unique(np.concatenate([ids[0], np.array(out, np.int64)]))
            lg[seen] = np.where(lg[seen] > 0, lg[seen] / 1.1, lg[seen] * 1.1)
            nxt = int(np.argmax(lg))
            if nxt in (151645, 151643): break
            out.append(nxt)
            past = {n.replace('present', 'past_key_values'): r for n, r in zip(names, res) if n.startswith('present')}
            cur = np.array([[nxt]], np.int64); L += 1
        print(f, '|', q[:20], '->', tok.decode(out).replace('\n', ' ')[:140], '| stopped' if step < 59 else '| no stop')
