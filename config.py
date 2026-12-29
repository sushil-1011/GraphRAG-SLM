"""Shared local configuration for the app, tests and CLI."""

import json
import logging
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
STORAGE = ROOT / "storage"
PARQUET = ROOT / "data/hotpotqa/validation.parquet"
RESULTS = ROOT / "results"
SETTINGS = STORAGE / "settings.json"
MODES = ["Standalone SLM", "Vector RAG", "GraphRAG-SLM"]
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s"
)


@dataclass(frozen=True)
class Config:
    endpoint: str = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    model: str = "qwen2.5:1.5b"
    temperature: float = 0.0
    context: int = 2048
    budget: int = 850
    output: int = 112
    timeout: int = 180
    threads: int = 2
    chunk: int = 180
    overlap: int = 24
    k: int = 4
    depth: int = 2
    nodes: int = 64
    paths: int = 5
    threshold: float = 0.74
    semantic: float = 0.45
    entity: float = 0.15
    path: float = 0.22
    quality: float = 0.10
    source: float = 0.04
    length: float = 0.04
    seed: int = 42

    def __post_init__(self):
        u = urlsplit(self.endpoint)
        if (
            u.scheme != "http"
            or u.hostname not in ("localhost", "127.0.0.1", "::1")
            or u.path.strip("/")
            or u.username
            or u.query
            or u.fragment
        ):
            raise ValueError(
                "Use a local HTTP Ollama endpoint, e.g. http://127.0.0.1:11434"
            )
        if not self.model.strip() or not (
            1 <= self.depth <= 3
            and 0 <= self.overlap < self.chunk
            and 1 <= self.k <= 30
            and self.nodes >= 2
            and self.paths >= 1
            and 0 <= self.threshold <= 1
            and self.timeout > 0
            and 0 <= self.temperature <= 2
            and self.output >= 32
            and 64 <= self.budget <= self.context - self.output - 320
        ):
            raise ValueError(
                "Check limits. Overlap must be smaller than chunk size. Reserve 320 tokens plus output in context."
            )
        if min(self.weights) < 0 or sum(self.weights) <= 0:
            raise ValueError("Select nonnegative weights with a positive sum.")

    @property
    def weights(self):
        return (
            self.semantic,
            self.entity,
            self.path,
            self.quality,
            self.source,
            self.length,
        )

    def save(self):
        STORAGE.mkdir(exist_ok=True)
        SETTINGS.write_text(json.dumps(asdict(self), indent=2), encoding="utf8")

    @classmethod
    def load(cls):
        return (
            cls(**json.loads(SETTINGS.read_text(encoding="utf8")))
            if SETTINGS.exists()
            else cls()
        )
