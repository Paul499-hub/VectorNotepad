import argparse
from contextlib import closing
from urllib.request import urlopen
from time import sleep
import sqlite3
import subprocess
import sys
import os
from tests.msmarco_cache import CACHE_DIR, INDEX_CACHE_VERSION, cache_key, dataset_cache_key, read_cache

# -------------- LAUNCH
# docker compose -f docker-compose.cpu.test.yml up -d qdrant
# docker compose -f docker-compose.cpu.test.yml run --rm --no-deps -T backend python3 -m tests.run_msmarco_matrix
# Add a sweep name such as search-method or embedding-window after the module name.
# Use --dry-run to print the cases before starting any backend processes.


DEFAULT_CASE = {
    "qdrant_vector_len": 384,
    "query_amount": 96,
    "point_limit": 128,
    "search_method": "vec",
    # Embedding
    "embedding_chunk_limit": 192,
    "embedding_overlap": 32,
    # Rerank
    "rerank": "false",
    "reranker_chunk_limit": 512,
    "reranker_overlap": 64,
    # Models
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "reranker_model": "cross-encoder/ms-marco-MiniLM-L6-v2",
    "ai_model": "Qwen/Qwen2.5-1.5B-Instruct",
}

EMBEDDERS = (
    ("sentence-transformers/all-MiniLM-L6-v2", 384),
    ("BAAI/bge-small-en", 384),
    ("BAAI/bge-base-en-v1.5", 768),
    # ("intfloat/e5-large-v2", 1024),
    # ("Alibaba-NLP/gte-Qwen2-1.5B-instruct", 1536),
)

# Each case overrides only the settings involved in its sweep.
SWEEPS = {
    "smoke": [{"query_amount": 10}],
    "search-method": [
        {"search_method": method} for method in ("vec", "bm25", "hybrid")
    ],
    "embedder": [
        {"embedding_model": model, "qdrant_vector_len": native_size}
        for model, native_size in EMBEDDERS
    ],
    "point-limit": [
        {"point_limit": limit} for limit in (16, 32, 64, 128)
    ],
    "embedding-window": [
        {"embedding_chunk_limit": limit} for limit in (48, 96, 192)
    ],
    "embedding-overlap": [
        {"embedding_overlap": overlap} for overlap in (0, 16, 32, 64)
    ],
    "reranker": [
        {"rerank": "false"},
        {"rerank": "true", "reranker_model": "cross-encoder/ms-marco-MiniLM-L6-v2"},
        {"rerank": "true", "reranker_model": "cross-encoder/ms-marco-MiniLM-L2-v2"},
        {"rerank": "true", "reranker_model": "BAAI/bge-reranker-v2-m3"},
    ],
    "reranker-window": [
        {"rerank": "true", "reranker_chunk_limit": limit}
        for limit in (192, 384, 512)
    ],
    "reranker-overlap": [
        {"rerank": "true", "reranker_overlap": overlap}
        for overlap in (0, 64, 128)
    ],
    # QUERY_AMOUNT changes both the selected judgment rows and the indexed corpus.
    "sample-size": [
        {"query_amount": amount} for amount in (48, 96, 384)
    ],
}


def run_with_cached_index(case_env):
    from qdrant_client import QdrantClient
    dataset_key = dataset_cache_key(case_env["QUERY_AMOUNT"])
    index_settings = {
        key: case_env[key] for key in (
            "SQLITE_DB_PATH", "QDRANT_HOST", "QDRANT_PORT", "QDRANT_VECTOR_LENGTH",
            "EMBEDDING_MODEL", "EMBEDDING_CHUNK_LIMIT", "EMBEDDING_OVERLAP",
        )
    }
    index_key = cache_key([INDEX_CACHE_VERSION, dataset_key, index_settings])
    index_dir = CACHE_DIR / "indexes" / index_key
    index_dir.mkdir(parents=True, exist_ok=True)
    db_path = index_dir / "notes.sqlite3"
    manifest_path = index_dir / "index.json"
    collection_name = f"msmarco_{index_key}"
    case_env.update({
        "SQLITE_DB_PATH": str(db_path),
        "QDRANT_COLLECTION_NAME": collection_name,
        "MSMARCO_DATASET_CACHE": str(CACHE_DIR / "datasets" / f"{dataset_key}.json"),
        "MSMARCO_INDEX_CACHE": str(manifest_path),
    })
    client = QdrantClient(
        host=case_env["QDRANT_HOST"],
        port=int(case_env["QDRANT_PORT"]),
    )
    try:
        # A separate SQLite database holds the lock across both subprocesses.
        with closing(sqlite3.connect(index_dir / "lock.sqlite3", timeout=0)) as lock:
            lock.execute("BEGIN EXCLUSIVE")
            collection_exists = client.collection_exists(collection_name)
            manifest = read_cache(manifest_path)
            if collection_exists and index_matches(client, collection_name, db_path, manifest, case_env):
                print(f"Reusing prepared MS MARCO index {index_key}", flush=True)
            else:
                print(f"Preparing MS MARCO index {index_key}", flush=True)
                manifest_path.unlink(missing_ok=True)
                if collection_exists:
                    client.delete_collection(collection_name)
                for suffix in ("", "-journal", "-wal", "-shm"):
                    db_path.with_name(db_path.name + suffix).unlink(missing_ok=True)
            poll_and_run(case_env=case_env)
    finally:
        client.close()


def index_matches(client, collection_name, db_path, manifest, case_env):
    if not manifest or not db_path.is_file():
        return False
    note_ids = manifest.get("sqlite_to_passage")
    if not isinstance(note_ids, dict) or not note_ids:
        return False
    try:
        with closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as db:
            actual_ids = {str(note_id) for (note_id,) in db.execute("SELECT id FROM notes")}
    except sqlite3.DatabaseError:
        return False
    if actual_ids != note_ids.keys():
        return False
    collection = client.get_collection(collection_name)
    return (
        collection.config.params.vectors.size == int(case_env["QDRANT_VECTOR_LENGTH"])
        and client.count(collection_name, exact=True).count == manifest.get("point_count")
    )


def poll_and_run(case_env):
    # Start subprocess
    backend = subprocess.Popen(
        [sys.executable, "-m", "app.main"],
        env=case_env
    )
    try:
        for _ in range(900):
            if backend.poll() is not None:
                raise RuntimeError(f"Backend exited while loading")
            try:
                with urlopen("http://127.0.0.1:8000/", timeout=1):
                    break
            except OSError:
                sleep(1)
        else:
            raise TimeoutError(f"Backend did not become ready before timeout")
        # Execute test module
        subprocess.run(
            [sys.executable, "-m", "tests.test_msmarco_sweep", "-v"],
            env=case_env,
            check=True,
        )
    finally:
        backend.terminate()
        backend.wait()


def run(sweep: str, *, dry_run: bool = False) -> None:
    cases = SWEEPS[sweep]
    for index, overrides in enumerate(cases, start=1):
        case = {**DEFAULT_CASE, **overrides}
        # Print
        print(f"\n{sweep} case {index}/{len(cases)}", flush=True)
        print(case, flush=True)
        if dry_run:
            continue

        case_env = os.environ.copy()
        # Swap env vars
        case_env["QDRANT_VECTOR_LENGTH"] = str(case["qdrant_vector_len"])
        case_env["QUERY_AMOUNT"] = str(case["query_amount"])
        case_env["POINT_LIMIT"] = str(case["point_limit"])
        case_env["SEARCH_METHOD"] = case["search_method"]

        case_env["EMBEDDING_CHUNK_LIMIT"] = str(case["embedding_chunk_limit"])
        case_env["EMBEDDING_OVERLAP"] = str(case["embedding_overlap"])

        case_env["RERANK"] = case["rerank"]
        case_env["RERANKER_CHUNK_LIMIT"] = str(case["reranker_chunk_limit"])
        case_env["RERANKER_OVERLAP"] = str(case["reranker_overlap"])
        # Model vars
        case_env["EMBEDDING_MODEL"] = case["embedding_model"]
        case_env["RERANKER_MODEL"] = case["reranker_model"]
        case_env["AI_MODEL"] = case["ai_model"]
        # Prepare or reuse the benchmark databases, then poll and run the test.
        run_with_cached_index(case_env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run one MS MARCO benchmark sweep.")
    parser.add_argument("sweep", nargs="?", choices=tuple(SWEEPS), default="smoke")
    parser.add_argument("--dry-run", action="store_true", help="Print cases without starting the backend.")
    args = parser.parse_args()
    run(args.sweep, dry_run=args.dry_run)

