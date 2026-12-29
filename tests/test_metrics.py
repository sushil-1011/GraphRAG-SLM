import pytest

from config import Config
from src.metrics import answers, evidence
from src.ollama import status
from src.verify import verify


def test_answer():
    assert answers("The Taj Mahal!", "taj mahal")["em"] == 1
    assert answers("yes indeed", "yes")["f1"] == 0
    assert answers("New York City", "New York")["f1"] == 0.8


def test_retrieval():
    facts = {"title": ["A", "B"], "sent_id": [1, 0]}
    chunks = [
        dict(title=t, sentences=[dict(sid=i)])
        for t, i in [("A", 0), ("A", 1), ("B", 0)]
    ]
    m = evidence(chunks, facts, 2)
    assert m["recall_k"] == m["precision_k"] == m["mrr"] == 0.5
    assert m["coverage"] == 0 and evidence(chunks, facts, 3)["coverage"] == 1


def test_audit(index):
    r = dict(
        question="Where was Einstein born?",
        answer="Ulm",
        explanation="Einstein was born in Ulm.",
        chunks=index.chunks[:1],
        paths=[],
        sources=["C1"],
    )
    assert verify(r, index)["grounded"] == 1
    r["sources"] += ["C3", "C99"]
    v = verify(r, index)
    assert v["citation_validity"] == 1 / 3 and v["status"] == "Partially supported"
    r["answer"] = "Insufficient evidence"
    assert verify(r, index)["status"] == "Insufficient evidence"
    assert verify(r, None)["status"] == "Verification unavailable"


def test_offline_service():
    with pytest.raises(RuntimeError, match="Ollama"):
        status(Config(endpoint="http://127.0.0.1:1"))


def test_linked_evidence_is_not_a_model_citation(index):
    from src.retrieval import retrieve
    from src.verify import answer_paths

    response = retrieve(index, "Where was Albert Einstein born?", True, Config())
    response.update(answer="Germany", sources=[])
    assert [e["chunk"] for e in answer_paths(response)[0]] == ["C1", "C2"]
    assert response["sources"] == []
