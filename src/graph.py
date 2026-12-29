"""Conservative directed candidate triples. Co-mentions are navigation aids only."""

import json
import re

import networkx as nx

from .ingestion import clean, nlp


def norm(name: str) -> str:
    return (
        re.sub(r"^(?:the|a|an)\s+", "", clean(name).casefold())
        .strip(' "“”.,')
        .removesuffix("'s")
        .removesuffix("’s")
    )


def mentions(doc) -> dict:
    spans = {}
    for s in list(doc.ents) + list(doc.noun_chunks):
        if s.root.pos_ in ("PRON", "DET") or len(s) > 9 or len(norm(s.text)) < 2:
            continue
        if s.label_ == "NP" and s.root.pos_ not in ("PROPN", "NOUN"):
            continue
        spans.setdefault(s.root.i, (s.text, s.label_ or "NP"))
    return spans


def triples(doc, spans):
    """Use simple anchored patterns, then dependencies for direct arguments."""
    patterns = [
        (r"(?:was|is) born in", "born_in"),
        (
            r"(?:is|was) (?:located |situated |a (?:city|town|village|country|state) )?in",
            "located_in",
        ),
        (r"is the capital of", "capital_of"),
        (r"founded", "founded"),
        (r"was directed by", "directed_by"),
    ]
    if not re.search(
        r"\b(?:not|never|no|may|might|could|would|possibly|if)\b|\?", doc.text, re.I
    ):
        for pat, rel in patterns:
            m = re.fullmatch(
                r"((?:[\w’\'-]+ ){0,6}[\w’\'-]+) "
                + pat
                + r" ((?:[\w’\'-]+ ){0,6}[\w’\'-]+)[.!]?",
                clean(doc.text),
                re.I,
            )
            if (
                m
                and all(x[0].isupper() or x.startswith("the ") for x in m.groups())
                and not re.search(
                    r"\b(and|or|during|from|on|in|with|by|at|since)\b", m[2], re.I
                )
            ):
                yield m[1], rel, m[2], "pattern", 0.95
                return
        for verb in doc:
            if verb.pos_ not in ("VERB", "AUX") or verb.dep_ != "ROOT":
                continue
            subjects = [
                c
                for c in verb.children
                if c.dep_ in ("nsubj", "nsubjpass") and c.i in spans
            ]
            objects = [
                (c, "")
                for c in verb.children
                if c.dep_ in ("dobj", "attr") and c.i in spans
            ]
            objects.extend(
                (o, "_" + p.lower_)
                for p in verb.children
                if p.dep_ in ("prep", "agent")
                for o in p.children
                if o.dep_ == "pobj" and o.i in spans
            )
            for s in subjects:
                for o, suffix in objects:
                    pred = (
                        "was_" + verb.lower_
                        if s.dep_ == "nsubjpass"
                        else verb.lemma_.lower()
                    ) + suffix
                    yield spans[s.i][0], pred, spans[o.i][0], "dependency", 0.65


def build(chunks: list) -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    rows = [(c, s) for c in chunks for s in c["sentences"]]
    for (c, s), doc in zip(
        rows, nlp().pipe((clean(s["text"]) for c, s in rows), batch_size=24)
    ):
        spans = mentions(doc)

        def node(name, kind="TERM"):
            key = norm(name)
            if key not in g:
                g.add_node(key, label=clean(name), kind=kind, chunks=[], documents=[])
            for field, item in [("chunks", c["id"]), ("documents", c["doc"])]:
                if item not in g.nodes[key][field]:
                    g.nodes[key][field].append(item)
            return key

        names = [node(*v) for v in spans.values()]

        def link(u, p, v, method, quality):
            if not u or not v or u == v:
                return
            key = f"{c['id']}:{s['sid']}:{p}"
            g.add_edge(
                u,
                v,
                key=key,
                subject=u,
                predicate=p,
                object=v,
                chunk=c["id"],
                doc=c["doc"],
                title=c["title"],
                sid=s["sid"],
                sentence=s["text"],
                method=method,
                quality=quality,
            )

        pairs = set()
        for a, p, b, method, w in triples(doc, spans):
            u, v = node(a), node(b)
            link(u, p, v, method, w)
            pairs.add(frozenset([u, v]))
        # A star instead of a clique bounds expansion in list-heavy prose.
        named = list(
            dict.fromkeys(
                x
                for x in names
                if g.nodes[x]["kind"] != "NP" or g.nodes[x]["label"][0].isupper()
            )
        )
        for v in named[1:6]:
            if frozenset([named[0], v]) not in pairs:
                link(named[0], "co_occurs_with", v, "co-mention", 0.15)
    validate(g, chunks)
    return g


def validate(g: nx.MultiDiGraph, chunks: list):
    refs = {
        (c["id"], c["doc"], s["sid"]): s["text"] for c in chunks for s in c["sentences"]
    }
    for u, v, d in g.edges(data=True):
        if (u, v) != (d["subject"], d["object"]) or refs.get(
            (d["chunk"], d["doc"], d["sid"])
        ) != d["sentence"]:
            raise ValueError("Invalid edge provenance")


def stats(g):
    return dict(
        nodes=len(g),
        edges=g.number_of_edges(),
        unique_entities=len(g),
        relations=len(set(nx.get_edge_attributes(g, "predicate").values())),
        density=nx.density(g),
        components=nx.number_weakly_connected_components(g),
        mean_degree=2 * g.number_of_edges() / max(1, len(g)),
    )


def export(g) -> str:
    return json.dumps(nx.node_link_data(g, edges="edges"), ensure_ascii=False, indent=2)
