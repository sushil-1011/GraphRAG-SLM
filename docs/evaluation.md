# Evaluation protocol

## Sampling and isolation

The source is [HotpotQA](https://huggingface.co/datasets/hotpotqa/hotpot_qa), distractor validation, revision `1908d6afbbead072334abe2965f91bd2709910ab`. The Datasets Parquet reader names its single local file split “train” by default. That file contains only validation cases. No training occurs. Datasets streams the shard, shuffles through a 512-example buffer with seed 42 and takes alternating positions. Zero-based even positions are pilot cases. Odd positions are held out. Sampling is reproducible for the pinned software and is not a uniform global shuffle.

Each question gets a fresh index of its own titled contexts. Both retrieval modes receive the same ordered collection. Stored embeddings are text-only. The standalone branch receives no retrieved text. All three use temperature 0, context 2,048, output cap 112, two inference threads and identical Qwen weights in the included runs. The pilot and held-out experiments use K = 3 and a 480-token ceiling. Interactive defaults are K = 4 and 850 tokens. Hybrid mode shares its allowance between documents and paths. Every mode returns the same structured fields. Execution order rotates with the case index.

The validation answer, supporting title/sentence pairs, question type and difficulty are reserved for scoring and logging. A depth sweep reruns retrieval for depths 1, 2 and 3 before timed QA. A second sweep rebuilds the graph over one, half and all candidate documents. These sweeps use no additional model predictions. They warm the embedding cache, so the included retrieval times describe cached operation.

## Metrics and denominators

All table rates use successful responses with defined measurements. Undefined entries remain blank. Scores are macro means across questions. The logs include failures, timeouts, requested and completed counts. `pairs_complete` counts question IDs with all selected systems successful. Do paired analysis on their intersection when failures occur.

| Field | Definition |
|---|---|
| `em` | Exact answer after lowercasing, stripping ASCII punctuation, removing English articles and collapsing spaces |
| `f1` | Twice the shared token multiset size divided by total predicted and gold token counts. Yes, no and noanswer require an exact normalized match |
| `accuracy` | Fraction with answer F1 at least 0.80. This is a project-specific tolerance |
| `precision_k` | Supplied chunks containing at least one gold sentence divided by K. Unfilled slots count as misses |
| `recall_k` | Unique supplied gold sentence pairs divided by all unique gold pairs |
| `fact_f1` | Twice the size of the intersection of supplied and gold sentence sets divided by the sum of set sizes |
| `mrr` | Mean reciprocal rank of the first chunk with a gold sentence. A miss contributes zero |
| `doc_recall` | Fraction of gold titles represented in supplied chunks |
| `coverage` | Fraction of cases containing **all** annotated supporting sentence pairs |
| `citation_validity` | Fraction of distinct returned IDs present in both the stored and supplied chunks. Undefined without citations |
| `relevance` | Presence of at least one non-stopword question term in valid cited text. Undefined without a valid citation |
| `abstained` | Answer matches an insufficiency expression such as “Insufficient evidence” or “unknown” |
| `grounded` | Response passed the strict lexical and provenance checks without a warning |
| `unsupported` | Within-answer fraction of tested claim fragments failing the lexical check. Averaged over non-abstaining retrieval answers |

Precision measures chunk relevance. Recall measures supporting sentences. The separate sentence-set F1 uses consistent units. All retrieval metrics use **packed** evidence. No standalone retrieval or faithfulness values are imputed.

## Claim checks and independent review

The verifier separates the answer from explanation fragments split at sentence boundaries, semicolons and selected conjunctions. It removes source IDs and stopwords, retaining explicit negators. It checks that each fragment's remaining words occur within the union of valid cited titles and sentences, with some question overlap. Yes/no answers require human review. A missing path record, invalid citation, co-mention, or unmatched fragment prevents a fully supported label.

These are proxies. A wrong entity can appear in a relevant sentence. A valid paraphrase can lose lexical credit. Citation validity, answer accuracy and hallucination are separate properties. An abstention can be appropriate for partial evidence even when gold labels exist.

For human review, copy `review.csv` before regenerating charts. The script chooses up to three question IDs per available type with seed 42 and shuffles retrieval responses. Have two reviewers independently split each answer and explanation into factual claims. For each, mark entailed, contradicted, absent, or unassessable using only the question and cited sentences. Record missing hops and disagreements in notes. Treat missing citations as absent support, keep abstentions separate and resolve disagreements before unblinding with `review-key.csv`. Report claim counts, the proportion contradicted or absent, and reviewer agreement. The included case analysis is an AI-assisted inspection. No independent human judgments are represented.

## Resource accounting

`latency_s` covers retrieval through generation and verification. It excludes index construction, warm-up and post-response telemetry. `graph_s` measures BFS itself inside `retrieval_s`. `generation_s` measures local chat wall time, including any model load. Ollama returns `load_s`, prompt evaluation count, output count and decode duration, used to compute output tokens per second. Prompt cache reuse may lower the reported input count. `context_tokens` separately counts serialized evidence with the Qwen tokenizer. The median and interpolated 95th percentile are computed on per-mode response times. The initial NLP setup and warm-up request are in `run.json`.

`python_mib` is process RSS after the request. `ollama_mib` is the sum of RSS for accessible Ollama-named processes and may count shared pages twice. `cpu_percent` is host-wide psutil utilization over the request interval. Values include concurrent work. These are snapshots, not peaks or energy consumption. `index_s` covers embedding lookup or generation and FAISS construction. `build_s` covers graph extraction plus node vectors. The scaling chart times extraction and graph validation only. Refer to `raw.jsonl`, `build.jsonl` and `depth.jsonl` for raw measurements.
