# GraphRAG-SLM

**A Knowledge-Graph-Enhanced Small Language Model for Efficient and Verifiable Multi-Hop Question Answering**

A local Streamlit research application that compares Qwen alone, vector retrieval and graph-enhanced retrieval. Follow a question from its candidate documents to the exact sentences, directed links and citations the model received. The software uses CPU inference and downloads its assets once. There is no training, hosted inference or API key.

[Verification and results](docs/verification.md) · [Research notes](docs/research.md) · [Demo guide](docs/user_guide.md) · [Experiment protocol](docs/evaluation.md)

![Graph explorer showing the two source documents for Ulm](docs/explorer.png)

## Open without installing

Read the [PDF report](docs/GraphRAG-SLM-report.pdf) or download and open [the interactive demo graph](docs/explorer.html) in a browser. It includes the source-linked demo graph and uses no network requests. To regenerate it after setup, run `python export_demo.py`. The [comparison screenshot](docs/comparison.png) shows actual local model output.

## Windows quick start

Use Windows 10 or 11 x64, 16 GB RAM, a 64-bit Python **3.11** installation with the `py` launcher, PowerShell and [Ollama for Windows](https://ollama.com/download/windows). Install the current Microsoft Visual C++ x64 runtime. Start Ollama, extract the archive to a short writable folder such as `C:\Projects\GraphRAG-SLM` and open PowerShell there. Allow several GB for Python, caches and the 986 MB model.

```powershell
py -3.11 --version
ollama --version
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1
```

The execution-policy option is scoped to that PowerShell process. You can also run `.\setup.ps1` and `.\run.ps1` directly where local scripts are allowed. Open **http://localhost:8501**. Only setup requires network access. The first launch indexes five sample documents. Later runs restore the active index. Run only `.\run.ps1` to restart. Press Ctrl+C to stop Streamlit.

### Manual install

```powershell
py -3.11 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install --only-binary=:all: -r requirements-windows.txt
& $python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
& $python -m pip check
& $python prepare.py
ollama pull qwen2.5:1.5b
& $python doctor.py
& $python -m streamlit run app.py
```

See [installation](docs/installation.md) for the Linux CPU procedure, offline checks and troubleshooting. The archive omits pretrained weights, HotpotQA, cached indexes and the virtual environment. Setup obtains them from their original providers.

## Try the system

1. Open **Documents**. Keep the demo or select multiple PDF, UTF-8 TXT, Markdown or JSON files. Preview the text and build a collection.
2. In **Ask a question**, select GraphRAG-SLM and ask *In which country is the birthplace of Albert Einstein located?* Inspect C1 and C2. The supporting path connects Albert Einstein to Ulm and Ulm to Germany.
3. Open **Graph explorer**, filter to the latest paths, and select Ulm. Drag a node, zoom or pan. Orange arrows mark the retrieved links and dashed edges denote co-mentions.
4. In **Compare systems**, ask the same question across all three modes. Inspect answers, source IDs, token counts and time. Try *What is the orbital period of Neptune?* to probe missing evidence.
5. See **Evaluation** for measured runs. Use **Settings** to adjust the CPU thread count, token limits, retrieval parameters, BFS depth and ranking weights.

## System design

```mermaid
flowchart LR
  D[Documents] --> C[Sentence chunks]
  C --> V[MiniLM + FAISS]
  C --> G[spaCy + NetworkX]
  Q[Question] --> V
  Q --> B[Seed matching + BFS]
  G --> B
  B --> R[Rank and pack evidence]
  V --> R
  R --> M[Qwen via Ollama]
  M --> A[Check citations and claims]
```

Graph injection supplies structured text at inference time. A displayed path is a trace through stored evidence. Each edge includes a sentence, document ID, chunk ID, extraction method and quality weight. The support check is lexical and can be wrong. Always read the cited text.

| Location | Responsibility |
|---|---|
| `app.py`, `config.py` | Seven Streamlit views, persistent local settings |
| `prepare.py`, `doctor.py` | Asset download and local preflight |
| `src/ingestion.py`, `src/index.py` | Documents, streaming data, caching, FAISS |
| `src/graph.py`, `src/visual.py` | Entity extraction, relationships, persistence helpers, PyVis |
| `src/retrieval.py` | Seed matching, BFS, ranking and packing |
| `src/ollama.py`, `src/pipeline.py`, `src/verify.py` | Local generation, mode dispatch, support assessment |
| `benchmark.py`, `src/metrics.py`, `src/report.py` | Controlled evaluation, resource tracking, charts and exports |
| `data/sample_documents/`, `tests/` | Demo corpus and automated tests |
| `storage/`, `data/hotpotqa/` | Generated local state and downloaded data |
| `results/`, `docs/` | Recorded experiments, diagrams, methodology and evidence reviews |

## Tests and reproduction

From a clean setup with the default configuration, use the following PowerShell commands. The live test sends four requests to local Ollama. The benchmark sends a warm-up and three requests per question.

```powershell
$python = ".\.venv\Scripts\python.exe"
$env:LIVE_OLLAMA = "1"
& $python -m pytest -q
& $python benchmark.py --split pilot --size 20 --k 3 --budget 480
& $python benchmark.py --split heldout --size 5 --k 3 --budget 480
```

For a new study, freeze all settings after pilot development, then run `--split heldout --size 100` or 200–500 as time permits. Larger runs reuse the prefix of the same partition. Do not combine overlapping runs as independent samples. Each run writes its own UTC-stamped folder under `results/`. Use `python -m src.report results/RUN_FOLDER` to recompute charts from saved JSONL. Inspect `run.json` before comparing experiments.

## Troubleshooting

- **Ollama offline** — open the Windows app or run `ollama serve` in a separate terminal. Check `ollama list` and the local endpoint in Settings.
- **Missing assets** — rerun `setup.ps1`. A scanned PDF needs OCR. Only text-bearing PDFs are supported.
- **Slow generation or truncated JSON** — check available RAM, close competing jobs, increase the timeout or output limit, then retry. Keep the evidence budget below the context window minus output and instruction space.
- **Settings changed** — rebuild the active collection after chunk changes. Restore defaults before reproducing the included runs.
- **Incorrect or partial answer** — inspect cited sentences and the graph. Co-mentions and lexical coverage are weak evidence. A model can cite real passages while answering incorrectly.

Read the [technical design](docs/architecture.md), [methodology](docs/methodology.md) and [limitations](docs/limitations.md) before presenting performance claims.
