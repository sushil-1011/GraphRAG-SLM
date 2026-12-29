# Methodology

## Research question

A vector search for a person's birthplace may return a biography but miss a separate passage describing the birthplace. Does giving a fixed small model structured relationships and the sentences behind them improve answer quality under a fixed evidence ceiling? We test this on English HotpotQA distractor cases. An improvement would require a measurable gain over vector retrieval. A path alone cannot establish one.

The conventional baseline embeds each chunk independently. The proposed approach expands from matched entities and ranks the union of connected and semantic evidence. Qwen's parameters remain frozen. The comparison changes both ranking and prompt structure, so it cannot isolate the causal effect of a single edge or prompt token.

## Data preparation

Custom documents retain filenames, title, page, document identifiers and original sentence strings. PDF pages are processed individually. spaCy segments local prose. HotpotQA sentences retain their supplied zero-based positions. Chunks join complete sentences up to a target of 180 word or punctuation units, with at most 24 units of whole-sentence overlap. These are approximate chunking units. Qwen's tokenizer counts the final serialized context. A very long sentence can exceed the chunk target, be truncated by MiniLM or be omitted from a small prompt. Duplicate normalized page content is skipped at indexing time, retaining the first source.

The demo combines five files in two components of interest. Files 01–03 hold the Einstein, Ulm and Germany chain. Files 04–05 describe a fictional archive and its founder, with a separate geography passage. The archive scenario tests whether the model uses supplied text for a previously unfamiliar entity.

## Indexing

MiniLM encodes title plus text in CPU batches of 32. Vectors are normalized to unit length. The inner product in `IndexFlatIP` equals cosine similarity for normalized inputs. An SQLite cache keyed by the source string's digest stores float32 vectors. The selected checkpoint has a separate cache namespace. FAISS search is exact, with linear work in the number of chunks times 384.

For the graph, spaCy supplies English named entities, types and noun phrases. Matching keys remove initial articles, possessive suffixes, surrounding punctuation and case distinctions. Distinct qualifiers such as “Washington (state)” are preserved. The system does not merge shared surnames. Identical surface names can still refer to different people.

Anchored rules recognize common constructions such as “was born in” and “is a city in”. A root-verb dependency rule covers subjects, direct objects, attributes and prepositional arguments. Sentence-level negation and modality guards suppress common risky patterns. Other named spans can form a sparse co-mention star with up to five neighbors. Co-mentions are weak navigation hints. The weights 0.95, 0.65 and 0.15 indicate rule preference, dependency preference and co-mention preference respectively. They are uncalibrated. Even a rule-based extraction can be wrong.

Each edge stores subject, predicate, object, extraction method, heuristic weight, original sentence, sentence ID, chunk ID, document ID and title. Join the chunk to recover filename and page. Keys deduplicate repeated emissions of a predicate within one sentence and chunk. Overlap can preserve two source locations for the same fact. Output packing suppresses duplicate sentences. Node counts equal the count of unique normalized keys. Components are weakly connected. A multigraph's density counts parallel edges.

## Traversal and ranking

1. Extract entity spans, noun phrases and content lemmas from the question. Match complete names with word boundaries first, then normalized forms. If neither succeeds, compare MiniLM query spans with node labels, retaining up to three above the default threshold of 0.74. Use at most six seeds.
2. Maintain a FIFO queue of node sequences and original edge records. Consider incoming and outgoing neighbors. Reject repeated nodes along a path and repeated edge sets. Sort adjacent candidates by quality plus nonnegative semantic relevance minus 0.05 times log(1 + neighbor degree). Explore up to ten per expansion. Defaults allow two edges, 64 distinct nodes and at most 256 candidate paths. The user can select depth one through three. An isolated seed yields vector fallback.
3. Retrieve up to 3K vector candidates in hybrid mode, then add chunks touched by BFS. Map cosine scores to [0,1] by clipping. For a path of length L and configured depth D, compute the weighted mean below. For a chunk, use its own similarity, binary seed presence, best associated path score and the last three features of that path. The best association is taken from the highest-ranked paths. Without one, use zero for quality, path and length and one for source presence. Use the same weight vector normalized by its sum.

| Feature | Path value | Default weight |
|---|---|---:|
| Semantic | Mean clipped source cosine | 0.45 |
| Entity | Fraction of query seeds covered | 0.15 |
| Path | Mean of L/D and distinct source count divided by L | 0.22 |
| Quality | Mean extraction weight | 0.10 |
| Source | All edge sentences present | 0.04 |
| Length | 1/L | 0.04 |

4. Keep up to K chunks and five paths. In graph mode reserve the lesser of 112 tokens and one fifth of the budget when paths exist. Fill in rank and sentence order. Only serialize paths whose complete supporting sentence set survives and whose triples fit the ceiling. The interface warns if no complete path is supplied. The vector baseline receives the first K cosine candidates without graph ranking or graph reservation.
5. Send an instruction message and a user message with the question and JSON-escaped evidence to local Ollama. The schema requests an answer, an array of source IDs and a brief explanation. The same temperature, thread count, context window, seed and output cap apply to all three modes. No message history enters inference. Validate the returned structure, cited IDs and graph provenance. See [evaluation](evaluation.md) for support rules.

A simple BFS runs in O(V+E) when each node is expanded once. This implementation permits multiple simple paths to a node, sorts incident edges and bounds candidate paths. Its work depends on visited paths and their degrees. High-degree nodes still incur sorting cost. Semantic matching scans node embeddings. Filtering the graph for display keeps the browser responsive on larger collections.
