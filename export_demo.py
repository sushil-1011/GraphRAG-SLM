"""Build the offline viewer from the real demo corpus, without calling Ollama."""

from config import ROOT, Config
from src.index import Index
from src.ingestion import demo
from src.retrieval import retrieve
from src.visual import view


def main():
    cfg = Config()
    idx = Index(demo(), cfg).connect()
    question = "In which country is the birthplace of Albert Einstein located?"
    evidence = retrieve(idx, question, True, cfg)
    paths = [p for p in evidence["paths"] if len(p) > 1]
    html = view(idx.graph, paths=paths)
    header = (
        """<title>GraphRAG-SLM · Evidence explorer</title><style>
    body{max-width:1100px;padding:4vw;margin:auto;background:#fff}h1{color:#162849;font-size:27px;line-height:1.3}strong{color:#4557bc}
    #notes{max-height:265px}</style><strong>GraphRAG-SLM &nbsp; / &nbsp; Demo collection</strong>
    <h1>"""
        + question
        + """</h1><p>Select a node or arrow to read its source sentences. Orange arrows show retrieved multi-hop paths. Inspect the text to decide which path answers the question.</p>"""
    )
    html = html.replace('<div id="map">', header + '<div id="map">')
    (ROOT / "docs/explorer.html").write_text(html, encoding="utf8")
    print(len(paths), "multi-hop paths")


if __name__ == "__main__":
    main()
