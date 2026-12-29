# Final implementation and verification report

GraphRAG-SLM is implemented as a local, CPU-based research application. The source archive includes the benchmark runner, seven Streamlit views, tests, Windows scripts, input examples, six Mermaid diagrams, question-level measurements and two sets of twelve charts. See the [six-page report](GraphRAG-SLM-report.pdf) and [standalone graph](explorer.html). The model and dataset downloads belong to setup.

## Executed checks

| Area | Evidence and outcome |
|---|---|
| Runtime | Linux x86-64, AMD EPYC 9V45 virtual CPU, three visible logical CPUs, quota of two CPU equivalents, 8 GiB cgroup limit. Python 3.11.18, PyTorch 2.6.0+cpu, Ollama 0.6.8. No compatible GPU was detected. |
| Model | Local metadata identified Qwen2.5 1.5B Instruct, Q4_K_M. Model digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`. Real local chat requests were used for every answer. |
| Preflight | With Hugging Face offline flags enabled, the validator loaded a ten-document HotpotQA case, a 384-dimensional FAISS index, 15 demo graph entities and four retrieved paths. |
| Application | Streamlit health check returned OK on loopback port 8501. Headless Chromium opened all seven views, uploaded five local files, rebuilt the index, restored the demo, selected Ulm and displayed its original evidence. The comparison view generated actual responses. |
| Automated tests | `LIVE_OLLAMA=1 python -m pytest -q -s` passed 30 tests with five dependency deprecation warnings. The live test confirmed independent generation in three modes and an insufficient-evidence response for an orbital-period question. Unit tests covered a text-bearing PDF with an empty page, UTF-8 inputs, 1,500 synthetic records for chunking, graph persistence, cycles, empty or unsupported inputs, invalid citations and connection failure. |
| Windows readiness | Dependency resolution for CPython 3.11 Windows x64 succeeded with 123 packages, plus the separately installed English model. Both scripts parsed successfully with PowerShell 7.4.6. Installation and runtime on Windows 10/11 with 16 GB have **not** been tested. |
| Artifact audit | Recomputed answer and retrieval metrics from all 75 raw records, confirmed no duplicate IDs between partitions, checked every packed path against its supplied sentences, checked the 480-token cap and verified 12 PNGs per run. The generated offline HTML displayed Ulm evidence with zero external resource requests. |

## Recorded results

| Partition | System | Exact match | Token F1 | Precision@3 | Fact recall@3 | All facts | Mean seconds | p95 seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Pilot | Standalone | 4/20 | 0.228 | — | — | — | 4.59 | 6.78 |
| Pilot | Vector RAG | 8/20 | 0.400 | 0.467 | 0.704 | 0.400 | 15.10 | 20.33 |
| Pilot | GraphRAG-SLM | 7/20 | 0.375 | 0.450 | 0.688 | 0.400 | 11.33 | 17.74 |
| Held out | Standalone | 2/5 | 0.500 | — | — | — | 4.35 | 6.04 |
| Held out | Vector RAG | 2/5 | 0.633 | 0.467 | 0.700 | 0.400 | 12.48 | 15.47 |
| Held out | GraphRAG-SLM | 2/5 | 0.660 | 0.600 | 0.900 | 0.800 | 12.93 | 17.99 |

No benchmark requests failed or timed out. The small held-out check was chosen for feasibility on two CPU equivalents. It does not substitute for a confirmatory study. The 100–500 case settings are implemented and were not run. The reserved partition reuses its first five cases when extended. Exclude these inspected examples in any subsequent confirmatory analysis.

- [Pilot summary](../results/20261227T093032147945-pilot/summary.csv) and [raw records](../results/20261227T093032147945-pilot/raw.jsonl)
- [Held-out summary](../results/20261227T094137800447-heldout/summary.csv) and [raw records](../results/20261227T094137800447-heldout/raw.jsonl)

## Interpretation

Vector RAG led the pilot by one exact answer. The difference was a comparison about gin. The graph system had both passages but made a weaker claim about alcohol. The [case audit](case_review.md) also shows false positives and false negatives in the support check. The pilot graph arm returned citations for 20/20 questions. The vector arm did so for 8/20. The 100% citation validity averages in the exports are conditional on the presence of citations.

On the held-out set, graph retrieval covered every gold fact on four questions, compared with two for vector retrieval. Both missed the film *Awake*. On the conference question the graph answer “Sun Valley” received F1 0.8 against “Sun Valley, Idaho”. The vector answer “Sun Valley Conference” scored 0.667. This one partial-match difference explains the held-out gap in mean answer F1. All three returned the expanded name “J. G. Farrell” against “Farrell”, illustrating how exact match can penalize a reasonable answer.

The demo comparison returned Switzerland from the standalone system and Germany from both retrieval systems. GraphRAG cited C3 even though C1 and C2 contain the relevant two-hop evidence. The interface now separately displays source sentences from a path ending at a matching entity. This display aid leaves the model citation array and all benchmark scores unchanged.

The pilot varied in background load while other checks ran. The depth sweep and rotated request order affect prompt reuse. Measured latency is descriptive. No speed advantage or hallucination reduction has been established. The benchmark sample and the missing independent human review limit research claims.

## Outstanding checks

The two private ChatGPT URLs did not expose transcripts. The supplied master prompt and the 17 Drive papers were the available sources. See [research notes](research.md). A transcript comparison, native Windows verification, independent human claim adjudication and a larger fresh evaluation remain open. No code or documents were published to GitHub.

## Reproduction

See [README](../README.md) for installation, CLI commands and troubleshooting. Run `doctor.py` first, enable `LIVE_OLLAMA=1` for pytest and compare outputs with the saved run settings. The app's **Evaluation** view also opens the saved experiments without rerunning inference.
