"""Audit retrieved evidence without assuming that overlap implies entailment."""

import re

from spacy.lang.en.stop_words import STOP_WORDS


def words(s):
    return {
        w
        for w in re.findall(r"\w+", s.lower())
        if w not in STOP_WORDS or w in ("not", "no", "never")
    }


def verify(r: dict, idx) -> dict:
    abstain = bool(
        re.search(
            r"insufficient|cannot (?:be )?(?:answer|determine)|not (?:enough|provided|specified|mentioned)|unknown|don't know",
            r["answer"],
            re.I,
        )
    )
    if idx is None:
        return dict(
            status="Verification unavailable",
            warnings=[],
            abstained=int(abstain),
            claims=[],
        )
    store = {c["id"]: c for c in idx.chunks}
    retrieved = {c["id"]: c for c in r["chunks"]}
    valid = [cid for cid in r["sources"] if cid in store and cid in retrieved]
    invalid = [cid for cid in r["sources"] if cid not in valid]
    warnings = ["Invalid or unretrieved citation " + x for x in invalid]
    for p in r["paths"]:
        for e in p:
            if idx.graph.get_edge_data(e["subject"], e["object"], e["key"]) != {
                k: v for k, v in e.items() if k != "key"
            }:
                warnings.append("Path failed provenance check.")
            if e["predicate"] == "co_occurs_with":
                warnings.append("Co-mentions do not establish a factual relationship.")
    text = " ".join(
        retrieved[cid]["title"] + " " + retrieved[cid]["text"] for cid in valid
    )
    relevant = bool(words(r["question"]) & words(text))
    if not relevant and not abstain:
        warnings.append("No substantive question terms in cited evidence.")
    if not valid and not abstain:
        warnings.append("No valid citations.")
    claims = []
    for claim in (
        []
        if abstain
        else [r["answer"]] + re.split(r"[.!?;]\s+|\s+(?:and|but)\s+", r["explanation"])
    ):
        terms = words(re.sub(r"\bC\d+\b", "", claim))
        if not terms and claim != r["answer"]:
            continue
        missing = terms - words(text)
        ok = (
            bool(terms)
            and not missing
            and relevant
            and claim.lower().strip(" .") not in ("yes", "no")
        )
        claims.append(dict(text=claim, matched=ok, missing=sorted(missing)))
    if any(not c["matched"] for c in claims):
        warnings.append(
            "One or more claims need review. Word overlap cannot verify inference, negation or comparisons."
        )
    if abstain or not retrieved:
        status = "Insufficient evidence"
    elif not valid:
        status = "Verification unavailable"
    elif warnings:
        status = "Partially supported"
    else:
        status = "Supported by retrieved evidence"
    return dict(
        status=status,
        warnings=list(dict.fromkeys(warnings)),
        claims=claims,
        abstained=int(abstain),
        citation_validity=len(valid) / len(r["sources"]) if r["sources"] else None,
        relevance=int(relevant) if valid else None,
        grounded=int(status.startswith("Supported")),
        unsupported=sum(not c["matched"] for c in claims) / len(claims)
        if claims
        else None,
    )


def answer_paths(r: dict) -> list[list[dict]]:
    """Expose candidate evidence separately from model-generated citations."""
    from .graph import norm

    answer = norm(r["answer"])
    return [
        path
        for path in r["paths"]
        if path
        and answer in {path[-1]["subject"], path[-1]["object"]}
        and all(edge["predicate"] != "co_occurs_with" for edge in path)
    ]
