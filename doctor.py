"""Exercise installed components locally without issuing a generation request."""

import sys

from config import Config
from src.index import Index
from src.ingestion import cases, demo
from src.ollama import status
from src.retrieval import retrieve


def main():
    if sys.version_info[:2] != (3, 11):
        raise RuntimeError("Use Python 3.11 x64.")
    cfg = Config()
    model = status(cfg)
    if not model["available"]:
        raise RuntimeError("Run ollama pull " + cfg.model)
    if not all(
        word in model["name"].casefold() for word in ["qwen2.5", "1.5b", "instruct"]
    ):
        raise RuntimeError(
            "Unexpected model metadata. Inspect ollama show qwen2.5:1.5b. " + str(model)
        )
    print("Ollama", model)
    row = next(cases(1, "pilot"))
    print("HotpotQA", row["id"], len(row["context"]["title"]), "documents")
    idx = Index(demo(), cfg).connect()
    data = retrieve(
        idx, "In which country is the birthplace of Albert Einstein located?", True, cfg
    )
    if not data["chunks"] or not any(len(p) >= 2 for p in data["paths"]):
        raise RuntimeError("Multi-hop retrieval check failed.")
    print(
        "OK",
        idx.faiss.d,
        "dimensions,",
        len(idx.graph),
        "nodes,",
        len(data["paths"]),
        "paths",
    )


if __name__ == "__main__":
    main()
