from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import unittest
import sqlite3
import json
import os
import re
# Modules
from tests.msmarco_cache import cache_key, read_cache, write_cache
from tests.xafs_report import write_report
from tests import reusable


# -------- LAUNCH
# .\run_test.ps1 test_xafs
# .\run_test.ps1 test_xafs -Mode gpu
# .\run_test.ps1 test_xafs -XafsNotebook dp_006
# .\run_test.ps1 test_xafs -XafsPooled
# .\run_test.ps1 test_xafs -XafsNotebook dp_003 -Embedder 'BAAI/bge-base-en-v1.5'
# .\run_test.ps1 test_xafs -XafsNotebook dp_003 -AllEmbedders
# .\run_test.ps1 test_xafs -Rerank
# .\run_test.ps1 test_xafs -Mode gpu -XafsPooled -AllEmbedders -Rerank -PointLimit 30
# Add -ResetData to rebuild the selected notebook and embedder indexes from scratch.

# ====== DOWN
# run_test.ps1 stops the stack and keeps the xAFS test data for the next run.

# The selected notebook's documents are cached as notes for each embedding configuration.

xafs_dir = Path(__file__).parent / "datasets" / "xafs"
reset_message = "The cached xAFS notebook no longer matches. Rerun with -ResetData to rebuild it."


def read_saved_notes(db_path):
    with closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)) as db:
        return db.execute("SELECT id, text, status FROM notes ORDER BY id").fetchall()


def count_vectors_by_note(client, collection_name):
    counts = Counter()
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection_name,
            offset=offset,
            limit=256,
            with_payload=["sqlite_note_id"],
            with_vectors=False,
        )
        counts.update((point.payload or {}).get("sqlite_note_id") for point in points)
        if offset is None:
            return counts


def save_results(run):
    filename = os.getenv("XAFS_RESULTS_FILE")
    if filename is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        filename = f"xafs_{run['mode']}_{timestamp}.json"
    if not re.fullmatch(r"xafs_(cpu|gpu)_[0-9]{8}T[0-9]+Z\.json", filename):
        raise ValueError(f"Invalid xAFS results filename: {filename!r}")
    path = Path(__file__).parent / "log" / filename
    try:
        results = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        results = {"runs": []}
    results["runs"].append(run)
    write_cache(path, results, indent=2)
    print(f"Saved xAFS metrics to {path}", flush=True)
    report = write_report(path)
    print(f"Open tests/log/{report.name}", flush=True)


class XAFSTest(unittest.TestCase):
    def restore_index(self, index_path, notes, profile, chunk_config, saved_notes, vector_counts):
        settings_key = cache_key([1, profile, chunk_config])
        manifest = read_cache(index_path) if saved_notes else None
        indexed_files = (manifest or {}).get("files", {})
        if saved_notes:
            self.assertIsNotNone(manifest, reset_message)
            if "settings_key" in manifest:
                self.assertEqual(manifest["settings_key"], settings_key, reset_message)
            else:
                # The old key included the full corpus. A completed legacy index can
                # also be adopted after new files have been added to the notebook.
                old_settings = [profile["embedding_model"], profile["vector_size"],
                                profile["collection_name"], chunk_config]
                self.assertTrue(indexed_files.keys() <= notes.keys(), reset_message)
                old_notes = {filename: notes[filename] for filename in indexed_files}
                self.assertIn(manifest.get("index_key"), {
                    cache_key([1, notes, *old_settings]),
                    cache_key([1, old_notes, *old_settings]),
                }, reset_message)

        stored_text = {note_id: text for note_id, text, status in saved_notes if status == "ready"}
        self.assertEqual(set(vector_counts), {row[0] for row in saved_notes}, reset_message)
        self.assertEqual(len(stored_text), len(saved_notes), reset_message)
        self.assertLessEqual(len(saved_notes), len(notes), reset_message)
        mapped_ids = set()
        for filename, entry in indexed_files.items():
            note_id = entry["note_id"]
            self.assertIn(filename, notes, reset_message)
            self.assertIn(note_id, stored_text, reset_message)
            self.assertNotIn(note_id, mapped_ids, reset_message)
            self.assertTrue(stored_text[note_id] == notes[filename], reset_message)
            self.assertEqual(entry["total_chunks"], vector_counts[note_id], reset_message)
            mapped_ids.add(note_id)

        # A completed save can survive an interruption just before its checkpoint.
        # Match the saved text so new file names can sort before already indexed files.
        if len(mapped_ids) < len(saved_notes):
            unmapped_files = defaultdict(list)
            for filename in reversed(notes):
                if filename not in indexed_files:
                    unmapped_files[notes[filename]].append(filename)
            for note_id, text in stored_text.items():
                if note_id not in mapped_ids:
                    self.assertTrue(unmapped_files[text], reset_message)
                    filename = unmapped_files[text].pop()
                    indexed_files[filename] = {"note_id": note_id, "total_chunks": vector_counts[note_id]}

        return {"settings_key": settings_key, "profile": profile, "files": indexed_files}

    def load_dataset(self, notebook_name):
        pooled = notebook_name == "pooled"
        notebooks = [xafs_dir / notebook_name]
        if pooled:
            notebooks = sorted(
                path for path in xafs_dir.iterdir()
                if path.is_dir() and re.fullmatch(r"dp_[0-9]{3}", path.name)
            )
        self.assertTrue(notebooks, "No xAFS notebooks found.")
        notes = {}
        questions = []
        for notebook in notebooks:
            prefix = f"{notebook.name}/" if pooled else ""
            notebook_notes = {
                prefix + file.relative_to(notebook).as_posix(): file.read_text(encoding="utf-8")
                for file in sorted((notebook / "data").rglob("*"))
                if file.is_file()
            }
            self.assertTrue(notebook_notes, f"No documents found in {notebook.name}.")
            notes.update(notebook_notes)
            notebook_questions = json.loads((notebook / "question.json").read_text(encoding="utf-8"))
            self.assertTrue(notebook_questions, f"No queries found in {notebook.name}.")
            for question in notebook_questions:
                question_id = prefix + question["id"]
                gold_files = [prefix + filename for filename in question["gold_file_ids"]]
                self.assertTrue(gold_files, question_id)
                for filename in gold_files:
                    self.assertIn(filename, notebook_notes, question_id)
                questions.append({**question, "id": question_id, "gold_file_ids": gold_files})
        return notes, questions

    def test_xafs(self):
        notebook_name = os.getenv("XAFS_NOTEBOOK")
        if notebook_name is None:
            self.skipTest("Use run_test.ps1 test_xafs to run against the dedicated xAFS notebook.")
        self.assertRegex(notebook_name, r"\A(?:dp_[0-9]{3}|pooled)\Z")
        point_limit = int(os.getenv("XAFS_POINT_LIMIT", "150"))
        self.assertTrue(0 < point_limit < 99999, "XAFS_POINT_LIMIT must be between 1 and 99998.")
        model = os.environ["EMBEDDING_MODEL"]
        vector_size = int(os.environ["QDRANT_VECTOR_LENGTH"])
        collection_name = os.getenv("QDRANT_COLLECTION_NAME", "notes")
        profile = {"embedding_model": model, "vector_size": vector_size, "collection_name": collection_name}
        profile_key = sha256(f"{model}\n{vector_size}\n{collection_name}".encode("utf-8")).hexdigest()[:24]
        suffixes = [f"_{notebook_name}_{profile_key}"]
        if notebook_name != "pooled":
            suffixes.append("" if notebook_name == "dp_005" else f"_{notebook_name}")
        db_path = os.environ.get("SQLITE_DB_PATH")
        self.assertIn(db_path, {
            f"data/venote_{mode}_xafs{suffix}_test.db"
            for mode in ("cpu", "gpu")
            for suffix in suffixes
        }, "Use the dedicated database for the selected xAFS notebook.")

        from qdrant_client import QdrantClient

        notes, questions = self.load_dataset(notebook_name)

        chunk_config = reusable.request("GET", "/embed/vector_chunk_config")
        index_path = Path(__file__).parent / ".cache" / "xafs" / notebook_name / f"{Path(db_path).stem}.json"

        client = QdrantClient(host=os.environ["QDRANT_HOST"], port=int(os.environ["QDRANT_PORT"]))
        self.addCleanup(client.close)
        collection = client.get_collection(collection_name)
        self.assertEqual(collection.config.params.vectors.size, vector_size, reset_message)
        self.assertEqual((collection.config.metadata or {}).get("embedding_model"), model, reset_message)

        saved_notes = read_saved_notes(Path(__file__).resolve().parents[1] / "app" / db_path)
        vector_counts = count_vectors_by_note(client, collection_name)
        manifest = self.restore_index(index_path, notes, profile, chunk_config, saved_notes, vector_counts)
        indexed_files = manifest["files"]
        write_cache(index_path, manifest)

        if indexed_files:
            print(f"Reusing {len(indexed_files)}/{len(notes)} indexed xAFS notes", flush=True)
        for filename, text in notes.items():
            if filename in indexed_files:
                continue
            saved = reusable.request("POST", "/storage/save_note_chunks", {"text": text}, timeout=120)
            indexed_files[filename] = {"note_id": saved["id"], "total_chunks": saved["last_chunk_idx"] or 1}
            write_cache(index_path, manifest)
            print(f"Indexed {len(indexed_files)}/{len(notes)} xAFS notes", flush=True)

        note_ids_by_file = {filename: entry["note_id"] for filename, entry in indexed_files.items()}
        answer_documents = {filename for question in questions for filename in question["gold_file_ids"]}
        total_chunks = client.count(collection_name=collection_name, exact=True).count
        self.assertEqual(total_chunks, sum(entry["total_chunks"] for entry in indexed_files.values()), reset_message)
        print(
            f"xAFS {notebook_name} ready | Queries: {len(questions)} | Answer documents: {len(answer_documents)} | "
            f"SQLite notes: {len(note_ids_by_file)} | Total Qdrant chunks: {total_chunks}",
            flush=True,
        )

        # Load and rank questions
        include_reranking = os.getenv("XAFS_RERANK", "false") == "true"
        reranker_model = os.getenv("RERANKER_MODEL", "unset")
        print(f"Embedding model: {model} | Vector dimensions: {vector_size} | Point limit: {point_limit}")
        print(f"Embedding chunks: {chunk_config['chunk_limit']} tokens | Overlap: {chunk_config['chunk_overlap']} tokens")
        print(f"Reranking cases: {'included' if include_reranking else 'off'} | Configured reranker: {reranker_model}")
        methods = ["Vector", "BM25", "Hybrid"]
        if include_reranking:
            methods.extend(["Vector + Rerank", "Hybrid + Rerank"])
        query_metrics = []
        print("Query | Expected note IDs | " + " | ".join(f"{method} Recall@5" for method in methods))

        for question in questions:
            expected_ids = {note_ids_by_file[filename] for filename in question["gold_file_ids"]}
            vector_results = reusable.request(
                "POST",
                "/storage/similarity_search_chunks_batched",
                {"text": question["prompt"], "point_limit": point_limit, "rerank": False},
            )
            bm25_results = reusable.request(
                "POST",
                "/sqlite/search_fts_bm25",
                {"text": question["prompt"], "limit": 50},
            )
            hybrid_results = reusable.request(
                "POST",
                "/rrf/fuse",
                {"vec_resp": vector_results, "bm25_resp": bm25_results},
            )
            results_by_method = {"Vector": vector_results, "BM25": bm25_results, "Hybrid": hybrid_results}
            if include_reranking:
                reranked_vector_results = reusable.request(
                    "POST",
                    "/storage/similarity_search_chunks_batched",
                    {"text": question["prompt"], "point_limit": point_limit, "rerank": True},
                    timeout=600,
                )
                results_by_method["Vector + Rerank"] = reranked_vector_results
                results_by_method["Hybrid + Rerank"] = reusable.request(
                    "POST",
                    "/rrf/fuse",
                    {"vec_resp": reranked_vector_results, "bm25_resp": bm25_results},
                )

            method_metrics = {}
            for method, results in results_by_method.items():
                retrieved_ids = {note["id"] for note in results[:5]}
                scores = {"recall_at_5": len(retrieved_ids & expected_ids) / len(expected_ids)}
                if len(expected_ids) == 1:
                    scores["rank"] = next(
                        (rank for rank, note in enumerate(results, start=1) if note["id"] in expected_ids),
                        None,
                    )
                method_metrics[method] = scores

            sorted_ids = sorted(expected_ids)
            query_metrics.append({
                "id": question["id"],
                "expected_files": question["gold_file_ids"],
                "expected_note_ids": sorted_ids,
                "methods": method_metrics,
            })
            recalls = " | ".join(f"{method_metrics[method]['recall_at_5']:.3f}" for method in methods)
            print(f"{question['id']} | {sorted_ids} | {recalls}")

        summary = {}
        print(f"\nMethod | Recall@5 ({len(questions)} queries)")
        for method in methods:
            recall = sum(query["methods"][method]["recall_at_5"] for query in query_metrics) / len(questions)
            summary[method] = {"recall_at_5": recall}
            print(f"{method} | {recall:.3f}")

        single_note_queries = [query for query in query_metrics if len(query["expected_note_ids"]) == 1]
        single_note_count = len(single_note_queries)
        if single_note_count:
            print(f"\nSingle-note queries ({single_note_count}) | Hit@1 | Hit@3 | MRR")
            for method in methods:
                ranks = [query["methods"][method]["rank"] for query in single_note_queries]
                hits_at_1 = sum(rank == 1 for rank in ranks)
                hits_at_3 = sum(rank is not None and rank <= 3 for rank in ranks)
                mrr = sum(1 / rank for rank in ranks if rank is not None) / single_note_count
                summary[method].update({
                    "hits_at_1": hits_at_1,
                    "hits_at_3": hits_at_3,
                    "hit_at_1": hits_at_1 / single_note_count,
                    "hit_at_3": hits_at_3 / single_note_count,
                    "mrr": mrr,
                })
                print(f"{method} | {hits_at_1}/{single_note_count} | {hits_at_3}/{single_note_count} | {mrr:.3f}")

        save_results({
            "mode": Path(db_path).stem.split("_")[1],
            "notebook": notebook_name,
            **profile,
            **chunk_config,
            "point_limit": point_limit,
            "reranking_enabled": include_reranking,
            "reranker_model": reranker_model,
            "query_count": len(questions),
            "single_note_query_count": single_note_count,
            "answer_document_count": len(answer_documents),
            "sqlite_note_count": len(note_ids_by_file),
            "total_qdrant_chunks": total_chunks,
            "summary": summary,
            "queries": query_metrics,
        })


if __name__ == "__main__":
    unittest.main()
