import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


TESTS_DIR = Path(__file__).resolve().parent
DATASET_DIR = TESTS_DIR / "datasets" / "msmarco"
CACHE_DIR = TESTS_DIR / ".cache" / "msmarco"
QUERIES_PATH = DATASET_DIR / "queries.dev.small.tsv"
QRELS_PATH = DATASET_DIR / "qrels.dev.small.tsv"
COLLECTION_PATH = DATASET_DIR / "collection.tsv"

# Bump these when the corresponding preparation logic changes.
DATASET_CACHE_VERSION = 1
INDEX_CACHE_VERSION = 1


def cache_key(parts) -> str:
    data = json.dumps(parts, sort_keys=True).encode("utf-8")
    return hashlib.sha256(data).hexdigest()[:32]


def dataset_cache_key(query_amount: str) -> str:
    files = []
    for path in (QUERIES_PATH, QRELS_PATH, COLLECTION_PATH):
        stat = path.stat()
        files.append([str(path.resolve()), stat.st_size, stat.st_mtime_ns])
    return cache_key([DATASET_CACHE_VERSION, files, int(query_amount)])


def read_cache(path: Path) -> dict | None:
    try:
        with path.open(encoding="utf-8") as file:
            data = json.load(file)
    except (FileNotFoundError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_cache(path: Path, data: dict, *, indent: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as file:
        temp_path = Path(file.name)
    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=indent)
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)
