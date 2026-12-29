"""Normalized MiniLM embeddings backed by a content-addressed SQLite cache."""

import hashlib
import json
import sqlite3
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import faiss
import numpy as np

from config import STORAGE, Config

from .ingestion import chunk


@lru_cache(1)
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        str(STORAGE / "minilm"), device="cpu", local_files_only=True
    )


def vectors(texts: list[str]) -> np.ndarray:
    if not texts:
        return np.empty((0, 384), dtype="float32")
    keys = {t: hashlib.sha256(t.encode()).hexdigest() for t in texts}
    found = {}
    with sqlite3.connect(STORAGE / "mini1110.sqlite", timeout=30) as db:
        db.execute("CREATE TABLE IF NOT EXISTS embeddings (k TEXT PRIMARY KEY, v BLOB)")
        for t, k in keys.items():
            row = db.execute("SELECT v FROM embeddings WHERE k=?", (k,)).fetchone()
            if row:
                found[t] = np.frombuffer(row[0], dtype="float32")
        missing = [t for t in keys if t not in found]
        if missing:
            data = encoder().encode(
                missing,
                batch_size=32,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            db.executemany(
                "INSERT OR IGNORE INTO embeddings VALUES(?,?)",
                [(keys[t], v.tobytes()) for t, v in zip(missing, data)],
            )
            found.update(zip(missing, data))
    db.close()
    return np.stack([found[t] for t in texts]).astype("float32")


class Index:
    def __init__(self, docs: list[dict], cfg: Config):
        self.docs = docs
        self.chunks = chunk(docs, cfg)
        t = perf_counter()
        data = vectors([c["title"] + " " + c["text"] for c in self.chunks])
        self.faiss = faiss.IndexFlatIP(data.shape[1])
        self.faiss.add(data)
        self.vector_s = perf_counter() - t
        self.graph = None
        self.graph_s = 0.0
        self.params = (cfg.chunk, cfg.overlap)

    def search(self, q: np.ndarray, k: int) -> list[dict]:
        sims, ids = self.faiss.search(q, min(k, self.faiss.ntotal))
        return [
            dict(self.chunks[i], similarity=float(v)) for i, v in zip(ids[0], sims[0])
        ]

    def connect(self):
        from .graph import build

        t = perf_counter()
        self.graph = build(self.chunks)
        self.entities = vectors([d["label"] for _, d in self.graph.nodes(data=True)])
        self.graph_s = perf_counter() - t
        return self

    def save(self, folder: Path):
        from .graph import export

        folder.mkdir(parents=True, exist_ok=True)
        faiss.serialize_index(self.faiss).tofile(folder / "index.faiss")
        np.save(folder / "entities.npy", self.entities)
        (folder / "graph.json").write_text(export(self.graph), encoding="utf8")
        (folder / "meta.json").write_text(
            json.dumps(
                {
                    k: v
                    for k, v in vars(self).items()
                    if k not in {"graph", "faiss", "entities"}
                }
            ),
            encoding="utf8",
        )

    @classmethod
    def load(cls, folder: Path):
        import networkx as nx

        from .graph import validate

        obj = cls.__new__(cls)
        vars(obj).update(json.loads((folder / "meta.json").read_text(encoding="utf8")))
        obj.faiss = faiss.deserialize_index(
            np.fromfile(folder / "index.faiss", dtype="uint8")
        )
        obj.entities = np.load(folder / "entities.npy", allow_pickle=False)
        obj.graph = nx.node_link_graph(
            json.loads((folder / "graph.json").read_text(encoding="utf8")),
            edges="edges",
        )
        validate(obj.graph, obj.chunks)
        if len(obj.chunks) != obj.faiss.ntotal or len(obj.entities) != len(obj.graph):
            raise ValueError("Corrupt index. Rebuild it.")
        return obj
