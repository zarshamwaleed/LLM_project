"""Build report/report.html from the run statistics and print it to report/report.pdf.

Reads: data/clean/corpus_stats.json, tokenizer/urdu_bpe.train_log.json,
logs/reference_check.json, data/clean/{train,val}.stats.json,
report/analysis/analysis.json (+ tokens_per_word.png), report/text.json (prose).

Usage:  python report/build_report.py
"""
import html
import json
import os
import re
import subprocess

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPORT = os.path.join(ROOT, "report")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def load(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def e(s):
    return html.escape(str(s))


def ur(s):
    """Urdu (or mixed) text, shown right to left; spaces made visible inside tokens."""
    return f'<span class="ur" dir="auto">{e(s)}</span>'


URDU_RUN = re.compile(r"[؀-ۿݐ-ݿ][؀-ۿݐ-ݿ‌ ]*[؀-ۿݐ-ݿ]"
                      r"|[؀-ۿݐ-ݿ]")


def isolate(prose):
    """Wrap Urdu runs inside English prose in <bdi>, so numbers and words keep their order."""
    return URDU_RUN.sub(lambda m: f"<bdi>{m.group()}</bdi>", prose)


def tok(s):
    s = s.replace(" ", "␣").replace("\n", "⏎")
    return f'<span class="tok" dir="auto">{e(s)}</span>'


def table(head, rows, cls=""):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def main():
    corpus = load("data", "clean", "corpus_stats.json")
    train_log = load("tokenizer", "urdu_bpe.train_log.json")
    ref = load("logs", "reference_check.json")
    enc_train = load("data", "clean", "train.stats.json")
    enc_val = load("data", "clean", "val.stats.json")
    an = load("report", "analysis", "analysis.json")
    text = load("report", "text.json")
    q1, q2, q3 = an["q1"], an["q2"], an["q3"]
    names = [("urdu_bpe", "Ours (50k)"), ("gpt2", "GPT-2"), ("o200k_base", "o200k_base")]

    # Numbers the prose in text.json refers to as {name}.
    test = q2["test_set"]
    ctx = {
        "fw_merge": q1["first_whole_word"]["merge"], "fw_token": q1["first_whole_word"]["token"].strip(),
        "fm_merge": q1["first_multi_letter_word"]["merge"], "fm_token": q1["first_multi_letter_word"]["token"].strip(),
        **q1["counts"],
        "gpt2_ratio": test["gpt2"]["tokens"] / test["urdu_bpe"]["tokens"],
        "o200k_ratio": test["o200k_base"]["tokens"] / test["urdu_bpe"]["tokens"],
    }
    for n, _ in names:
        ctx[f"test_{n}"] = test[n]["tokens_per_word"]
        ctx[f"bpt_{n}"] = test[n]["bytes_per_token"]
        for k, v in q2["inputs"].items():
            ctx[f"{k}_{n}"] = v[n]["tokens_per_word"]
        for k, v in q3.items():
            ctx[f"hard_{k}_{n}"] = v[n]["tokens_per_word"]
    for key in ("q1", "q2"):
        text[key] = isolate(text[key].format_map(ctx))
    for key in ("corpus", "normalisation", "pattern_explained"):
        text[key] = isolate(text[key])
    for case in text["q3_cases"].values():
        case["why"] = isolate(case["why"].format_map(ctx))

    # ---- corpus table
    order = ["voa", "wikisource", "wikipedia", "ufal", "cc100"]
    label = {"voa": "VOA Urdu (own scrape)", "wikisource": "Urdu Wikisource", "wikipedia": "Urdu Wikipedia",
             "ufal": "UFAL Urdu Monolingual (300 MB)", "cc100": "CC-100 Urdu (350 MB)"}
    genre = {"voa": "news", "wikisource": "literature", "wikipedia": "encyclopedia", "ufal": "mixed",
             "cc100": "web"}
    ps = corpus["per_source"]
    tot = corpus["total"]
    corpus_rows = [[label[s], genre[s], f"{ps[s]['bytes_out'] / 1e6:,.0f}", f"{ps[s]['docs_out']:,}",
                    f"{100 * ps[s]['bytes_out'] / tot['bytes']:.0f}%"] for s in order]
    corpus_rows.append(["<b>Total</b>", "", f"<b>{tot['bytes'] / 1e6:,.0f}</b>", f"<b>{tot['docs']:,}</b>", ""])

    # ---- Q1 grid of merges 1-50
    cells = []
    for r in q1["merges"][:50]:
        mark = " <sup>L</sup>" if r["two_byte_letter"] else (" <sup>✗</sup>" if not r["valid_utf8"] else "")
        cells.append(f'<td><span class="k">{r["merge"]}</span> {tok(r["token"])}{mark}</td>')
    grid = "".join("<tr>" + "".join(cells[i:i + 10]) + "</tr>" for i in range(0, 50, 10))
    later = [[f'{r["merge"]:,}', r["id"], tok(r["left"]), tok(r["right"]), tok(r["token"])]
             for r in q1["merges"][50:]]
    longest = " · ".join(f'{tok(t["token"])} <span class="k">{t["bytes"]}B</span>' for t in q1["longest"])

    # ---- Q2 table
    q2_rows = []
    q2_rows.append(["<b>test.txt</b> (" + f'{test["documents"]:,} docs, {test["words"]:,} words)'] +
                   [f'<b>{test[n]["tokens_per_word"]:.2f}</b>' for n, _ in names])
    for k, v in q2["inputs"].items():
        q2_rows.append([k.replace("_", " ")] + [f'{v[n]["tokens_per_word"]:.2f}' for n, _ in names])

    # ---- Q3
    q3_blocks = []
    for k in text["q3_cases"]:
        v = q3[k]
        pieces = " ".join(tok(p) for p in v["pieces"][:40]) + (" …" if len(v["pieces"]) > 40 else "")
        nums = ", ".join(f'{lab} {v[n]["tokens_per_word"]:.2f}' for n, lab in names)
        q3_blocks.append(f'<div class="case"><b>{e(text["q3_cases"][k]["title"])}</b> '
                         f'<span class="k">tokens/word: {nums}</span><br>'
                         f'{ur(v["text"][:160])}<br><span class="pieces" dir="ltr">Our tokens, in order: {pieces}</span>'
                         f'<p>{text["q3_cases"][k]["why"]}</p></div>')

    machine = train_log["machine"]
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>Urdu BPE Tokenizer: Report</title>
<style>
@page {{ size: A4; margin: 13mm 14mm; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 8.6pt; line-height: 1.32; color: #111; }}
h1 {{ font-size: 13pt; margin: 0 0 1mm; }} h2 {{ font-size: 10pt; margin: 3mm 0 1mm; border-bottom: 1px solid #999; }}
p {{ margin: 0.8mm 0 1.4mm; }} .meta {{ color: #444; margin-bottom: 2mm; }}
table {{ border-collapse: collapse; margin: 1mm 0 1.5mm; }} th, td {{ border: 1px solid #bbb; padding: 0.6mm 1.4mm; vertical-align: top; }}
th {{ background: #eee; text-align: left; }} td {{ text-align: left; }}
.grid td {{ font-size: 8pt; white-space: nowrap; }} .k {{ color: #666; font-size: 7pt; }}
.ur, .tok {{ font-family: "Segoe UI", "Arial", sans-serif; unicode-bidi: isolate; }}
.tok {{ background: #eef3f8; border-radius: 2px; padding: 0 1px; }}
.case {{ margin: 1mm 0 2mm; }} .pieces {{ font-size: 8pt; }} code {{ font-size: 7.6pt; }}
.two {{ display: flex; gap: 4mm; align-items: flex-start; }} img {{ max-width: 100%; }}
.small {{ font-size: 7.6pt; color: #333; }}
</style></head><body>
<h1>Building an Urdu Byte-Level BPE Tokenizer from Scratch</h1>
<div class="meta">CS 417 Large Language Models, Assignment 1 · {e(text["author"])} · Code, data card and README in the archive; train/val/test .txt and .bin files:
<a href="{e(text["drive"])}">{e(text["drive"])}</a></div>

<h2>1. Corpus</h2>
<div class="two"><div>{table(["Source", "Genre", "MB", "Docs", "Share"], corpus_rows)}</div>
<div><p>{text["corpus"]}</p>
<p class="small">Totals: {tot['bytes'] / 1e6:,.0f} MB, {tot['docs']:,} documents, {tot['words']:,} words,
{tot['unique_words']:,} unique words. Split 98/1/1 by document with seed {corpus['seed']}: train
{corpus['splits']['train']['bytes'] / 1e6:,.0f} MB, val {corpus['splits']['val']['bytes'] / 1e6:,.1f} MB,
test {corpus['splits']['test']['bytes'] / 1e6:,.1f} MB. Details in <code>DATA_CARD.md</code>.</p></div></div>
<p>{text["normalisation"]}</p>

<h2>2. Tokenizer design</h2>
<p><b>Pre-tokenisation pattern.</b> <code>{e(text["pattern"])}</code></p>
<p>{text["pattern_explained"]}</p>
<p><b>Training.</b> {text["training"]} On the 1 MB sample, the fast trainer learned exactly the same
{ref['merges_compared']:,} merges as the reference trainer (identical: {ref['identical']}), {ref['speedup']}× faster
({ref['fast_seconds']} s vs {ref['reference_seconds']} s). Full training on train.txt
({train_log['train_bytes'] / 1e6:,.0f} MB, {train_log['words']:,} words, {train_log['distinct_words']:,} distinct)
took <b>{train_log['total_seconds'] / 60:.1f} min wall-clock</b> (counting {train_log['count_seconds']:.0f} s with
{train_log['workers']} processes, {train_log['merges']:,} merges {train_log['merge_seconds']:.0f} s) on an
Intel Core i5-12500H (12 cores / 16 threads), 15.6 GB RAM, {e(machine['os'])}, Python {machine['python']}.
Encoding: train.bin {enc_train['tokens']:,} tokens ({enc_train['seconds'] / 60:.1f} min), val.bin
{enc_val['tokens']:,} tokens; every block was decoded back and matched the text exactly.</p>

<h2>3. Q1: What did the merges learn?</h2>
<table class="grid">{grid}</table>
<p class="small">Merges 1–50 as decoded text (␣ = space). <sup>L</sup> = rebuilds a two-byte Urdu letter;
<sup>✗</sup> = not valid UTF-8 on its own (shown as escaped bytes).</p>
{table(["Merge", "ID", "Left", "Right", "New token"], later)}
<p>{text["q1"]}</p>
<p class="small"><b>20 longest tokens:</b> {longest}</p>

<h2>4. Q2: Comparison with existing tokenizers (tokens per word, lower is better)</h2>
<div class="two"><div>{table(["Input"] + [lab for _, lab in names], q2_rows)}</div>
<div style="flex:1"><img src="analysis/tokens_per_word.png"><p class="small">Each input was normalised first
(the same text goes to all three tokenizers). Words = whitespace-separated units.</p></div></div>
<p>{text["q2"]}</p>

<h2>5. Q3: Inputs our tokenizer handles badly</h2>
{''.join(q3_blocks)}
</body></html>"""
    out = os.path.join(REPORT, "report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    pdf = os.path.join(REPORT, "report.pdf")
    subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                    "file:///" + out.replace("\\", "/")], check=True, timeout=120)
    print("wrote", out, "and", pdf)


if __name__ == "__main__":
    main()
