"""Regenerate summaries and PNGs solely from saved observations."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import MODES

COLORS = dict(zip(MODES, ["#637491", "#00867a", "#4750c8"]))
METRICS = {
    "em": "Exact match",
    "f1": "Answer token F1",
    "precision_k": "Precision at K · relevant chunks",
    "recall_k": "Recall at K · supporting facts",
    "coverage": "All supporting facts retrieved",
    "grounded": "Evidence faithfulness · strict lexical proxy",
    "unsupported": "Unmatched claims · lexical proxy",
    "latency_s": "Mean response time",
    "python_mib": "Mean Python process memory",
}
NUMERIC = list(METRICS) + [
    "accuracy",
    "abstained",
    "doc_recall",
    "fact_f1",
    "mrr",
    "citation_validity",
    "relevance",
    "context_tokens",
    "input_tokens",
    "output_tokens",
    "tokens_s",
    "retrieval_s",
    "graph_s",
    "generation_s",
    "load_s",
    "index_s",
    "build_s",
    "ollama_mib",
    "cpu_percent",
]


def read(folder, name):
    path = folder / name
    return (
        pd.DataFrame(
            [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
        )
        if path.exists()
        else pd.DataFrame()
    )


def finish(fig, ax, folder, name, title, ylabel, unit=False):
    ax.set_title(title, loc="left", fontsize=14, pad=16, weight="bold", color="#192740")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color="#dfe5ef", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["right", "top", "left"]].set_visible(False)
    if unit:
        ax.set_ylim(0, 1.13)
    else:
        ax.set_ylim(0, max(0.001, ax.get_ylim()[1]) * 1.18)
    fig.tight_layout()
    fig.savefig(folder / (name + ".png"), dpi=220, facecolor="white")
    plt.close(fig)


def summarize(folder: Path):
    raw = read(folder, "raw.jsonl")
    if raw.empty:
        raise ValueError("No observations available.")
    raw.to_csv(folder / "raw.csv", index=False)
    frame = raw[raw.success].copy()
    if not frame.empty:
        # A pairwise evidence audit can be done blind to system labels in this sheet.
        audit = frame[frame["mode"] != MODES[0]]
        if not audit.empty:
            import random

            records = []
            for _, group in audit.groupby("type"):
                sample = sorted(set(group["id"]))
                random.Random(42).shuffle(sample)
                for _, r in group[group.id.isin(sample[:3])].iterrows():
                    records.append(
                        dict(
                            id=r.id,
                            question=r.question,
                            answer=r.answer,
                            explanation=r.explanation,
                            cited=r.sources,
                            evidence="\n".join(
                                c["id"] + " " + c["text"]
                                for c in r.chunks
                                if c["id"] in r.sources
                            ),
                            support_label="",
                            notes="",
                            system=r["mode"],
                        )
                    )
            sheet = (
                pd.DataFrame(records)
                .sample(frac=1, random_state=42)
                .reset_index(drop=True)
            )
            sheet.pop("system").to_csv(folder / "review-key.csv", index_label="item")
            sheet.to_csv(folder / "review.csv", index_label="item")
    names = [m for m in MODES if m in raw["mode"].values]
    table = (
        raw.groupby("mode")
        .success.agg(["size", "sum"])
        .rename(columns={"size": "attempted", "sum": "successful"})
        .reindex(names)
    )
    if not frame.empty:
        agg = frame.groupby("mode")
        table = table.join(agg[[c for c in NUMERIC if c in frame]].mean())
        table["median_s"] = agg.latency_s.median()
        table["p95_s"] = agg.latency_s.quantile(0.95)
        table["pairs_complete"] = int(
            (frame.groupby("id")["mode"].nunique() == len(names)).sum()
        )
    table.to_csv(folder / "summary.csv")
    table.reset_index().to_json(folder / "summary.json", orient="records", indent=2)
    if frame.empty:
        return table
    k = json.loads((folder / "run.json").read_text(encoding="utf8"))["settings"]["k"]
    for field, title in METRICS.items():
        title = title.replace("at K", f"at {k}")
        if field not in table or table[field].isna().all():
            continue
        s = table[field].dropna()
        fig, ax = plt.subplots(figsize=(7, 4))
        if field == "python_mib":
            title = "Mean resident memory after response"
            table[["python_mib", "ollama_mib"]].rename(
                columns={"python_mib": "Python", "ollama_mib": "Ollama processes"}
            ).plot.bar(ax=ax, rot=0, color=["#4750c8", "#00867a"])
            ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
            ax.set_xlabel("")
            for bars in ax.containers:
                ax.bar_label(bars, fmt="%.0f", padding=3)
        else:
            bars = ax.bar(
                s.index, s.values, color=[COLORS[m] for m in s.index], width=0.52
            )
            ax.bar_label(bars, fmt="%.3f", padding=4)
        ratio = field not in ("latency_s", "python_mib")
        finish(
            fig,
            ax,
            folder,
            field,
            title,
            "Mean score or rate (0–1)"
            if ratio
            else ("Seconds" if field == "latency_s" else "MiB"),
            ratio,
        )
    types = frame.pivot_table(index="type", columns="mode", values="f1", aggfunc="mean")
    types.to_csv(folder / "types.csv")
    fig, ax = plt.subplots(figsize=(8, 4.6))
    types.plot.bar(ax=ax, rot=0, color=[COLORS[m] for m in types.columns])
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.2f", padding=2)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3)
    ax.set_xlabel("Question type")
    finish(
        fig, ax, folder, "types", "Answer F1 by question type", "Mean token F1", True
    )
    for name, x, y, title, xlabel, ylabel in [
        (
            "depth",
            "depth",
            "recall_k",
            "Graph retrieval by maximum depth",
            "BFS depth (edges)",
            "Mean supporting-fact recall at K",
        ),
        (
            "build",
            "documents",
            "seconds",
            "Graph construction by document count",
            "Candidate documents",
            "Mean seconds (extraction and edges)",
        ),
    ]:
        data = read(folder, name + ".jsonl")
        if data.empty:
            continue
        line = data.groupby(x)[y].mean()
        line.to_csv(folder / (name + ".csv"))
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(line.index, line.values, "o-", color="#4750c8", lw=2, ms=7)
        for a, b in line.items():
            ax.annotate(
                f"{b:.3f}",
                (a, b),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
            )
        ax.set_xticks(line.index)
        ax.set_xlabel(xlabel)
        finish(
            fig,
            ax,
            folder,
            name,
            title,
            ylabel.replace("at K", f"at {k}"),
            name == "depth",
        )
    return table


if __name__ == "__main__":
    import sys

    for directory in sys.argv[1:]:
        print(summarize(Path(directory)))
