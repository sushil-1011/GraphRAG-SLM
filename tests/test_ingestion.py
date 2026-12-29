import io

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from config import Config
from src.ingestion import candidates, cases, chunk, clean, document, load_file


@pytest.mark.parametrize(
    "name,data",
    [
        ("x.exe", b"Hello"),
        ("x.txt", b"  "),
        ("x.md", b""),
        ("x.json", b'["invalid"]'),
        ("x.json", b"{}"),
    ],
)
def test_invalid(name, data):
    with pytest.raises(ValueError):
        load_file(name, data)


def test_pdf_page():
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    page = writer.add_blank_page(200, 200)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 50 Td (Ulm is in Germany.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    buf = io.BytesIO()
    writer.write(buf)
    d = load_file("city.pdf", buf.getvalue())[0]
    assert d["page"] == 2 and "Germany" in d["sentences"][0]


def test_json():
    rows = load_file(
        "a.json",
        b'[{"title":"a","sentences":["One.","Two."]},{"title":"b","text":"Third."}]',
    )
    assert len(rows) == 2 and rows[0]["sentences"][1] == "Two."
    assert clean(" x\n  1972 . ") == "x 1972 ."


def test_overlap_and_dedup():
    d = document("a", ["Red bird.", "Blue bird.", "Green bird."], "file")
    chunks = chunk([d, d], Config(chunk=6, overlap=3))
    assert [[s["sid"] for s in c["sentences"]] for c in chunks] == [[0, 1], [1, 2]]


def test_disjoint_stream():
    a, b = list(cases(4, "pilot")), list(cases(4, "heldout"))
    assert not {r["id"] for r in a} & {r["id"] for r in b}
    assert a[0] == next(cases(1, "pilot"))
    for row in a + b:
        docs = candidates(row["context"])
        assert len(docs) == len(row["context"]["title"])
        assert all("answer" not in d and "supporting_facts" not in d for d in docs)


def test_large_batch():
    docs = [document(str(i), [f"Entry {i}"], "batch") for i in range(1500)]
    assert len(chunk(docs, Config())) == 1500
