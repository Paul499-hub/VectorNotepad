import json
import os
import unittest
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import product
from statistics import mean, median
from time import perf_counter
from urllib.error import HTTPError

import tests.reusable as reusable
from tests.data.vector_chunking_notes import NOTES, QUERIES

# -------- LAUNCH
# (CPU) .\run_test.ps1 test_vector_chunking
# (GPU) .\run_test.ps1 test_vector_chunking -Mode gpu
#
# ====== DOWN
# run_test.ps1 stops the test stack after the test finishes.

CHUNK_LIMITS = (64, 128, 256, 512)
CHUNK_OVERLAPS = (0, 16, 32, 64)
POINT_LIMIT = 512


def set_chunk_limit(limit):
    # A previous case may have left an overlap larger than the next limit allows.
    reusable.request("POST", "/embed/update_vec_chunk_overlap/0")
    return reusable.request("POST", f"/embed/update_vec_chunk_limit/{limit}")


def search(query):
    return reusable.request("POST", "/storage/similarity_search_chunks_batched", {
        "text": query,
        "point_limit": POINT_LIMIT,
        "rerank": False,
    })


class VectorChunkingTest(unittest.TestCase):
    def test_vector_chunking(self):
        notes, queries = NOTES, QUERIES
        embedding_model = os.environ["EMBEDDING_MODEL"]
        print(f"\nEmbedding model: {embedding_model}", flush=True)
        word_counts = [len(text.split()) for text in notes.values()]
        print(
            f"Dataset: {len(notes)} notes ({min(word_counts)}–{max(word_counts)} words), "
            f"{len(queries)} queries",
            flush=True,
        )
        self.assertEqual(reusable.request("GET", "/sqlite/count_notes"), 0,
                         "Run the chunking sweep against an empty test notebook.")
        initial = reusable.request("GET", "/embed/vector_chunk_config")

        rows = []
        try:
            for requested_limit, overlap in product(CHUNK_LIMITS, CHUNK_OVERLAPS):
                row = self.run_case(requested_limit, overlap, notes, queries)
                rows.append(row)
                limit = row["effective_chunk_limit"]
                label = f"Limit {requested_limit} → {limit} tokens | Overlap {overlap}"
                if row["status"] == "skipped":
                    print(f"{label} | Skipped: {row['detail']}", flush=True)
                else:
                    print(
                        f"{label} | {row['total_chunks']} chunks | "
                        f"Indexing {row['indexing_ms']:.1f} ms | "
                        f"Median search {row['median_search_ms']:.1f} ms | MRR {row['mrr']:.3f} "
                        f"(single section {row['mrr_single_section']:.3f}, "
                        f"cross-section {row['mrr_cross_section']:.3f})",
                        flush=True,
                    )
        finally:
            set_chunk_limit(initial["chunk_limit"])
            reusable.request("POST", f"/embed/update_vec_chunk_overlap/{initial['chunk_overlap']}")

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        csv_path = reusable.write_results_csv(
            "results.csv", rows, run_folder=f"vector_chunking_{timestamp}"
        )
        metadata = {
            "dataset": "vector_chunking_notes",
            "embedding_model": embedding_model,
            "qdrant_vector_length": int(os.environ["QDRANT_VECTOR_LENGTH"]),
            "chunk_limits": CHUNK_LIMITS,
            "chunk_overlaps": CHUNK_OVERLAPS,
            "note_count": len(notes),
            "note_word_count_range": [min(word_counts), max(word_counts)],
            "query_count": len(queries),
            "queries_by_scope": dict(Counter(scope for _, _, scope in queries)),
            "point_limit": POINT_LIMIT,
            "rerank": False,
        }
        with csv_path.with_name("metadata.json").open("x", encoding="utf-8") as file:
            json.dump(metadata, file, indent=2)
            file.write("\n")
        print(f"Saved results to {csv_path.parent}", flush=True)
        self.assertTrue(any(row["status"] == "ok" for row in rows), "No valid chunk settings.")

    def run_case(self, requested_limit, overlap, notes, queries):
        effective_limit = set_chunk_limit(requested_limit)
        row = {
            "requested_chunk_limit": requested_limit,
            "effective_chunk_limit": effective_limit,
            "chunk_overlap": overlap,
            "status": "ok",
            "detail": "",
            "total_chunks": None,
            "indexing_ms": None,
            "median_search_ms": None,
            "hit_at_1": None,
            "hit_at_3": None,
            "mrr": None,
            "mrr_single_section": None,
            "mrr_cross_section": None,
        }
        try:
            reusable.request("POST", f"/embed/update_vec_chunk_overlap/{overlap}")
        except HTTPError as error:
            if error.code != 400:
                raise
            row["status"] = "skipped"
            row["detail"] = error.__notes__[0] if getattr(error, "__notes__", None) else str(error)
            return row

        try:
            row.update(self.measure_case(notes, queries))
        finally:
            self.assertTrue(self.doCleanups(), "Failed to clean up notes for this chunk configuration.")
        return row

    def measure_case(self, notes, queries):
        note_labels = {}
        total_chunks = 0
        start = perf_counter()
        for label, text in notes.items():
            saved = reusable.create_test_note_chunks(self, text, timeout=180)
            note_labels[saved["id"]] = label
            total_chunks += saved["last_chunk_idx"] or 1
        indexing_ms = (perf_counter() - start) * 1000

        self.assertLessEqual(
            total_chunks, POINT_LIMIT,
            "Increase POINT_LIMIT so the sweep can compare all chunks for every setting.",
        )
        search(queries[0][0])  # Warm up search for this index.
        ranks = []
        reciprocal_ranks = defaultdict(list)
        timings_ms = []
        for query, expected, scope in queries:
            start = perf_counter()
            results = search(query)
            timings_ms.append((perf_counter() - start) * 1000)
            labels = [note_labels[note["id"]] for note in results]
            rank = labels.index(expected) + 1 if expected in labels else None
            ranks.append(rank)
            reciprocal_ranks[scope].append(1 / rank if rank is not None else 0)

        return {
            "total_chunks": total_chunks,
            "indexing_ms": indexing_ms,
            "median_search_ms": median(timings_ms),
            "hit_at_1": mean(rank == 1 for rank in ranks),
            "hit_at_3": mean(rank is not None and rank <= 3 for rank in ranks),
            "mrr": mean(1 / rank if rank is not None else 0 for rank in ranks),
            "mrr_single_section": mean(reciprocal_ranks["single_section"]),
            "mrr_cross_section": mean(reciprocal_ranks["cross_section"]),
        }


if __name__ == "__main__":
    unittest.main()
