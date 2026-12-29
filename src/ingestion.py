"""Page-local chunks. Sentence indices refer to original document or Hotpot context."""

from __future__ import annotations

import hashlib
import io
import json
import re
from functools import lru_cache
from pathlib import Path

from config import PARQUET, ROOT, Config


@lru_cache(1)
def nlp():
    import spacy

    return spacy.load("en_core_web_sm")


def clean(text: str) -> str:
    return " ".join(text.split())


def document(
    title: str, sentences: list[str], file: str, page: int | None = None, uid: str = ""
) -> dict:
    if (
        not isinstance(title, str)
        or not title.strip()
        or not all(isinstance(s, str) for s in sentences)
    ):
        raise ValueError("Expected a title and text sentences.")
    doc = (
        uid
        or hashlib.sha256((file + "|" + title + str(sentences)).encode()).hexdigest()[
            :16
        ]
    )
    return dict(doc=doc, title=title, file=file, page=page, sentences=sentences)


def load_file(name: str, raw: bytes) -> list[dict]:
    name = Path(name).name
    ext = Path(name).suffix.lower()
    if len(raw) > 20 * 1024**2 or not raw:
        raise ValueError("Provide a nonempty file up to 20 MB.")
    title = Path(name).stem
    uid = hashlib.sha256(raw).hexdigest()[:16]
    rows = []

    def add(label, text, page=None, key=uid):
        if not isinstance(text, str) or len(text) > 500000:
            raise ValueError(
                "Text must be a string of up to 500,000 characters per page or record."
            )
        if not clean(text):
            return
        parsed = nlp()(text, disable=["tagger", "attribute_ruler", "lemmatizer", "ner"])
        sentences = [s.text.strip() for s in parsed.sents if clean(s.text)]
        rows.append(document(label, sentences, name, page, key))

    if ext == ".pdf":
        from pypdf import PdfReader

        pdf = PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted or len(pdf.pages) > 300:
            raise ValueError("Use an unencrypted PDF with at most 300 pages.")
        for i, p in enumerate(pdf.pages, 1):
            add(title, p.extract_text() or "", i)
    elif ext == ".json":
        data = json.loads(raw.decode("utf-8-sig"))
        for i, obj in enumerate(data if isinstance(data, list) else [data]):
            if not isinstance(obj, dict):
                raise ValueError("JSON requires objects with title and text.")
            if "sentences" in obj and isinstance(obj["sentences"], list):
                rows.append(
                    document(
                        obj.get("title", title),
                        obj["sentences"],
                        name,
                        None,
                        uid + str(i),
                    )
                )
            else:
                add(obj.get("title", title), obj.get("text"), key=uid + str(i))
    elif ext in (".txt", ".md", ".markdown"):
        text = raw.decode("utf-8-sig")
        if ext != ".txt":
            header = re.match(r"^# (.+)\n", text)
            if header:
                title = header[1].strip()
                text = text[header.end() :]
            text = re.sub(r"(?m)^#{1,6}\s+", "", text).replace("**", "")
        add(title, text)
    else:
        raise ValueError("Use PDF, TXT, MD or JSON.")
    if not rows or not any(clean(s) for row in rows for s in row["sentences"]):
        raise ValueError("No readable text. Scans require OCR.")
    return rows


def demo() -> list[dict]:
    return [
        d
        for p in sorted((ROOT / "data/sample_documents").glob("*"))
        for d in load_file(p.name, p.read_bytes())
    ]


def chunk(docs: list[dict], cfg: Config) -> list[dict]:
    seen = set()
    chunks = []
    for d in docs:
        sentences = [
            dict(sid=i, text=s) for i, s in enumerate(d["sentences"]) if clean(s)
        ]
        key = clean(" ".join(s["text"] for s in sentences)).casefold()
        if not key or key in seen:
            continue
        seen.add(key)
        start = 0
        sizes = [len(re.findall(r"\w+|[^\s\w]", s["text"])) for s in sentences]
        while start < len(sentences):
            end = start + 1
            size = sizes[start]
            while end < len(sentences) and size + sizes[end] <= cfg.chunk:
                size += sizes[end]
                end += 1
            block = sentences[start:end]
            chunks.append(
                {
                    **d,
                    "sentences": block,
                    "id": f"C{len(chunks) + 1}",
                    "text": clean(" ".join(s["text"] for s in block)),
                }
            )
            if end == len(sentences):
                break
            cursor = end
            remain = cfg.overlap
            while cursor > start + 1 and sizes[cursor - 1] <= remain:
                cursor -= 1
                remain -= sizes[cursor]
            start = cursor
    if not chunks:
        raise ValueError("No indexable sentences.")
    return chunks


def cases(n: int, split: str = "heldout", seed: int = 42):
    """Strided disjoint partitions of a single deterministic streaming shuffle."""
    from datasets import load_dataset

    if not 1 <= n <= 500 or split not in ("pilot", "heldout"):
        raise ValueError("Choose 1–500 pilot or heldout cases.")
    stream = load_dataset(
        "parquet", data_files=str(PARQUET), split="train", streaming=True
    ).shuffle(seed=seed, buffer_size=512)
    for i, row in enumerate(stream.take(2 * n)):
        if i % 2 == (split == "heldout"):
            yield row


def candidates(context: dict) -> list[dict]:
    return [
        document(t, s, "HotpotQA distractor", uid=f"D{i}")
        for i, (t, s) in enumerate(
            zip(context["title"], context["sentences"], strict=True)
        )
    ]
