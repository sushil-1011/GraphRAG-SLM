# Demonstration guide

## Five-minute walkthrough

1. **Dashboard**. Confirm that the Qwen model is available. Show the indexed document, chunk, entity and edge counts. Describe the two retrieval routes.
2. **Documents**. Preview the five demo files. Open the first biography and the separate city record. Build the collection if a different source is active.
3. **Ask a question**. Select the Einstein birthplace example, GraphRAG-SLM and Generate answer. Expand Original evidence. The first source names the city, while the second locates it. Distinguish the model's cited IDs from all supplied chunks. If either citation is missing, identify the omission.
4. **Graph explorer**. Select Ulm or filter to Latest paths only. Inspect the evidence panel under the graph. It scrolls when there are several sources. An edge can be followed backward for retrieval, but the displayed statement retains the original direction.
5. **Compare systems**. Ask about the fictional Lantern Archive. Compare which sources each system actually received. An answer can be correct without a valid citation. The standalone answer has no verification context.
6. **Evaluation**. Open a saved run instead of starting a long run during a presentation. Report sample size, answer F1, supporting-fact recall and latency together. Explain one case in [the evidence audit](case_review.md).
7. **Settings**. To demonstrate three edges, raise depth to three and increase maximum paths to ten. Re-ask the continent question. Rank and budget limits can still remove a path. Restore defaults afterward.

## Upload format

Use English text, UTF-8 files and searchable PDFs. PDF limits are 20 MB and 300 pages. Non-PDF files have the same size limit. Text extraction has a 500,000-character limit per plain text record or PDF page. JSON accepts an object or an array. For example, save this as `places.json`.

```json
[
  {"title":"Field notes","text":"Rina Patel founded the Jade Museum."},
  {"title":"Museum register","sentences":["The Jade Museum is located in Turin."]},
  {"title":"Geography","text":"Turin is a city in Italy."}
]
```

This fictional exercise asks which country contains the museum founded by Rina Patel. Try removing the geography record and rebuilding. Review whether the generated answer now admits missing evidence. The model can use prior knowledge despite the instruction.

## Common viva questions

**Why use a graph when FAISS already finds relevant text?** FAISS ranks chunks independently. BFS can reach a passage through a shared entity even if the passage has low query similarity. A noisy entity link can also displace good evidence.

**What was trained?** No weights were trained. The application supplies structured context to a pretrained model through Ollama.

**Does a highlighted path explain the model's internal computation?** It shows evidence presented to the model. The model can ignore it.

**Can the score prove factuality?** No. The lexical check helps triage answers. Read the relevant sentences and verify entity identity, relation direction and missing claims.

**How do we prevent leakage?** Each benchmark case has its own candidates, different pilot and held-out positions, a stateless model request and separate scoring inputs. User-indexed files are never mixed into HotpotQA runs.
