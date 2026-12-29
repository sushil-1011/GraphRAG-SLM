# Installation and offline operation

Use the Windows procedure in [README](../README.md). The Windows lock file targets Python 3.11 x64 wheels. The common requirements contain the direct pins. The spaCy English model is a separate official release wheel. The launcher uses the virtual environment directly so activation is optional.

## Linux CPU reproduction

Install Ollama from its official Linux distribution and start its local service. On an x86-64 system with Python 3.11, use the following from the repository root.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
python -m pip check
python prepare.py
ollama pull qwen2.5:1.5b
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python doctor.py
LIVE_OLLAMA=1 python -m pytest -q
python -m streamlit run app.py --server.headless true
```

## Assets and diagnostics

- `prepare.py` gets the pinned MiniLM checkpoint and tokenizer, the Qwen tokenizer and one HotpotQA validation Parquet shard. It verifies the shard against its published SHA-256 hash. A failed download uses a temporary file and can be retried. Use the standard service URLs or a trusted system certificate store if local TLS policy interferes.
- `doctor.py` checks model metadata, a streaming case, FAISS dimensions and an extracted two-edge path. It makes no generation request. The live test exercises the local chat endpoint.
- If a DLL fails to import, verify Python is 64-bit, install the Microsoft Visual C++ 2015–2022 x64 redistributable and use a fresh environment under a short path. The CPU build avoids dedicated GPU requirements.
- Windows firewall prompts are unnecessary for remote access. This app binds to IPv4 loopback. The endpoint validation accepts local HTTP only. If `OLLAMA_HOST` is already set, use a full URL such as `http://127.0.0.1:11434`. Settings saved in `storage/settings.json` override the process default.
- Keep the complete folder writable. The app stores raw document text, local embeddings, node metadata and graph provenance on disk. **Documents → Confirm reset** clears app-created collections and the shared embedding cache. It retains model files, benchmark reports and settings. Original files stay on your computer. Only load indexes that you built locally.
- For reproducibility, record `ollama show qwen2.5:1.5b` and compare the installed model digest against `run.json`. Tags can change over time. Cache state, CPU instruction support, Ollama version and concurrent processes all affect latency.

## Version control

The source tree is ready for a private Git remote. Inspect staged files before publishing. Keep uploaded documents, caches, model files, author identifiers and any confidential experiment outputs out of public repositories. Results distributed here contain public benchmark extracts. Respect upstream licenses.
