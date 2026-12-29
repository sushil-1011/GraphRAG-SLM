"""Isolated HotpotQA evaluation. Persist individual successes and failures immediately."""

import argparse
import json
import logging
import platform
import sys
from dataclasses import asdict, replace
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import psutil

from config import MODES, RESULTS, Config
from src.graph import build
from src.index import Index, vectors
from src.ingestion import candidates, cases, nlp
from src.metrics import answers, evidence
from src.ollama import generate, status
from src.pipeline import ask
from src.retrieval import retrieve


def write(folder: Path, name: str, record: dict):
    with (folder / name).open("a", encoding="utf8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def run(
    cfg: Config, n: int, split: str, modes: list = MODES, progress=None, report=True
):
    model = status(cfg)
    if not model["available"]:
        raise RuntimeError("Pull " + cfg.model + " first.")
    folder = RESULTS / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + "-" + split
    )
    folder.mkdir(parents=True)
    start = perf_counter()
    nlp()
    vectors(["Warm up."])
    warm = generate("What is two plus two?", "", cfg)
    info = dict(
        settings=asdict(cfg),
        split=split,
        n=n,
        modes=modes,
        model=model,
        warmup=warm,
        initialization_s=perf_counter() - start,
        platform=platform.platform(),
        cpu=platform.processor() or platform.machine(),
        logical_cpus=psutil.cpu_count(),
        ram_gib=psutil.virtual_memory().total / 2**30,
        python=sys.version,
        packages={
            p: version(p)
            for p in "torch numpy pandas networkx streamlit spacy en-core-web-sm datasets sentence-transformers transformers faiss-cpu".split()
        },
    )
    (folder / "run.json").write_text(json.dumps(info, indent=2), encoding="utf8")
    for i, row in enumerate(cases(n, split, cfg.seed)):
        docs = candidates(row["context"])
        idx = None
        try:
            if any(m != MODES[0] for m in modes):
                idx = Index(docs, cfg)
            if MODES[2] in modes:
                idx.connect()
                for depth in (1, 2, 3):
                    result = retrieve(
                        idx, row["question"], True, replace(cfg, depth=depth)
                    )
                    write(
                        folder,
                        "depth.jsonl",
                        dict(
                            id=row["id"],
                            depth=depth,
                            **evidence(
                                result["chunks"], row["supporting_facts"], cfg.k
                            ),
                        ),
                    )
                for count in sorted(set([1, len(docs) // 2, len(docs)])):
                    ids = {d["doc"] for d in docs[:count]}
                    start = perf_counter()
                    g = build([c for c in idx.chunks if c["doc"] in ids])
                    write(
                        folder,
                        "build.jsonl",
                        dict(
                            id=row["id"],
                            documents=count,
                            seconds=perf_counter() - start,
                            nodes=len(g),
                        ),
                    )
        except Exception as e:
            logging.exception("Index or ablation failure")
            write(folder, "errors.jsonl", dict(id=row["id"], error=str(e)))
        # Rotate the order to distribute prompt cache and thermal effects.
        order = modes[i % len(modes) :] + modes[: i % len(modes)]
        for mode in order:
            record = {
                key: row[key]
                for key in ["id", "type", "level", "question", "supporting_facts"]
            }
            record.update(truth=row["answer"], mode=mode)
            try:
                data = ask(row["question"], mode, idx, cfg)
                record.update(data, **answers(data["answer"], row["answer"]))
                if mode != MODES[0]:
                    record.update(
                        evidence(data["chunks"], row["supporting_facts"], cfg.k),
                        index_s=idx.vector_s,
                    )
                    if mode == MODES[2]:
                        record["build_s"] = idx.graph_s
                record["success"] = True
            except Exception as exc:
                logging.exception("Failed question %s", row["id"])
                record.update(success=False, error=str(exc))
            write(folder, "raw.jsonl", record)
            logging.info(
                "%d/%d %s %s %.2fs",
                i + 1,
                n,
                mode,
                record.get("answer", "FAILED"),
                record.get("latency_s", 0),
            )
        if progress:
            progress((i + 1) / n)
    if report:
        from src.report import summarize

        summarize(folder)
    return folder


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--size", type=int, default=20)
    p.add_argument("--split", choices=["pilot", "heldout"], default="pilot")
    p.add_argument("--mode", choices=MODES)
    p.add_argument("--budget", type=int)
    p.add_argument("--k", type=int)
    p.add_argument("--raw-only", action="store_true")
    args = p.parse_args()
    cfg = Config.load()
    print(
        run(
            replace(cfg, budget=args.budget or cfg.budget, k=args.k or cfg.k),
            args.size,
            args.split,
            [args.mode] if args.mode else MODES,
            report=not args.raw_only,
        )
    )
