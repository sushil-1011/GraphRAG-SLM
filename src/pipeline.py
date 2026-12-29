"""Three comparable QA modes. Only the graph mode inspects graph objects."""

from time import perf_counter

import psutil

from config import MODES, Config

from .index import Index
from .ollama import generate
from .retrieval import retrieve, tokens
from .verify import verify


def memory():
    rss = 0
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            if "ollama" in (p.info["name"] or "").lower() and p.info["memory_info"]:
                rss += p.info["memory_info"].rss
        except psutil.Error:
            continue
    return dict(
        python_mib=psutil.Process().memory_info().rss / 2**20,
        ollama_mib=rss / 2**20 if rss else None,
    )


def ask(question: str, mode: str, idx: Index | None, cfg: Config) -> dict:
    if mode not in MODES or not question.strip():
        raise ValueError("Choose a mode and enter a question.")
    if mode != MODES[0] and idx is None:
        raise ValueError("Index documents first.")
    start = perf_counter()
    psutil.cpu_percent()
    if mode == MODES[0]:
        idx = None
        data = dict(
            context="",
            chunks=[],
            paths=[],
            fallback=False,
            retrieval_s=0.0,
            graph_s=0.0,
        )
    else:
        data = retrieve(idx, question, mode == MODES[2], cfg)
    context = data.pop("context")
    result = dict(
        mode=mode,
        question=question,
        context_tokens=tokens(context),
        **data,
        **generate(question, context, cfg),
    )
    result.update(verify(result, idx))
    result.update(
        latency_s=perf_counter() - start, cpu_percent=psutil.cpu_percent(), **memory()
    )
    return result
