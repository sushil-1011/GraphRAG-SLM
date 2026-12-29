import networkx as nx
import pytest

from config import Config
from src.retrieval import bfs, pack, retrieve, tokens


@pytest.mark.parametrize(
    "depth,destination", [(1, "ulm"), (2, "germany"), (3, "europe")]
)
def test_depth(index, depth, destination):
    paths = bfs(index.graph, ["albert einstein"], Config(depth=depth), {})
    assert max(map(len, paths)) == depth
    assert any(p[-1]["object"] == destination for p in paths)


def test_reverse(index):
    paths = bfs(index.graph, ["europe"], Config(), {})
    assert paths[0][0]["subject"] == "germany"
    assert paths[0][0]["object"] == "europe"


def test_cycles_and_disconnection():
    g = nx.MultiDiGraph()
    for a, b in [("a", "b"), ("b", "c"), ("c", "a")]:
        g.add_edge(a, b, subject=a, object=b, chunk="C1", quality=0.5)
    g.add_node("d")
    assert bfs(g, ["d"], Config(), {}) == []
    assert max(map(len, bfs(g, ["a"], Config(depth=3), {}))) == 2
    assert len(bfs(g, ["a"], Config(nodes=2), {})) == 1


def test_no_entity(index):
    r = retrieve(
        index, "What is the orbital period of Neptune?", True, Config(threshold=0.99)
    )
    assert r["fallback"] and r["chunks"] and not r["paths"]


def test_rank(index):
    cfg = Config()
    r = retrieve(index, "Where was ALBERT EINSTEIN born?", True, cfg)
    assert "albert einstein" in r["query"]["seeds"]
    assert [c["score"] for c in r["chunks"]] == sorted(
        [c["score"] for c in r["chunks"]], reverse=True
    )
    assert tokens(r["context"]) <= cfg.budget
    assert any(len(p) == 2 for p in r["paths"])
    for p in r["paths"]:
        for e in p:
            assert any(
                c["id"] == e["chunk"] and e["sentence"] in c["text"]
                for c in r["chunks"]
            )


def test_vector_independence(index):
    r = retrieve(index, "Where is Ulm?", False, Config())
    assert (
        not r["paths"] and not r["query"] and all("score" not in c for c in r["chunks"])
    )
    assert tokens(pack(r["chunks"], [], 80)[2]) <= 80


def test_reject_bad_configuration():
    for kwargs in [
        dict(endpoint="https://example.org"),
        dict(depth=4),
        dict(chunk=10, overlap=10),
    ]:
        with pytest.raises(ValueError):
            Config(**kwargs)
