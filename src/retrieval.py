"""Query matching, bounded multi-source BFS, scoring and token-aware packing."""

import json
import re
from collections import deque
from functools import lru_cache
from time import perf_counter

import numpy as np

from config import STORAGE, Config

from .graph import mentions, norm
from .index import Index, vectors
from .ingestion import clean, nlp


@lru_cache(1)
def tokenizer():
    from tokenizers import Tokenizer

    return Tokenizer.from_file(str(STORAGE / "qwen.json"))


def tokens(text: str) -> int:
    return len(tokenizer().encode(text).ids)


def match(idx: Index, question: str, cfg: Config) -> dict:
    g = idx.graph
    doc = nlp()(question)
    terms = list(dict.fromkeys(s[0] for s in mentions(doc).values()))
    words = [t.lemma_.lower() for t in doc if t.is_alpha and not t.is_stop]

    def contained(t, s):
        return re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", s)

    exact = [n for n in g if contained(g.nodes[n]["label"], question)]
    normalized = [n for n in g if n and contained(n, norm(question))]
    seeds = []
    for n in sorted(exact, key=len, reverse=True) + sorted(
        normalized, key=len, reverse=True
    ):
        if not any(contained(n, m) for m in seeds):
            seeds.append(n)
    method = "literal" if exact else "normalized"
    if not seeds and len(g):
        scores = idx.entities @ vectors(terms or [question]).T
        top = scores.max(axis=1)
        seeds = [list(g)[i] for i in np.argsort(-top)[:3] if top[i] >= cfg.threshold]
        method = "semantic"
    return dict(
        terms=terms,
        keywords=words,
        seeds=seeds[: min(6, cfg.nodes)],
        method=method if seeds else "none",
    )


def bfs(g, seeds: list, cfg: Config, similarities: dict) -> list:
    """Permit incoming edges but never invert the stored fact or repeat a node."""
    todo = deque(((s,), []) for s in seeds)
    seen = set(seeds)
    out = []
    used = set()
    while todo and len(out) < cfg.nodes * 4:
        nodes, path = todo.popleft()
        u = nodes[-1]
        if len(path) >= cfg.depth:
            continue
        options = []
        for a, b, key, d in list(g.out_edges(u, keys=True, data=True)) + list(
            g.in_edges(u, keys=True, data=True)
        ):
            v = b if a == u else a
            if v in nodes:
                continue
            priority = (
                d["quality"]
                + similarities.get(d["chunk"], 0)
                - 0.05 * np.log1p(g.degree(v))
            )
            options.append((priority, v, key, d))
        for _, v, key, d in sorted(options, key=lambda x: -x[0])[:10]:
            if v not in seen and len(seen) >= cfg.nodes:
                continue
            edges = path + [dict(d, key=key)]
            signature = frozenset((e["subject"], e["object"], e["key"]) for e in edges)
            if signature in used:
                continue
            used.add(signature)
            seen.add(v)
            out.append(edges)
            if len(out) >= cfg.nodes * 4:
                break
            todo.append((nodes + (v,), edges))
    return out


def hybrid(idx, q, base, info, cfg):
    g = idx.graph
    sims = {c["id"]: float(np.clip(c["similarity"], 0, 1)) for c in base}
    seeds = set(info["seeds"])
    start = perf_counter()
    paths = bfs(g, info["seeds"], cfg, sims)
    elapsed = perf_counter() - start
    if not paths:
        return base[: cfg.k], [], elapsed

    def score(features):
        return float(np.average(features, weights=cfg.weights))

    lookup = {c["id"]: c for c in idx.chunks}
    active = {e["chunk"] for p in paths for e in p}
    for cid in active - sims.keys():
        i = int(cid[1:]) - 1
        sims[cid] = float(np.clip(idx.faiss.reconstruct(i) @ q[0], 0, 1))

    def features(p):
        nodes = {e[k] for e in p for k in ("subject", "object")}
        span = len({e["doc"] for e in p}) / len(p)
        connected = (len(p) / cfg.depth + span) / 2
        return [
            np.mean([sims[e["chunk"]] for e in p]),
            len(nodes & seeds) / len(seeds),
            connected,
            np.mean([e["quality"] for e in p]),
            float(all(e["sentence"] for e in p)),
            1 / len(p),
        ]

    ranked = sorted(paths, key=lambda p: -score(features(p)))[: cfg.paths]
    pool = {c["id"]: c for c in base}
    for cid in active:
        pool.setdefault(cid, dict(lookup[cid], similarity=sims[cid]))

    def rank(c):
        cid = c["id"]
        related = [p for p in ranked if any(e["chunk"] == cid for e in p)]
        relevance = float(any(cid in g.nodes[n]["chunks"] for n in seeds))
        vals = [sims[cid], relevance, 0, 0, 1, 0]
        if related:
            f = features(related[0])
            vals[2:] = [score(f), *f[3:]]
        return score(vals)

    ranked_chunks = sorted(
        [dict(c, score=rank(c)) for c in pool.values()], key=lambda c: -c["score"]
    )
    return ranked_chunks[: cfg.k], ranked, elapsed


def encode_context(chunks, paths):
    def triple(e):
        return f"{e['subject']} -{e['predicate']}-> {e['object']} [{e['chunk']}]"

    return json.dumps(
        {
            "documents": {c["id"]: [c["title"], c["text"]] for c in chunks},
            "paths": [[triple(e) for e in p] for p in paths],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")


def pack(chunks, paths, budget):
    kept = []
    seen = set()
    for c in chunks:
        sentences = []
        for s in c["sentences"]:
            k = clean(s["text"]).casefold()
            if k in seen:
                continue
            trial = dict(
                c,
                sentences=sentences + [s],
                text=clean(" ".join(x["text"] for x in sentences + [s])),
            )
            if tokens(encode_context(kept + [trial], [])) <= budget - (
                min(112, budget // 5) if paths else 0
            ):
                sentences.append(s)
                seen.add(k)
                selected = trial
        if sentences:
            kept.append(selected)
    refs = {(c["id"], s["sid"]) for c in kept for s in c["sentences"]}
    linked = []
    for p in paths:
        if (
            all((e["chunk"], e["sid"]) in refs for e in p)
            and tokens(encode_context(kept, linked + [p])) <= budget
        ):
            linked.append(p)
    return kept, linked, encode_context(kept, linked)


def retrieve(idx: Index, question: str, graph: bool, cfg: Config) -> dict:
    start = perf_counter()
    q = vectors([clean(question)])
    base = idx.search(q, cfg.k * 3 if graph else cfg.k)
    info = {}
    paths = []
    elapsed = 0.0
    if graph:
        info = match(idx, question, cfg)
        base, paths, elapsed = hybrid(idx, q, base, info, cfg)
    chunks, linked, context = pack(base, paths, cfg.budget)
    return dict(
        chunks=chunks,
        paths=linked,
        context=context,
        query=info,
        graph_s=elapsed,
        retrieval_s=perf_counter() - start,
        fallback=graph and not linked,
    )
