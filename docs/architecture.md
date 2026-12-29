# Architecture and data flow

The local application runs in a single Streamlit process. Ollama runs as a separate loopback service. The benchmark CLI imports the same modules as the interface. All diagrams below render in a Mermaid-capable Markdown viewer such as GitHub.

## 1. System architecture

```mermaid
flowchart TB
  UI[Streamlit workspace] --> Core[Python pipeline]
  CLI[Benchmark runner] --> Core
  Core --> Corpus[Corpus and chunks]
  Corpus --> FA[MiniLM and FAISS]
  Corpus --> KG[spaCy and NetworkX]
  KG --> Viewer[PyVis explorer]
  KG --> Hybrid[Path and chunk ranking]
  FA --> Hybrid
  Hybrid --> Pack[Evidence JSON]
  Pack --> Ollama[Local Qwen chat]
  Ollama --> Check[Citation and claim audit]
  Check --> UI
  Check --> Logs[JSONL and Pandas]
  Logs --> Charts[Matplotlib]
```

## 2. Data flow and label boundary

```mermaid
flowchart LR
  V[Validation Parquet] --> Stream[Seeded streaming sampler]
  Stream --> Context[One candidate set]
  Stream --> Q[Question]
  Stream --> Labels[Answer and supporting labels]
  Context --> I[Case-local index]
  Q --> QA[Selected system]
  I --> QA
  QA --> Predictions[Answer and supplied chunks]
  Labels --> Score[Scoring only]
  Predictions --> Score
  Score --> Log[Per-case record]
```

Only context titles and sentences are passed to the candidate loader. The benchmark discards the index at the next case. Cached vectors depend on source text alone and never add candidate passages.

## 3. Graph construction

```mermaid
flowchart TD
  X[Page or Hotpot context] --> S[Sentences with original indices]
  S --> C[Overlapping chunks]
  C --> N[Named spans and noun phrases]
  N --> A[Normalize keys]
  A --> R[Anchored patterns and dependency arguments]
  A --> Co[Explicit co-mention links]
  R --> G[Directed multigraph]
  Co --> G
  G --> T{Traceable sentence?}
  T -->|Yes| Save[Node-link JSON and node vectors]
  T -->|No| Stop[Reject graph]
```

## 4. Multi-hop retrieval

```mermaid
flowchart TD
  Q[Question] --> V[Top cosine candidates]
  Q --> S[Literal and normalized matches]
  S --> M{Found seeds?}
  M -->|No| NN[Semantic entity match]
  NN --> T{Above threshold?}
  T -->|No| F[Vector fallback]
  T -->|Yes| B[Bounded BFS]
  M -->|Yes| B
  B --> H[Rank original directed edges and paths]
  H --> R[Rank combined chunks]
  V --> R
  V --> F
  R --> P[Pack sentences and supported paths]
  F --> P
```

## 5. Controlled comparison

```mermaid
flowchart LR
  Q[Same question] --> A[Standalone]
  Q --> B[Vector retrieval]
  Q --> C[Hybrid retrieval]
  D[Same documents] --> B
  D --> C
  A --> M[Same quantized Qwen]
  B --> M
  C --> M
  M --> E[Quality and resource metrics]
```

## 6. Application workflow

```mermaid
flowchart LR
  Start[Dashboard] --> Select[Documents]
  Select --> Process[Preview and index]
  Process --> Ask[Ask a question]
  Ask --> View[Graph explorer]
  Process --> Compare[Compare systems]
  Compare --> Eval[Isolated evaluation]
  Eval --> Export[CSV, JSON and PNG]
  Settings[Settings] --> Process
  Settings --> Ask
```

## Storage contract

An active pointer names a completed index directory. A rebuild writes a new directory before replacing the pointer. Each directory holds `meta.json` for documents and ordered chunks, `index.faiss` for normalized 384-dimensional vectors, `graph.json` for a directed NetworkX node-link graph, and `entities.npy` in graph node order. Restoring checks vector counts and edge provenance. App storage is local to one trusted operator and shared by sessions on the same machine. Each benchmark writes a separate run directory independent of the active collection.
