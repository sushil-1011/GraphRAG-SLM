import numpy as np
import pytest

from config import Config
from src.graph import build, norm, stats, validate
from src.index import Index, vectors
from src.ingestion import chunk, document
from src.visual import view


def test_mini(index):
    v = vectors(["Albert Einstein", "Ulm"])
    assert v.shape == (2, 384)
    assert np.allclose(np.linalg.norm(v, axis=1), 1)
    assert index.search(v[:1], 1)[0]["id"] == "C1"


def test_round_trip(index, tmp_path):
    index.save(tmp_path)
    other = Index.load(tmp_path)
    assert stats(index.graph) == stats(other.graph)
    assert list(index.graph.edges(data=True)) == list(other.graph.edges(data=True))
    assert other.faiss.ntotal == 5
    assert "born_in" in view(other.graph)


def test_evidence(index):
    g = index.graph
    assert g.has_edge("albert einstein", "ulm") and g.has_edge("ulm", "germany")
    assert g.nodes["ulm"]["chunks"] == ["C1", "C2"]
    assert g.nodes["germany"]["documents"]
    bad = g.copy()
    next(iter(bad.edges(data=True)))[2]["sentence"] = "altered"
    with pytest.raises(ValueError):
        validate(bad, index.chunks)


def test_merging():
    assert norm("The Lantern Archive") == norm("lantern ARCHIVE")
    assert norm("Washington (state)") != norm("Washington, D.C.")
    assert norm("John Smith") != norm("Jane Smith")


def test_negation():
    g = build(
        chunk([document("x", ["Paris is not located in Germany."], "x")], Config())
    )
    assert all(e["predicate"] == "co_occurs_with" for *_, e in g.edges(data=True))
