"""GraphRAG-SLM desktop research workspace. Keep generation in src.pipeline."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import base64
import json
import logging
import shutil
import uuid
from dataclasses import asdict, replace
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
LOGO = (ASSETS / "icons/logo.svg").read_text(encoding="utf-8")
st.set_page_config(
    page_title="GraphRAG-SLM",
    page_icon=LOGO,
    layout="wide",
    initial_sidebar_state="auto",
)

import pandas as pd
import psutil

from config import MODES, PARQUET, RESULTS, STORAGE, Config
from src.graph import export, stats
from src.index import Index, encoder
from src.ingestion import candidates, cases, demo, load_file, nlp
from src.ollama import status
from src.pipeline import ask
from src.verify import answer_paths
from src.visual import palette, view

logger = logging.getLogger(__name__)
S = st.session_state
ACTIVE = STORAGE / "active.json"
NAV = [
    "Dashboard",
    "Document Management",
    "Question Answering",
    "Knowledge Graph",
    "System Comparison",
    "Performance Evaluation",
    "Settings",
]
ICONS = [
    "dashboard",
    "documents",
    "question_answering",
    "knowledge_graph",
    "comparison",
    "evaluation",
    "settings",
]
SYSTEM_COLORS = ["red", "blue", "green"]


def icon_url(name):
    return "data:image/svg+xml;base64," + base64.b64encode(
        (ASSETS / "icons" / (name + ".svg")).read_bytes()
    ).decode("ascii")


def style():
    css = "\n".join(
        (ASSETS / "css" / (file + ".css")).read_text(encoding="utf8")
        for file in ["main", "typography", "components", "responsive"]
    )
    for name in ICONS:
        css += f".st-key-nav_{name}" + '{--icon:url("' + icon_url(name) + '")}'
    st.html("<style>" + css + "</style>")


style()
EXAMPLES = [
    "In which country is the birthplace of Albert Einstein located?",
    "On which continent is the country containing Albert Einstein’s birthplace?",
    "Who founded the Lantern Archive?",
    "In which country is the archive founded by Mira Chen located?",
    "What is the orbital period of Neptune?",
]


@st.cache_resource
def models():
    return nlp(), encoder()


@st.cache_resource(max_entries=2)
def restore(key):
    return Index.load(STORAGE / key)


@st.cache_data(ttl=4, show_spinner=False)
def health(cfg):
    try:
        return status(replace(cfg, timeout=min(cfg.timeout, 4)))
    except (RuntimeError, TimeoutError, KeyError, TypeError, ValueError, OSError):
        return {}


def flag(message, color="red"):
    st.html(f'<div class="flag {color}" role="status">{escape(str(message))}</div>')


def activate(docs, name, cfg):
    # Index and graph construction are blocking operations with no percentage API.
    with st.spinner("Preparing the local language models…"):
        models()
    with st.spinner("Vector Index · Embedding chunks and indexing vectors…"):
        index = Index(docs, cfg)
    with st.spinner(
        "Graph Construction · Extracting relationships and linking evidence…"
    ):
        index.connect()
    key = "index-" + uuid.uuid4().hex
    index.save(STORAGE / key)
    tmp = STORAGE / (key + ".json")
    tmp.write_text(json.dumps({"key": key, "name": name}), encoding="utf8")
    tmp.replace(ACTIVE)
    for k in ["latest", "history", "comparison", "single"]:
        S.pop(k, None)
    S.notice = "Collection ready. Vector index and graph saved."
    st.rerun()


def header(title, subtitle):
    st.html(
        f'<div class="page-head"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>'
    )


def metrics(index):
    values = (
        [
            len({d["doc"] for d in index.docs}),
            len(index.chunks),
            len(index.graph),
            index.graph.number_of_edges(),
        ]
        if index is not None
        else [0] * 4
    )
    cards = "".join(
        f'<div class="stat {tint}"><span>{label}</span><strong>{n:,}</strong></div>'
        for n, tint, label in zip(
            values,
            ["blue", "yellow", "green", "red"],
            ["Documents", "Text Chunks", "Graph Nodes", "Graph Edges"],
        )
    )
    st.html('<div class="stats-grid">' + cards + "</div>")


def go(index):
    S.page = index


def indicator(label, ok):
    return f'<span class="{"green" if ok else "red"}"><i class="dot"></i>{label}</span>'


@st.fragment(run_every=10)
def masthead(cfg):
    ok = health(cfg).get("available", False)
    live = indicator("System Online" if ok else "System Offline", ok)
    st.html(f"""<div class="masthead" role="banner"><div class="brand"><img src="{icon_url("logo")}" alt="">
      <div><strong>GraphRAG-SLM</strong><small>Knowledge-Graph-Enhanced Small Language Model</small></div></div>
      <div class="service">{live}<small>Local Research Environment</small></div></div>""")


@st.fragment(run_every=10)
def environment(cfg):
    connected = bool(health(cfg))
    model = "Qwen2.5 — 1.5B" if cfg.model == "qwen2.5:1.5b" else escape(cfg.model)
    state = indicator(
        "Ollama Connected" if connected else "Ollama Disconnected", connected
    )
    st.html(f"""<div class="environment"><h4>Local Environment</h4><small>Language Model</small>
    <div>{model}</div><div class="connection">{state}</div></div>""")


def navigation(cfg):
    st.html('<div class="workspace">RESEARCH WORKSPACE</div>')
    for i, (label, icon) in enumerate(zip(NAV, ICONS)):
        st.button(
            label,
            key="nav_" + icon,
            type="primary" if S.page == i else "secondary",
            on_click=go,
            args=(i,),
            use_container_width=True,
        )
    environment(cfg)
    st.html('<div class="version">GraphRAG-SLM &nbsp;|&nbsp; v1.0</div>')


def legend():
    st.html(
        '<div class="legend">'
        + "".join(
            f'<span><i class="dot {color}"></i>{name}</span>'
            for name, color in [
                ("Person", "yellow"),
                ("Place", "blue"),
                ("Organization", "green"),
                ("Other", "red"),
            ]
        )
        + "</div>"
    )


def reading(label, value, color):
    if value is None:
        amount = "Not built"
        bar = ""
    else:
        amount = f"{value:.0f}%"
        bar = f'<div style="width:{value}%"></div>'
    return f'<div class="reading {color}"><span>{label}</span><strong>{amount}</strong></div><div class="track {color}">{bar}</div>'


@st.fragment(run_every=5)
def system_panel(cfg, index):
    service = health(cfg)
    connected = bool(service)
    ready = service.get("available", False)
    cpu = psutil.cpu_percent(interval=0.10)
    mem = psutil.virtual_memory().percent
    vector = (
        100 * index.faiss.ntotal / len(index.chunks) if index and index.chunks else None
    )
    graph = (
        100
        if index and index.graph is not None and len(index.graph) == len(index.entities)
        else None
    )
    bars = (
        reading("CPU Utilization", cpu, "blue")
        + reading("Memory Usage", mem, "yellow")
        + reading("Vector Index", vector, "green" if vector == 100 else "yellow")
        + reading("Graph Construction", graph, "green" if graph == 100 else "yellow")
    )
    online = indicator("Connected" if connected else "Disconnected", connected)
    model = indicator("Ready" if ready else "Unavailable", ready)
    st.html(f"""<div class="readouts">{bars}<div class="status-footer">
      <div class="health-line"><span>Ollama Service</span>{online}</div>
      <div class="health-line"><span>Model Status</span>{model}</div></div></div>""")


def experiments():
    return sorted(
        [d for d in RESULTS.glob("*") if (d / "summary.csv").is_file()], reverse=True
    )


def dashboard():
    header(
        "Research Dashboard",
        "System overview, knowledge representation and performance.",
    )
    metrics(idx)
    with st.container(key="dashColumns"):
        left, right = st.columns([3, 2])
        with left, st.container(key="graphPanel", gap="small"):
            a, b = st.columns([2, 1], vertical_alignment="center")
            a.html("<h2>Knowledge Graph</h2>")
            b.button("Explore Graph", key="explore", on_click=go, args=(3,))
            if idx and len(idx.graph):
                st.components.v1.html(
                    view(idx.graph, preview=True), height=268, scrolling=False
                )
            else:
                st.html(
                    '<div class="muted" style="min-height:268px">Build a document collection to view its entities.</div>'
                )
            legend()
        with right, st.container(key="systemPanel"):
            a, b = st.columns([2, 1], vertical_alignment="center")
            a.html("<h2>System Status</h2>")
            b.button("Refresh", key="refresh", on_click=health.clear)
            system_panel(cfg, idx)
    with st.container(key="evaluationPanel"):
        a, b = st.columns([3, 1], vertical_alignment="center")
        a.html(
            '<h2>Performance Evaluation</h2><p class="panel-copy">Compare Standalone SLM, Vector RAG and GraphRAG-SLM.</p>'
        )
        b.button(
            "Run Evaluation",
            type="primary",
            key="runEvaluation",
            on_click=go,
            args=(5,),
        )
        folders = experiments()
        if folders:
            try:
                path = folders[0]
                run = json.loads((path / "run.json").read_text(encoding="utf8"))
                results = pd.read_csv(path / "summary.csv")
                count = int(run["n"])
                sample = f"{count} question" + ("" if count == 1 else "s")
                summary = (
                    f"<span>Latest answer F1 · {escape(run['split'])} · {sample}</span>"
                )
                for i, m in enumerate(MODES):
                    row = results.loc[results["mode"] == m]
                    if "f1" in row and not row.empty and pd.notna(row.f1.iloc[0]):
                        summary += f'<span><strong class="{SYSTEM_COLORS[i]}">{m}</strong> &nbsp;{row.f1.iloc[0]:.3f}</span>'
                st.html(f'<div class="summary-line">{summary}</div>')
            except (ValueError, OSError, KeyError, TypeError):
                flag("Latest experiment summary could not be read.")
    with st.expander("Collection and system architecture"):
        st.text(
            "Active collection · " + (active.get("name", "None") if idx else "None")
        )
        st.text(
            "Demo documents · Local PDF, TXT, Markdown and JSON · HotpotQA "
            + ("validation available" if PARQUET.exists() else "requires prepare.py")
        )
        st.text(
            "Sentence chunks → MiniLM + FAISS / spaCy + NetworkX → Cosine retrieval + BFS → Qwen via Ollama → Citation and claim checks"
        )
        service = health(cfg)
        vm = psutil.virtual_memory()
        st.caption(f"RAM · {vm.used / 2**30:.1f} of {vm.total / 2**30:.1f} GiB")
        if idx:
            st.caption(f"Index {idx.vector_s:.2f} s · Graph {idx.graph_s:.2f} s")
        st.caption(
            (service.get("name") or cfg.model)
            + " · "
            + service.get("quantization", "Unavailable")
        )
        if not service:
            st.text("Start Ollama and refresh.")
        elif not service.get("available"):
            st.text("ollama pull " + cfg.model)
        a, b = st.columns(2)
        a.button("Ask a question", on_click=go, args=(2,))
        b.button("Manage documents", on_click=go, args=(1,))


def table(frame, label="Data"):
    """Serif HTML table with keyboard scrolling, escaped values and native data tools."""
    html = frame.fillna("—").to_html(index=False, escape=True, border=0, justify="left")
    st.html(
        f'<div class="table-scroll" tabindex="0" role="region" aria-label="{escape(label)}">{html}</div>'
    )


def records(frame, label):
    if frame.empty:
        st.caption("No records to display.")
        return
    table(frame.head(50), label)
    if len(frame) > 50:
        st.caption(f"Showing 50 of {len(frame):,} rows.")
    with st.expander("Search, sort or download all rows"):
        st.dataframe(frame, hide_index=True, use_container_width=True)


def details(value):
    st.html(
        "<pre>" + escape(json.dumps(value, indent=2, ensure_ascii=False)) + "</pre>"
    )


def documents():
    header(
        NAV[1],
        "Build a local vector index and a graph from a single collection. New builds replace the active collection.",
    )

    choice = st.segmented_control(
        "Input", ["Demo", "Upload", "HotpotQA"], default="Demo"
    )
    docs = []
    name = choice
    if choice == "Demo":
        docs = demo()
        name = "Connected facts · demo"
    elif choice == "Upload":
        files = st.file_uploader(
            "Select one or more files",
            type=["pdf", "txt", "md", "markdown", "json"],
            accept_multiple_files=True,
        )
        st.caption(
            "JSON accepts a title and text or sentences, as one object or an array. Scans need OCR first."
        )
        for f in files:
            docs.extend(load_file(f.name, f.getvalue()))
        name = "Local uploads"
    elif choice == "HotpotQA":
        position = st.number_input("Pilot question number", 1, 500, 1)
        with st.spinner("Loading the HotpotQA pilot question…"):
            # Resolve the lazy tokenizer class before datasets inspects the module.
            # A rapid input switch can otherwise race the first encoder import.
            from transformers import PreTrainedTokenizerBase  # noqa: F401

            row = list(cases(position, "pilot", cfg.seed))[-1]
        docs = candidates(row["context"])
        name = "HotpotQA · " + row["id"]
        st.write(row["question"])
    if docs:
        with st.expander(f"Preview · {len(docs)} records or pages"):
            entry = st.selectbox(
                "Document",
                range(len(docs)),
                format_func=lambda i: docs[i]["title"] + " · " + str(i + 1),
            )
            st.text(" ".join(docs[entry]["sentences"])[:2200])
        if st.button("Build collection", type="primary"):
            S.example = row["question"] if choice == "HotpotQA" else EXAMPLES[0]
            activate(docs, name, cfg)
    if idx:
        st.divider()
        st.subheader(active["name"])
        metrics(idx)
        records(
            pd.DataFrame(
                [
                    {k: c[k] for k in ("id", "title", "file", "page", "text")}
                    for c in idx.chunks
                ]
            ),
            "Document chunks",
        )
        st.caption(
            f"Indexing {idx.vector_s:.2f} s   ·   Graph and node embeddings {idx.graph_s:.2f} s"
        )
        if st.button("Rebuild active index"):
            activate(idx.docs, active["name"], cfg)
        confirm = st.checkbox(
            "Remove all saved collections, embedding cache and session answers"
        )
        if confirm and st.button("Confirm reset"):
            restore.clear()
            for folder in STORAGE.glob("index-*"):
                if folder.is_dir():
                    shutil.rmtree(folder)
            (STORAGE / "mini1110.sqlite").unlink(missing_ok=True)
            ACTIVE.write_text("{}")
            for key in ["history", "latest", "comparison", "example", "single"]:
                S.pop(key, None)
            st.rerun()


def escape_markdown(text):
    import re

    return re.sub(r"([\\`*_{}\[\]()<>#+.!|$~-])", r"\\\1", text)


def display(r):
    if "error" in r:
        flag(r["error"])
        return
    st.subheader("Answer", anchor=False)
    st.markdown("**" + escape_markdown(r["answer"]) + "**")
    st.write(escape_markdown(r["explanation"]))
    st.caption(
        f"{r['latency_s']:.2f} s total  ·  {r['generation_s']:.2f} s generation  ·  {r['context_tokens']} context tokens"
    )
    flag(
        r["status"] + " · heuristic",
        "green"
        if r["status"].startswith("Supported")
        else "red"
        if r["mode"] != MODES[0]
        else "muted",
    )
    for warning in r["warnings"]:
        flag(warning)
    if r["fallback"]:
        flag(
            "No complete graph path fit the evidence. Only document text was supplied."
        )
    if r["mode"] == MODES[0]:
        return
    st.html("<h4>Cited sources</h4>")
    st.text(", ".join(r["sources"]) or "None")
    st.caption(
        f"{len(set(r['sources']) & {c['id'] for c in r['chunks']})} of {len(r['sources'])} citations in supplied text · {len(r['paths'])} paths"
    )
    connected = answer_paths(r)
    if connected:
        st.html("<h4>Path matching the answer</h4>")
        st.caption(
            "Matched by entity name. Check the source sentences independently of the model citations."
        )
        for e in connected[0]:
            st.text(f"{e['chunk']} · {e['sid']}   {e['sentence']}")
    with st.expander("Original evidence · " + str(len(r["chunks"])) + " chunks"):
        for c in r["chunks"]:
            st.text(
                f"{c['id']}  ·  {c['title']}  ·  {c['file']}"
                + (f"  p. {c['page']}" if c["page"] else "")
            )
            for s in c["sentences"]:
                st.text(f"#{s['sid']}  {s['text']}")
    if r["paths"]:
        with st.expander("Retrieved paths · " + str(len(r["paths"])), expanded=True):
            for i, p in enumerate(r["paths"], 1):
                st.caption(f"Path {i}")
                for e in p:
                    st.text(
                        f"{e['subject']} → {e['predicate']} → {e['object']} [{e['chunk']} · {e['sid']}]"
                    )
    with st.expander("Verification details"):
        st.caption("A lexical check can miss contradictions and penalize paraphrases.")
        details(r["claims"])
        if r.get("query"):
            details(r["query"])


def question(compare=False):
    header(
        NAV[4] if compare else NAV[2],
        "Use the same question and generation settings across all three modes."
        if compare
        else "Inspect the answer, cited documents and externally retrieved graph paths.",
    )
    if not idx:
        flag("Load a collection in Documents for retrieval modes.")
    samples = list(dict.fromkeys([S.get("example", EXAMPLES[0])] + EXAMPLES))
    sample = st.selectbox("Example questions", samples, key=f"ex{compare}")
    q = st.text_area("Question", sample, height=90, key=f"q{compare}{sample}")
    if not compare:
        mode = st.segmented_control(
            "System", MODES, default=MODES[2], selection_mode="single"
        )
    if st.button(
        "Compare answers" if compare else "Generate answer",
        type="primary",
    ):
        if not compare and not mode:
            flag("Choose a system first.")
            return
        rows = []
        for m in MODES if compare else [mode]:
            try:
                with st.spinner("Running " + str(m) + "…"):
                    r = ask(q, m, idx, cfg)
                S.setdefault("history", []).insert(0, r)
                S.history = S.history[:30]
                if m == MODES[2]:
                    S.latest = r
            except Exception as exc:
                logger.exception("Generation failed for %s", m)
                r = {"mode": m, "error": str(exc)}
            rows.append(r)
        S["comparison" if compare else "single"] = rows
    rows = S.get("comparison" if compare else "single", [])
    if rows:
        if compare:
            st.caption(
                "Latency and token counts are measured. Support labels are automated estimates."
            )
        with st.container(key="answers"):
            columns = st.columns(len(rows))
        for col, r in zip(columns, rows):
            with col:
                i = MODES.index(r["mode"]) if r["mode"] in MODES else 0
                with st.container(key=f"result_{i}"):
                    st.html(
                        f'<h2 class="{SYSTEM_COLORS[i]}">{escape(str(r["mode"]))}</h2>'
                    )
                    if "question" in r:
                        st.text(r["question"])
                    display(r)
    if not compare and S.get("history"):
        with st.expander("Session history"):
            entry = st.selectbox(
                "Past responses",
                range(len(S.history)),
                format_func=lambda i: (
                    S.history[i]["mode"] + " · " + S.history[i]["question"]
                ),
            )
            display(S.history[entry])


def explorer():
    header(
        NAV[3],
        "Zoom, drag or select an entity. Arrows retain the original direction even when traversal runs backwards.",
    )
    if not idx or not idx.graph:
        flag("Build a collection with named entities first.")
        return
    g = idx.graph
    paths = S.get("latest", {}).get("paths", [])
    metrics(idx)
    a, b, c = st.columns([2, 1, 1])
    center = a.selectbox(
        "Find an entity",
        [None] + sorted(g),
        format_func=lambda n: g.nodes[n]["label"] if n else "Connected entities",
    )
    radius = b.slider("Neighborhood depth", 1, 3, 2)
    only = c.checkbox("Latest paths only", disabled=not paths)
    legend()
    with st.container(key="explorer"):
        st.components.v1.html(
            view(g, center, radius, paths, only), height=580, scrolling=True
        )
    st.caption("Yellow links mark the latest paths. Dashed links denote co-mentions.")
    st.caption(
        "View limited to 70 entities and 160 ordinary links. Search to include an isolated entity."
    )
    with st.expander("Graph statistics and source table"):
        details(stats(g))
        records(
            pd.DataFrame(
                [d for u, v, d in g.edges(data=True) if not center or center in [u, v]]
            ),
            "Relationship evidence",
        )
    st.download_button("Export full graph", export(g), "graph.json", "application/json")


@st.cache_data(max_entries=36, show_spinner=False)
def scientific_chart(field, title, data, k):
    """Render a new download in memory. Saved benchmark artifacts stay intact."""
    from io import BytesIO

    from matplotlib import font_manager
    from matplotlib.figure import Figure

    c = palette()
    fonts = {f.name for f in font_manager.fontManager.ttflist}

    def family(key):
        names = [n.strip(' "') for n in c[key].split(",")]
        return next((n for n in names if n in fonts), "DejaVu Serif")

    text = {"color": c["text"], "fontfamily": family("font-body"), "fontsize": 13}
    colors = {mode: c[color] for mode, color in zip(MODES, SYSTEM_COLORS)}
    fig = Figure(figsize=(8.4, 4.6), facecolor=c["panel"], layout="constrained")
    ax = fig.subplots()
    ax.set_facecolor(c["panel"])
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=c["border"], linewidth=0.75)
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(c["edge"])
    ax.tick_params(colors=c["text"], length=0, pad=8)
    ax.set_title(
        title,
        loc="left",
        pad=14,
        color=c["yellow"],
        fontsize=19,
        fontfamily=family("font-heading"),
        weight="bold",
    )
    unit = "Mean score or rate (0–1)"
    if field in ("depth", "build"):
        depth = field == "depth"
        x, y = data.columns[:2]
        ax.plot(
            data[x],
            data[y],
            "o-",
            color=c["green"] if depth else c["yellow"],
            lw=2,
            ms=7,
        )
        ax.set_xticks(data[x])
        ax.set_xlabel("BFS depth (edges)" if depth else "Candidate documents", **text)
        unit = (
            f"Mean supporting-fact recall at {k}"
            if depth
            else "Mean construction time (seconds)"
        )
        for a, b in zip(data[x], data[y]):
            ax.annotate(
                f"{b:.3f}",
                (a, b),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                **text,
            )
        ax.margins(x=0.08)
    elif field in ("types", "python_mib"):
        if field == "types":
            series = data.set_index("type")
            unit = "Mean answer F1"
        else:
            unit = "Mean resident memory (MiB)"
            series = (
                data.set_index("mode").reindex(columns=["python_mib", "ollama_mib"]).T
            )
            series.index = ["Python", "Ollama processes"]
        modes = [m for m in MODES if m in series and series[m].notna().any()]
        w = 0.78 / max(1, len(modes))
        ax.set_xticks(range(len(series)), series.index)
        for i, mode in enumerate(modes):
            xs = [j + (i - (len(modes) - 1) / 2) * w for j in range(len(series))]
            bars = ax.bar(
                xs, series[mode], color=colors[mode], width=w * 0.92, label=mode
            )
            ax.bar_label(
                bars, fmt="%.2f" if field == "types" else "%.0f", padding=4, **text
            )
        ax.legend(
            frameon=False,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.12),
            ncol=3,
            prop={"family": family("font-body"), "size": 12},
            labelcolor=c["text"],
        )
    else:
        if field == "latency_s":
            unit = "Mean response time (seconds)"
        measurements = data.set_index("mode")[field].dropna()
        bars = ax.bar(
            measurements.index,
            measurements.values,
            width=0.52,
            color=[colors[m] for m in measurements.index],
        )
        ax.bar_label(bars, fmt="%.3f", padding=5, **text)
    ax.set_ylabel(unit, **text)
    ax.set_ylim(
        0,
        max(0.001, ax.get_ylim()[1]) * 1.13
        if field in ("python_mib", "latency_s", "build")
        else 1.14,
    )
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set(**text)
    output = BytesIO()
    fig.savefig(output, format="png", dpi=185, facecolor=c["panel"])
    return output.getvalue()


def charts(folder, frame):
    from src.report import METRICS

    k = json.loads((folder / "run.json").read_text(encoding="utf8"))["settings"]["k"]
    choices = {
        key: name.replace("at K", f"at {k}")
        for key, name in METRICS.items()
        if key in frame and frame[key].notna().any()
    }
    if "python_mib" in choices:
        choices["python_mib"] = "Resident memory after response"
    for key, name in [
        ("types", "Answer F1 by question type"),
        ("depth", "Graph retrieval by maximum depth"),
        ("build", "Graph construction by document count"),
    ]:
        if (folder / (key + ".csv")).exists():
            choices[key] = name
    if not choices:
        return
    st.subheader("Benchmark charts", anchor=False)
    field = st.selectbox("Measurement", list(choices), format_func=choices.get)
    data = (
        pd.read_csv(folder / (field + ".csv"))
        if field in ("types", "depth", "build")
        else frame
    )
    image = scientific_chart(field, choices[field], data, k)
    st.image(image, width=840)
    st.download_button(
        "Download chart", image, file_name=field + ".png", mime="image/png"
    )


def question_results(folder):
    from src.report import read

    rows = read(folder, "raw.jsonl")
    if rows.empty:
        return
    st.subheader("Per-question results", anchor=False)
    questions = rows.drop_duplicates("id").set_index("id")["question"].to_dict()
    qid = st.selectbox(
        "Question", list(questions), format_func=lambda key: questions[key]
    )
    group = rows.loc[rows["id"] == qid]
    st.text("Reference answer · " + str(group.iloc[0]["truth"]))
    cols = ["mode", "answer", "em", "f1", "recall_k", "status", "latency_s", "error"]
    table(
        group[[col for col in cols if col in group]].round(3),
        "Answers and measurements",
    )
    with st.expander("Question details and source evidence"):
        details(json.loads(group.to_json(orient="records")))


def evaluation():
    from benchmark import run

    header(
        NAV[5],
        "Each HotpotQA question uses only its own distractor set. Use the pilot before opening held-out results.",
    )
    with st.form("benchmark"):
        a, b = st.columns(2)
        split = a.selectbox("Partition", ["pilot", "heldout"])
        n = b.number_input("Questions", 1, 500, 20 if split == "pilot" else 100)
        chosen = st.multiselect("Systems", MODES, default=MODES)
        st.caption(
            f"Use 20–30 for a pilot, 100 for initial evaluation or 200–500 for an extended run. K = {cfg.k} · Evidence limit = {cfg.budget} tokens. Runs can take hours."
        )
        start = st.form_submit_button("Run benchmark", type="primary")
    if start:
        if not chosen:
            flag("Choose a system.")
            return
        bar = st.progress(0.0)
        with st.spinner("Evaluating local models…"):
            completed = run(cfg, int(n), split, chosen, progress=bar.progress)
        flag(f"Benchmark saved in {completed.name}.", "green")
    folders = experiments()
    if not folders:
        flag("Completed benchmarks will appear here.", "muted")
        return
    selected = st.selectbox("Saved experiment", folders, format_func=lambda p: p.name)
    frame = pd.read_csv(selected / "summary.csv")
    if "successful" in frame and (frame["successful"] < frame["attempted"]).any():
        flag("Some responses failed. Review the per-question results and raw export.")
    st.subheader("Measured results", anchor=False)
    columns = [
        "mode",
        "attempted",
        "successful",
        "em",
        "f1",
        "recall_k",
        "grounded",
        "latency_s",
    ]
    table(
        frame[[col for col in columns if col in frame]]
        .round(3)
        .rename(
            columns={
                "mode": "System",
                "attempted": "Runs",
                "successful": "Successes",
                "em": "Exact match",
                "f1": "F1",
                "recall_k": "Recall at K",
                "grounded": "Faithfulness",
                "latency_s": "Latency (s)",
            }
        ),
        "Measured results",
    )
    with st.expander("All metrics and system comparison"):
        full = frame.set_index("mode").T.round(4).rename_axis("Metric").reset_index()
        table(full, "All measured metrics")
        st.dataframe(frame.round(3), hide_index=True, use_container_width=True)
    st.caption(
        "Dashes and blank cells indicate inapplicable or unavailable measurements. Faithfulness and unsupported claims use lexical proxies. See docs/evaluation.md."
    )
    with st.expander("Run settings and hardware"):
        details(json.loads((selected / "run.json").read_text(encoding="utf8")))
    for col, f in zip(
        st.columns(4), ["summary.csv", "summary.json", "raw.csv", "raw.jsonl"]
    ):
        col.download_button(f, (selected / f).read_bytes(), file_name=f)
    charts(selected, frame)
    question_results(selected)


def settings():
    header(
        NAV[6],
        "Changes apply to future requests. Rebuild an existing collection after changing the chunk size or overlap.",
    )
    if S.pop("saved", False):
        flag("Settings saved.", "green")
    values = asdict(cfg)

    def fields(items):
        cols = st.columns(2)
        for i, (field, label, lo, hi) in enumerate(items):
            values[field] = cols[i % 2].number_input(label, lo, hi, values[field])

    with st.form("settings"):
        with st.container(key="options_generation"):
            st.subheader("Local generation", anchor=False)
            a, b = st.columns(2)
            values["endpoint"] = a.text_input("Ollama endpoint", cfg.endpoint)
            values["model"] = b.text_input("Model tag", cfg.model)
            fields(
                [
                    ("temperature", "Temperature", 0.0, 2.0),
                    ("context", "Context window", 512, 32768),
                    ("budget", "Evidence token budget", 64, 30000),
                    ("output", "Output token limit", 32, 2048),
                    ("timeout", "Timeout (seconds)", 10, 1800),
                    ("threads", "CPU threads", 1, 32),
                ]
            )
        with st.container(key="options_retrieval"):
            st.subheader("Index and retrieval")
            fields(
                [
                    ("chunk", "Target chunk size", 25, 512),
                    ("overlap", "Overlap", 0, 256),
                    ("k", "Top K", 1, 30),
                    ("depth", "BFS depth", 1, 3),
                    ("nodes", "Visited nodes", 2, 1000),
                    ("paths", "Maximum paths", 1, 30),
                    ("threshold", "Entity similarity threshold", 0.0, 1.0),
                ]
            )
        with st.container(key="options_weights"):
            st.subheader("Ranking weights")
            st.caption("Weights are normalized by their sum.")
            fields(
                [
                    (f, f.title(), 0.0, 1.0)
                    for f in [
                        "semantic",
                        "entity",
                        "path",
                        "quality",
                        "source",
                        "length",
                    ]
                ]
            )
        save = st.form_submit_button("Save settings", type="primary")
        reset = st.form_submit_button("Restore defaults")
    if save or reset:
        (Config() if reset else Config(**values)).save()
        S.saved = True
        st.rerun()


cfg = Config.load()
S.setdefault("page", 0)
masthead(cfg)
with st.sidebar:
    navigation(cfg)
active = json.loads(ACTIVE.read_text(encoding="utf8")) if ACTIVE.exists() else {}
idx = None
ready = (STORAGE / "minilm/model.safetensors").exists() and (
    STORAGE / "qwen.json"
).exists()
if not ready:
    flag("Run python prepare.py before indexing or generating answers.")
elif not ACTIVE.exists():
    try:
        activate(demo(), "Connected facts · demo", cfg)
    except Exception as exc:
        logger.exception("Demo initialization failed")
        flag(str(exc))
elif active:
    try:
        idx = restore(active["key"])
    except Exception as exc:
        logger.exception("Collection could not be opened")
        flag(f"Index unavailable. Build a new collection in Documents. {exc}")
if idx and tuple(idx.params) != (cfg.chunk, cfg.overlap):
    flag("Chunk settings changed. Rebuild in Documents.")
if S.get("notice"):
    flag(S.pop("notice"), "green")
try:
    [
        dashboard,
        documents,
        question,
        explorer,
        lambda: question(True),
        evaluation,
        settings,
    ][S.page]()
except Exception as exc:
    logger.exception("Page failed")
    flag(str(exc))
