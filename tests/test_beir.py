r"""Benchmark VeNote on a local BEIR test split or NanoBEIR Parquet dataset.

From VN, run:
    .\run_test.ps1 test_beir -Mode cpu -Dataset NanoMSMARCO
    .\run_test.ps1 test_beir -Mode gpu -Dataset NanoMSMARCO
    .\run_test.ps1 test_beir -Mode gpu -Dataset NanoMSMARCO -AllEmbedders -Rerank -PointLimit 150

The index is specific to the dataset and embedding profile. Use -ResetData
to rebuild that index after changing chunk settings or the embedding pipeline.
"""
import json
import os
import unittest
from hashlib import sha256
from pathlib import Path
from statistics import mean

from tests.beir_report import save_report
from tests.msmarco_cache import cache_key, read_cache, write_cache
from tests.reusable import request
from tests.test_xafs import read_saved_notes, count_vectors_by_note

ROOT = Path(__file__).resolve().parent


def load_dataset(name):
    folder = ROOT / "datasets" / "beir" / name
    if (folder / "corpus.jsonl").is_file():
        from beir.datasets.data_loader import GenericDataLoader
        corpus, queries, labels = GenericDataLoader(str(folder)).load(split="test")
    else:
        import pyarrow.parquet as pq

        def rows(part):
            paths = sorted(p for p in (folder / part).glob("*.parquet")
                           if p.stem.lower().startswith(name + "-"))
            if not paths:
                raise FileNotFoundError(f"No {name} shards in {folder / part}")
            for path in paths:
                yield from pq.read_table(path).to_pylist()

        corpus = {str(r["_id"]): r for r in rows("corpus")}
        queries = {str(r["_id"]): r["text"] for r in rows("queries")}
        labels = {}
        for r in rows("qrels"):
            labels.setdefault(str(r["query-id"]), {})[str(r["corpus-id"])] = int(r.get("score", 1))

    notes = {doc: "\n".join(filter(None, [r.get("title"), r["text"]])).strip()
             for doc, r in corpus.items()}
    gold = {q: {doc: score for doc, score in docs.items() if score > 0}
            for q, docs in labels.items()}
    if not gold or not any(notes.values()):
        raise ValueError("Empty dataset or document")
    for q, docs in gold.items():
        if not queries.get(q) or not docs or not all(doc in notes for doc in docs):
            raise ValueError(f"Invalid query or relevance mapping for {q}")
    empty = [doc for doc, text in notes.items() if not text]
    for doc in empty:
        del notes[doc]
    print(f"Loaded {len(notes)} documents, {len(gold)} queries, {len(empty)} empty documents skipped", flush=True)
    return notes, queries, gold, empty


def search(text, limit, rerank):
    bm = request("POST", "/sqlite/search_fts_bm25", {"text": text, "limit": 50})
    results = {"BM25": bm}
    for enabled in ([False, True] if rerank else [False]):
        suffix = " + Rerank" if enabled else ""
        vec = request("POST", "/storage/similarity_search_chunks_batched",
                      {"text": text, "point_limit": limit, "rerank": enabled}, timeout=600)
        results["Vector" + suffix] = vec
        results["Hybrid" + suffix] = request("POST", "/rrf/fuse",
                                              {"vec_resp": vec, "bm25_resp": bm})
    return results


def evaluate(gold, rankings):
    from beir.retrieval.evaluation import EvaluateRetrieval

    # Use the final API order. The raw vector score can differ from the
    # reranked order, and RRF returns a different kind of score altogether.
    scores = {}
    first_ranks = []
    for query_id, relevant in gold.items():
        docs = rankings[query_id]
        scores[query_id] = {doc: 1.0 / rank for rank, doc in enumerate(docs, 1)}
        first = next((rank for rank, doc in enumerate(docs, 1) if doc in relevant), None)
        first_ranks.append(first)

    # Query and document IDs are separate namespaces in these QA datasets.
    ndcg, _, recall, _ = EvaluateRetrieval.evaluate(
        gold, scores, [5, 10], ignore_identical_ids=False
    )
    return {
        "NDCG@10": ndcg["NDCG@10"],
        "Recall@5": recall["Recall@5"],
        "Hit@1": mean(rank == 1 for rank in first_ranks),
        "Hit@3": mean(rank is not None and rank <= 3 for rank in first_ranks),
        "MRR": mean(1 / rank if rank else 0 for rank in first_ranks),
    }


class BeirTest(unittest.TestCase):
    def test_beir(self):
        name = os.getenv("BEIR_DATASET")
        if not name:
            self.skipTest("Run with run_test.ps1 test_beir -Dataset NAME")
        mode = os.environ["BEIR_MODE"]
        self.assertIn(mode, ("cpu", "gpu"))
        self.assertRegex(name, r"\A[a-z0-9][a-z0-9_-]*\Z")
        stamp = os.environ["BEIR_RUN"]
        self.assertRegex(stamp, r"\A[0-9]+T[0-9]+Z\Z")
        limit = int(os.environ["BEIR_LIMIT"])
        self.assertTrue(0 < limit < 99999)
        rerank = os.environ["BEIR_RERANK"] == "1"
        model = os.environ["EMBEDDING_MODEL"]
        size = int(os.environ["QDRANT_VECTOR_LENGTH"])
        collection = os.environ["QDRANT_COLLECTION_NAME"]
        key = sha256(f"{model}\n{size}\n{collection}".encode()).hexdigest()[:24]
        db = f"data/venote_{mode}_beir_{name}_{key}_test.db"
        self.assertEqual(os.environ["SQLITE_DB_PATH"], db)
        notes, queries, gold, empty = load_dataset(name)
        config = request("GET", "/embed/vector_chunk_config")
        ids, total_chunks = self.index(notes, db, collection, model, size, config)
        rankings = {}
        for i, q in enumerate(gold, 1):
            try:
                results = search(queries[q], limit, rerank)
            except Exception as exc:
                raise RuntimeError(f"BEIR {name}, query {q}, model {model}") from exc
            for method, rows in results.items():
                docs = [ids[row["id"]] for row in rows]
                self.assertEqual(len(docs), len(set(docs)), f"Duplicate results for {q}")
                rankings.setdefault(method, {})[q] = docs
            print(f"Query {i}/{len(gold)}", flush=True)

        summary = {method: evaluate(gold, results) for method, results in rankings.items()}
        print(json.dumps(summary, indent=2))
        save_report(ROOT / "log" / f"beir_{name}_{mode}_{stamp}.json", {
            "mode": mode,
            "dataset": name, "model": model, "limit": limit, "notes": len(notes),
            "reranker": os.environ["RERANKER_MODEL"] if rerank else None,
            "skipped_empty": empty, "chunk_config": config, "chunks": total_chunks,
            "vector_size": size, "gold": gold, "rankings": rankings, "summary": summary,
        })

    def index(self, notes, db, collection, model, size, config):
        from qdrant_client import QdrantClient

        client = QdrantClient(host=os.environ["QDRANT_HOST"], port=int(os.environ["QDRANT_PORT"]))
        self.addCleanup(client.close)
        details = client.get_collection(collection).config
        self.assertEqual(details.params.vectors.size, size)
        self.assertEqual((details.metadata or {}).get("embedding_model"), model)
        path = ROOT / ".cache" / "beir" / (Path(db).stem + ".json")
        settings = {"key": cache_key([1, model, size, collection, config, list(notes.items())])}
        saved = read_saved_notes(ROOT.parent / "app" / db)
        counts = count_vectors_by_note(client, collection)
        error = "Inconsistent BEIR index. Rebuild this dataset/model with -ResetData."
        if saved:
            previous = read_cache(path) or {}
            self.assertEqual(previous.get("key"), settings["key"], error)
            for note_id, expected in previous.get("chunks", {}).items():
                self.assertEqual(counts[int(note_id)], expected, error)
        self.assertLessEqual(len(saved), len(notes), error)
        self.assertTrue(set(counts) == {row[0] for row in saved}, error)

        # Only this test writes the dedicated database, in corpus order.
        ids = {}
        for doc, (note_id, text, status) in zip(notes, saved):
            self.assertTrue(status == "ready" and notes[doc] == text, error)
            ids[note_id] = doc
        settings["chunks"] = counts
        write_cache(path, settings)
        print(f"Reusing {len(ids)}/{len(notes)} documents", flush=True)
        for i, (doc, text) in enumerate(notes.items(), 1):
            if i <= len(saved):
                continue
            row = request("POST", "/storage/save_note_chunks", {"text": text}, timeout=600)
            ids[row["id"]] = doc
            counts[row["id"]] = row["last_chunk_idx"] or 1
            if i % 500 == 0 or i == len(notes):
                write_cache(path, settings)
            if i % 100 == 0 or i == len(notes):
                print(f"Indexed {i}/{len(notes)}", flush=True)
        self.assertEqual(len(ids), len(notes))
        self.assertEqual(client.count(collection_name=collection, exact=True).count, sum(counts.values()))
        return ids, sum(counts.values())


if __name__ == "__main__":
    unittest.main()
