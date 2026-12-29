"""Opt-in full inference, no generated answer fixtures."""

import os

import pytest

from config import MODES, Config
from src.ollama import status
from src.pipeline import ask


@pytest.mark.skipif(
    os.getenv("LIVE_OLLAMA") != "1", reason="Requires installed Qwen and live Ollama"
)
def test_all_modes(index):
    cfg = Config()
    assert "instruct" in status(cfg)["name"].lower()
    question = "In which country is the birthplace of Albert Einstein located?"
    a, b, c = [ask(question, m, index, cfg) for m in MODES]
    assert not a["chunks"] and not a["paths"]
    assert b["chunks"] and not b["paths"]
    assert c["paths"] and c["sources"] and c["citation_validity"] == 1
    for r in (a, b, c):
        assert r["answer"] and r["output_tokens"] > 0
        print(r["mode"], r["answer"], r["sources"], r["status"])
    extra = ask("What is the orbital period of Neptune?", MODES[2], index, cfg)
    print("Missing evidence", extra["answer"], extra["status"])
    assert extra["fallback"] and extra["abstained"]
