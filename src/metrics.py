"""Answer and evidence metrics. Labels enter only after retrieval."""

import re
import string
from collections import Counter


def normalize(s: str) -> str:
    s = s.lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", s).split())


def answers(pred: str, truth: str) -> dict:
    a, b = normalize(pred), normalize(truth)
    em = int(a == b)
    common = sum((Counter(a.split()) & Counter(b.split())).values())
    if a in ("yes", "no", "noanswer") or b in ("yes", "no", "noanswer"):
        f1 = float(em)
    else:
        f1 = 2 * common / max(1, len(a.split()) + len(b.split()))
    return dict(em=em, f1=f1, accuracy=int(f1 >= 0.8))


def evidence(chunks: list, facts: dict, k: int) -> dict:
    target = set(zip(facts["title"], facts["sent_id"], strict=True))
    docs = {t for t, _ in target}
    sets = [{(c["title"], s["sid"]) for s in c["sentences"]} for c in chunks[:k]]
    retrieved = set().union(*sets)
    hits = retrieved & target
    ranks = [i for i, s in enumerate(sets, 1) if s & target]
    return dict(
        precision_k=len(ranks) / k,
        recall_k=len(hits) / max(1, len(target)),
        fact_f1=2 * len(hits) / max(1, len(target) + len(retrieved)),
        mrr=1 / ranks[0] if ranks else 0,
        doc_recall=len(docs & {t for t, _ in retrieved}) / max(1, len(docs)),
        coverage=int(bool(target) and target <= retrieved),
    )
