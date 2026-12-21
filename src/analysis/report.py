"""M6: turn the results/ JSON files into the report's tables and figures.

Reads whatever exists (missing runs are skipped, so this can run at any stage):
  results/ppl/*.json            perplexity per model
  results/cpt/*.json            CPT runs (log history, settings)
  results/sft/*.json            SFT runs
  results/metrics/*.json        automatic metrics per model
  results/judge/<judge>/*.jsonl judge verdicts (bootstrap CIs are computed from the items)
Writes:
  report/figures/{cpt_loss,rq1_tradeoff,judge_scores,sft_loss}.png
  results/final/summary.md      every table for the report
  results/final/summary.json
  results/final/failure_candidates.md   S1 answers to annotate for the failure analysis

Usage:  python -m src.analysis.report [--judge claude-opus-5-5]
"""
import argparse
import random
from pathlib import Path

from src.common.io import read_json, read_jsonl, write_json
from src.common.log import get_logger
from src.common.paths import repo_path

log = get_logger("report")

# Validated default categorical palette (light mode), chart chrome and ink.
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
LANG_COLOR = {"urdu": BLUE, "english": ORANGE}
MODEL_COLOR = {"base": YELLOW, "instruct": AQUA, "S2": ORANGE, "S1": BLUE}
MODEL_NAME = {"base": "Qwen2.5-0.5B (base)", "instruct": "Qwen2.5-0.5B-Instruct",
              "S2": "S2: base → SFT", "S1": "S1: CPT → SFT (ours)"}
ARMS = [("base", 0), ("cpt_A1", 50), ("cpt_A2", 75), ("cpt_A3", 90), ("cpt_A4", 100)]
GROUPS = ["qa/ur", "qa/en", "summarization/ur", "summarization/en", "translation/en-ur", "translation/ur-en"]
GROUP_NAME = {"qa/ur": "QA\nUrdu", "qa/en": "QA\nEnglish", "summarization/ur": "Summary\nUrdu",
              "summarization/en": "Summary\nEnglish", "translation/en-ur": "Translate\nen→ur",
              "translation/ur-en": "Translate\nur→en"}


def style():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK,
        "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "legend.labelcolor": INK2, "lines.linewidth": 2, "lines.markersize": 7,
    })
    return plt


def load_dir(path) -> dict:
    path = Path(path)
    return {p.stem: read_json(p) for p in sorted(path.glob("*.json"))} if path.exists() else {}


def bootstrap_mean(values: list[float], n: int = 10000, seed: int = 1234) -> tuple[float, float, float]:
    rng = random.Random(seed)
    k = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(k)) / k for _ in range(n))
    return sum(values) / k, means[int(0.025 * n)], means[int(0.975 * n) - 1]


def series(log_history: list[dict], key: str) -> tuple[list, list]:
    pts = [(h["step"], h[key]) for h in log_history if key in h and "step" in h]
    return [p[0] for p in pts], [p[1] for p in pts]


def end_label(ax, xs, ys, text, color):
    if xs:
        ax.annotate(text, (xs[-1], ys[-1]), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8, color=INK2)
        ax.plot(xs[-1], ys[-1], "o", color=color, markersize=4)


# ---------------------------------------------------------------- figures
def fig_cpt_loss(plt, cpt: dict, out: Path):
    runs = [r for r in ("A1", "A2", "A3", "A4", "MAIN") if r in cpt]
    if not runs:
        return None
    fig, axes = plt.subplots(1, len(runs), figsize=(1.9 * len(runs) + 0.6, 2.6), sharey=True, squeeze=False)
    for ax, run in zip(axes[0], runs):
        h = cpt[run]["log_history"]
        xs, ys = series(h, "loss")
        ax.plot(xs, ys, color=INK2, linewidth=1, alpha=0.6, label="train (mixed)")
        for lang in ("urdu", "english"):
            xs, ys = series(h, f"eval_{lang}_loss")
            ax.plot(xs, ys, color=LANG_COLOR[lang], marker="o", markersize=3, label=f"val {lang.title()}")
        ax.set_title(f"{run} · {round(cpt[run]['data']['urdu_share'] * 100)}% Urdu")
        ax.set_xlabel("optimiser step")
    axes[0][0].set_ylabel("loss (nats/token)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.tight_layout()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out


def fig_rq1(plt, ppl: dict, out: Path):
    # Arms are ordered settings, so they sit at evenly spaced positions (0, 50, 75, 90, 100% Urdu).
    pts = [(pos, ppl[label]) for pos, (label, _) in enumerate(ARMS) if label in ppl]
    if len(pts) < 2 or "base" not in ppl:
        return None
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for lang in ("urdu", "english"):
        base = ppl["base"]["sets"][lang]["ppl"]
        xs = [s for s, r in pts]
        ys = [100 * (r["sets"][lang]["ppl"] / base - 1) for _, r in pts]
        ax.plot(xs, ys, color=LANG_COLOR[lang], marker="o", markersize=8, markeredgecolor="white",
                markeredgewidth=1.5)
        end_label(ax, xs, ys, f"{lang.title()} PPL", LANG_COLOR[lang])
    ax.axhline(0, color=AXIS, linewidth=1)
    ax.set_xticks(range(len(ARMS)), ["no CPT", "50%", "75%", "90%", "100%"])
    ax.set_xlim(-0.3, len(ARMS) - 0.3)
    ax.set_xlabel("Urdu share of the CPT data (same token budget)")
    ax.set_ylabel("PPL change vs. base model (%)")
    ax.set_title("RQ1: more Urdu data, Urdu vs. English perplexity")
    fig.tight_layout()
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out


def fig_judge(plt, judge_items: dict, items: dict, out: Path):
    models = [m for m in ("base", "instruct", "S2", "S1") if m in judge_items]
    if not models:
        return None
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    width = 0.8 / len(models)
    for k, m in enumerate(models):
        xs, ys, lo, hi = [], [], [], []
        for g, group in enumerate(GROUPS):
            vals = [v["overall"] for v in judge_items[m] if items[v["id"]]["group"] == group]
            if not vals:
                continue
            mean, a, b = bootstrap_mean(vals)
            xs.append(g - 0.4 + width * (k + 0.5))
            ys.append(mean)
            lo.append(mean - a)
            hi.append(b - mean)
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="o", color=MODEL_COLOR[m], markersize=7, elinewidth=1.5,
                    capsize=0, markeredgecolor="white", markeredgewidth=1, label=MODEL_NAME[m])
    ax.set_xticks(range(len(GROUPS)), [GROUP_NAME[g] for g in GROUPS])
    ax.set_ylim(0.8, 5.2)
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_ylabel("judge overall score (1-5)")
    ax.set_title("LLM-as-a-Judge, mean and 95% bootstrap CI (10 prompts each)")
    ax.legend(loc="upper center", ncol=len(models), bbox_to_anchor=(0.5, -0.22))
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out


def fig_sft_loss(plt, sft: dict, out: Path):
    runs = [r for r in ("S2", "S1") if r in sft]
    if not runs:
        return None
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for run in runs:
        h, color = sft[run]["log_history"], MODEL_COLOR[run]
        xs, ys = series(h, "loss")
        ax.plot(xs, ys, color=color, linewidth=1, alpha=0.45)
        xs, ys = series(h, "eval_loss")
        ax.plot(xs, ys, color=color, marker="o", markersize=4, label=f"{MODEL_NAME[run]} (val)")
    ax.set_xlabel("optimiser step")
    ax.set_ylabel("loss on assistant tokens")
    ax.set_title("SFT loss (thin: train, dots: validation)")
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out


# ---------------------------------------------------------------- tables
def md_table(header: list[str], rows: list[list]) -> str:
    fmt = lambda v: f"{v:.3f}" if isinstance(v, float) else ("–" if v is None else str(v))  # noqa: E731
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def pairwise_ci(rows: list[dict], a: str, n: int = 10000, seed: int = 1234) -> tuple[float, float, float]:
    vals = [1.0 if r["winner"] == a else 0.5 if r["winner"] == "tie" else 0.0 for r in rows]
    return bootstrap_mean(vals, n, seed)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--results-dir", default="results")
    p.add_argument("--figures-dir", default="report/figures")
    p.add_argument("--eval-set", default="eval_sets/bilingual_prompts.jsonl")
    p.add_argument("--judge", default="claude-opus-5-5")
    args = p.parse_args()

    res = repo_path(args.results_dir)
    figs = repo_path(args.figures_dir)
    figs.mkdir(parents=True, exist_ok=True)
    plt = style()
    items = {it["id"]: {**it, "group": f"{it['task']}/{it['lang']}"} for it in read_jsonl(repo_path(args.eval_set))}
    ppl, cpt, sft = load_dir(res / "ppl"), load_dir(res / "cpt"), load_dir(res / "sft")
    metrics = load_dir(res / "metrics")
    jdir = res / "judge" / args.judge
    judge_items = {p.stem[len("score_"):]: list(read_jsonl(p)) for p in sorted(jdir.glob("score_*.jsonl"))} \
        if jdir.exists() else {}
    pairs = {p.stem[len("pair_"):]: list(read_jsonl(p)) for p in sorted(jdir.glob("pair_*.jsonl"))} \
        if jdir.exists() else {}

    made = [f for f in (fig_cpt_loss(plt, cpt, figs / "cpt_loss.png"), fig_rq1(plt, ppl, figs / "rq1_tradeoff.png"),
                        fig_judge(plt, judge_items, items, figs / "judge_scores.png"),
                        fig_sft_loss(plt, sft, figs / "sft_loss.png")) if f]
    summary, md = {}, ["# Results summary (generated by src/analysis/report.py)\n"]

    if ppl:
        rows = [[label, r["sets"].get("urdu", {}).get("ppl"), r["sets"].get("urdu", {}).get("bits_per_byte"),
                 r["sets"].get("english", {}).get("ppl"), r["sets"].get("english", {}).get("bits_per_byte")]
                for label, r in ppl.items()]
        md += ["## Held-out perplexity\n", md_table(["model", "Urdu PPL", "Urdu bits/byte", "English PPL",
                                                       "English bits/byte"], rows), ""]
        summary["ppl"] = {label: {k: v["ppl"] for k, v in r["sets"].items()} for label, r in ppl.items()}
    if cpt:
        rows = [[run, r["data"]["urdu_share"], r["data"]["total_tokens"], r["val_ppl"]["urdu_before"],
                 r["val_ppl"]["urdu_after"], r["val_ppl"]["english_before"], r["val_ppl"]["english_after"],
                 round(r["train_runtime_s"] / 3600, 2)] for run, r in cpt.items()]
        md += ["## CPT runs (validation PPL before → after)\n",
               md_table(["run", "Urdu share", "tokens", "Urdu before", "Urdu after", "English before",
                         "English after", "hours"], rows), ""]
    if metrics:
        rows = []
        for label, m in metrics.items():
            g = m["groups"]
            rows.append([label, g["all"]["language_consistency"], g.get("summarization/ur", {}).get("language_consistency"),
                         g.get("translation/en-ur", {}).get("chrf"), g.get("translation/ur-en", {}).get("chrf"),
                         g["all"]["truncated"], g["all"]["repetition"]])
        md += ["## Automatic metrics on the 60 prompts\n",
               md_table(["model", "language consistency", "lang. consistency (Urdu summaries)",
                         "chrF++ en→ur", "chrF++ ur→en", "truncated", "repetition"], rows), ""]
    if judge_items:
        rows = []
        for label, verdicts in judge_items.items():
            mean, lo, hi = bootstrap_mean([v["overall"] for v in verdicts])
            per = {g: round(sum(v["overall"] for v in verdicts if items[v["id"]]["group"] == g) /
                            max(1, sum(items[v["id"]]["group"] == g for v in verdicts)), 2) for g in GROUPS}
            rows.append([label, f"{mean:.2f} [{lo:.2f}, {hi:.2f}]", *[per[g] for g in GROUPS]])
        md += ["## LLM-as-a-Judge overall score (1-5), mean [95% bootstrap CI]\n",
               md_table(["model", "all", *[GROUP_NAME[g].replace("\n", " ") for g in GROUPS]], rows), ""]
    if pairs:
        rows = []
        for name, verdicts in pairs.items():
            a, b = name.split("_vs_")
            mean, lo, hi = pairwise_ci(verdicts, a)
            rows.append([f"{a} vs {b}", sum(v["winner"] == a for v in verdicts),
                         sum(v["winner"] == b for v in verdicts), sum(v["winner"] == "tie" for v in verdicts),
                         f"{mean:.2f} [{lo:.2f}, {hi:.2f}]"])
        md += ["## Pairwise comparisons (win rate of the first model, ties count 0.5)\n",
               md_table(["comparison", "wins", "losses", "ties", "win rate [95% CI]"], rows), ""]

    # Failure-case candidates for S1 (manual annotation in the report).
    if "S1" in metrics:
        gens = {g["id"]: g for g in read_jsonl(res / "generations" / "S1.jsonl")}
        scores = {v["id"]: v for v in judge_items.get("S1", [])}
        lines = ["# S1 failure-case candidates\n", "Annotate each: hallucination / code-switching / "
                 "wrong language / repetition / truncation / other.\n"]
        for row in metrics["S1"]["items"]:
            v = scores.get(row["id"], {})
            reasons = [r for r, hit in (("wrong language", not row["lang_ok"]), ("truncated", row["truncated"]),
                                        ("repetition", row["repetition"] > 0.2),
                                        ("judge ≤ 2", v.get("overall", 5) <= 2)) if hit]
            if reasons:
                it = items[row["id"]]
                lines += [f"## {row['id']} ({', '.join(reasons)})\n", f"**Prompt:** {it['prompt'][:500]}\n",
                          f"**Reference:** {it['reference'][:300]}\n", f"**S1:** {gens[row['id']]['output'][:600]}\n",
                          f"**Judge:** {v.get('reasoning', '–')}\n", "---\n"]
        (repo_path(args.results_dir) / "final").mkdir(parents=True, exist_ok=True)
        (res / "final" / "failure_candidates.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")

    (res / "final").mkdir(parents=True, exist_ok=True)
    (res / "final" / "summary.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    write_json({**summary, "figures": [str(f) for f in made]}, res / "final" / "summary.json")
    log.info("figures: %s; tables: %s", [f.name for f in made], res / "final" / "summary.md")


if __name__ == "__main__":
    main()
