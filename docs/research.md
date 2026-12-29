# Research context and design decisions

## Evidence used

The uploaded master specification defined the project. Both direct ChatGPT conversation URLs returned no transcript. No decision is attributed to either conversation. A later transcript comparison should check the model, evaluation split, graph definition, dataset and deliverables against the recorded settings.

The [provided Drive folder](https://drive.google.com/drive/folders/1YG8b6M45BlkH_xEcwinH-6O4Nvl_ejbO?usp=sharing) contained 17 readable PDFs. The entries below summarize their stated topics and relevance, based on extracted text and front matter. Labels such as “preprint” follow the supplied copies. This is a design-oriented reading, without independent verification of publication status or attempts to reproduce their results. The folder includes AAAI, ICLR, KDD, journals and preprints. An IEEE membership line on an author's name does not establish an IEEE publication.

## Core question and gap

The references illustrate different solutions to evidence retrieval, model training and domain-specific QA. What remains to measure for this project is the effect of an inexpensive, inference-time graph on a fixed 1.5B model under matched candidate and token limits. This is a controlled engineering comparison. It does not establish priority for graph-enhanced RAG.

| Supplied work | Finding or design distinction | Application here |
|---|---|---|
| Kelesis, Bougiatiotis and Paliouras, *Enhancing Small Language Models Reasoning through Knowledge Graph Grounding* | Compares supplied and extracted triples for CLUTRR kinship reasoning with RGCN hints. Extraction errors can accumulate. | Build triples from candidate text. Record original sentences and test the extraction stage separately. |
| Dziri et al., *Neural Path Hunter* | Uses graph paths to refine factual dialogue after generation. | Retrieve paths before inference and make their evidence visible afterward. The project does not implement that paper's learned critic. |
| J. Chen et al., *Benchmarking Large Language Models in Retrieval-Augmented Generation*, AAAI 2024 | RGB distinguishes noise robustness, negative rejection, integration and counterfactual robustness. | Include distractors, a missing-evidence test and separate retrieval metrics. The benchmark here is HotpotQA. |
| Asai et al., *Self-RAG*, ICLR 2024 | Trains a model with tokens for adaptive retrieval and critique. | Keep Qwen frozen. Use explicit application-side checks with measurable limits. |
| Jennifer Chen et al., *DRAG* | Distills evidence and graph knowledge from large models into small ones. | Compare a training-free graph with a fixed model and avoid teacher inference or distillation. |
| Xu et al., *Collab-RAG*, arXiv:2504.04915v1 | Learns question decomposition using small and large models together. | BFS supplies explicit intermediate entities without using a second generator. |
| Singh, Nagwani and Lahre, *Integration of Retrieval Augmented Generation (RAG) with Small Language Models (SLMs) for Development of Optimized Agentic AI Chatbot*, Procedia Computer Science 283 | Combines MiniLM with Qwen2.5-7B-Instruct. | A related vector baseline. This project selects the specified 1.5B variant. |
| Dudeja and Pal, *SMART SLM*, arXiv:2512.21280v1 | Describes a syntax-aware fact extractor, indexed memory and trained transformer for manuals. | Use source-linked triples and embeddings external to Qwen. |

## Supporting and adjacent work

| Supplied work | Relevance and scope |
|---|---|
| Thompson, Williams and Brown, *SciExtract-LLaMa* | Inference-only structured extraction from abstracts motivates constrained JSON output and validation. No self-correction loop is claimed. |
| Ruan et al., *Constraint-Based Entity Resolution with Small Language Models for Knowledge-Based Fault Injection in Heterogeneous AI Infrastructure* | Illustrates risks of combining heterogeneous entity mentions. The implementation uses lightweight conservative string rules. |
| Zou et al., *TDGIA*, KDD 2021 | Concerns adversarial changes to graph neural networks. Context for graph trust, outside this QA evaluation. |
| Singhal et al., *Large language models encode clinical knowledge*, DOI 10.1038/s41586-023-06291-2 | Domain-specific model evaluation and assessment cannot be extrapolated to this general QA benchmark. |
| Touvron et al., *LLaMA: Open and Efficient Foundation Language Models* | Background on efficient foundation models. All three project modes use the same Qwen checkpoint. |
| Felde et al., *Low-energy small language models with retrieval-augmented generation can surpass large-model performance in rheumatology*, DOI 10.3389/fmed.2026.1817215 | Motivates resource measurement. No clinical or energy-consumption claims follow from RSS or CPU measurements. |
| Saucă and Rusnac, *Multimodal Hybrid Retrieval-Augmented Generation for Scientific Document Understanding using Open-Source SLMs*, arXiv:2607.24799v1 | Describes multimodal handling of scientific figures and tables. PyPDF here extracts embedded text only. |
| Aguzzi et al., *RAG-Enhanced Open SLMs for Hypertension Management Chatbots*, DOI 10.1007/s10916-025-02297-7 | Domain-specific grounded generation. The project is unsuitable for clinical advice. |
| Podstawski, *SLM-Conditioned Hierarchical Relation Routing for Labeled Property Graph Learning*, preprint DOI 10.20944/preprints202606.0899.v1 | Relevant to relation conditioning. This project uses labeled edges and explicit ranking weights, without learned message passing. |

## Primary implementation sources

- Yang et al., [HotpotQA, a dataset for diverse, explainable multi-hop question answering](https://aclanthology.org/D18-1259/). The public [dataset distribution](https://huggingface.co/datasets/hotpotqa/hotpot_qa) supplies our distractor validation cases.
- [Qwen2.5-1.5B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) and [Ollama model tag](https://ollama.com/library/qwen2.5:1.5b). Local metadata and model digest are preserved in each experiment.
- [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). The index and query use the same embedding model.

The reference PDFs were used for background only. Mixing them with the question-specific HotpotQA contexts would change the experimental task.
