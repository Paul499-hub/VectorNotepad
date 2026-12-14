"""Identify the embedder behind an existing xAFS index before starting the backend."""

import json
import os
from pathlib import Path
from time import monotonic, sleep
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen

from tests.msmarco_cache import read_cache, write_cache


def identify_legacy_index():
    manifest_path = (
        Path(__file__).parent / ".cache" / "xafs" / os.environ["XAFS_NOTEBOOK"]
        / f"{Path(os.environ['SQLITE_DB_PATH']).stem}.json"
    )
    manifest = read_cache(manifest_path)
    if not manifest or not manifest.get("index_key"):
        raise ValueError(f"Missing legacy index manifest at {manifest_path}")

    base_url = f"http://{os.environ['QDRANT_HOST']}:{os.environ['QDRANT_PORT']}/collections"

    def get_result(url):
        with urlopen(url, timeout=2) as response:
            return json.load(response)["result"]

    deadline = monotonic() + 30
    while True:
        try:
            collections = get_result(base_url)["collections"]
            break
        except (URLError, TimeoutError):
            if monotonic() >= deadline:
                raise
            sleep(1)

    profiles = []
    for collection in collections:
        collection_name = collection["name"]
        info = get_result(f"{base_url}/{quote(collection_name, safe='')}")
        config = info["config"]
        model = (config.get("metadata") or {}).get("embedding_model")
        vector_size = config["params"]["vectors"].get("size")
        if info["points_count"] and model and vector_size:
            profiles.append({
                "embedding_model": model,
                "vector_size": vector_size,
                "collection_name": collection_name,
            })

    if len(profiles) != 1:
        raise ValueError("Could not identify a unique model for the legacy xAFS index.")
    manifest["profile"] = profiles[0]
    write_cache(manifest_path, manifest)
    print(f"Found existing xAFS index for {profiles[0]['embedding_model']}")


if __name__ == "__main__":
    identify_legacy_index()
