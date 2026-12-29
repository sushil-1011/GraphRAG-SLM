"""One-time downloads for offline inference and benchmark runs."""

import hashlib
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from config import PARQUET, STORAGE

MINI = "sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
HOT = "datasets/hotpotqa/hotpot_qa/resolve/1908d6afbbead072334abe2965f91bd2709910ab/distractor/validation-00000-of-00001.parquet"
DIGEST = "c20b638ca82b21d04fe12e14ff417ad05153d4d215a65de54497fca4e972f7c6"


def fetch(job: tuple) -> None:
    url, path = job
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path != PARQUET:
        return
    tmp = path.with_suffix(".download")
    for i in range(3):
        try:
            if not path.exists():
                print("Fetching", path.name, flush=True)
                urllib.request.urlretrieve("https://huggingface.co/" + url, tmp)
            if path == PARQUET:
                with (path if path.exists() else tmp).open("rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
                        path.unlink(missing_ok=True)
                        raise ValueError("HotpotQA checksum mismatch")
            if not path.exists():
                tmp.replace(path)
            return
        except Exception:
            if i == 2:
                raise
            time.sleep(2)


if __name__ == "__main__":
    files = "1_Pooling/config.json config.json config_sentence_transformers.json model.safetensors modules.json sentence_bert_config.json special_tokens_map.json tokenizer.json tokenizer_config.json vocab.txt".split()
    jobs = [(MINI + f, STORAGE / "minilm" / f) for f in files] + [
        (HOT, PARQUET),
        (
            "Qwen/Qwen2.5-1.5B-Instruct/resolve/main/tokenizer.json",
            STORAGE / "qwen.json",
        ),
    ]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, jobs))
