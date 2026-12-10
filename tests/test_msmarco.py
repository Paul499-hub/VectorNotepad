import json
import os
import unittest
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import tests.reusable as reusable

# -------- LAUNCH
# (CPU) .\run_test.ps1 test_msmarco
# (GPU) .\run_test.ps1 test_msmarco -Mode gpu
#
# ====== DOWN
# run_test.ps1 stops the test stack after the test finishes.

DATASET_DIR = Path(__file__).parent / "datasets" / "msmarco"
QREL_LIMIT = 1024
POINT_LIMIT = 128
RERANK = False


def read_selected_rows(path, wanted_ids):
    rows = {}
    with path.open(encoding="utf-8") as file:
        for line in file:
            row_id, text = line.rstrip("\n").split("\t", 1)
            if row_id in wanted_ids:
                rows.setdefault(row_id, text)
                if len(rows) == len(wanted_ids):
                    break
    return rows


class MsmarcoTest(unittest.TestCase):
    def test_msmarco(self):
        qrels_path = DATASET_DIR / "qrels.dev.small.tsv"
        queries_path = DATASET_DIR / "queries.dev.small.tsv"
        collection_path = DATASET_DIR / "collection.tsv"
        for path in (qrels_path, queries_path, collection_path):
            if not path.is_file():
                self.skipTest(f"Missing MS MARCO dataset file: {path}")

        self.assertEqual(
            reusable.request("GET", "/sqlite/count_notes"), 0,
            "Use an empty test notebook for the MS MARCO sample.",
        )

        relevant_passages = {}
        with qrels_path.open(encoding="utf-8") as file:
            for line in islice(file, QREL_LIMIT):
                query_id, _, passage_id, relevance = line.split()
                if int(relevance) > 0:
                    relevant_passages.setdefault(query_id, set()).add(passage_id)
        self.assertTrue(relevant_passages, "The sample must contain relevant passages.")

        queries = read_selected_rows(queries_path, relevant_passages.keys())
        passage_ids = set().union(*relevant_passages.values())
        passages = read_selected_rows(collection_path, passage_ids)
        self.assertEqual(queries.keys(), relevant_passages.keys())
        self.assertEqual(passages.keys(), passage_ids)

        passage_by_note_id = {}
        for passage_id, text in passages.items():
            saved = reusable.create_test_note_chunks(self, text)
            passage_by_note_id[saved["id"]] = passage_id

        rows = []
        for query_id, expected_ids in relevant_passages.items():
            started = perf_counter()
            results = reusable.request("POST", "/storage/similarity_search_chunks_batched", {
                "text": queries[query_id],
                "point_limit": POINT_LIMIT,
                "rerank": RERANK,
            })
            elapsed_ms = (perf_counter() - started) * 1000
            ranked_ids = [passage_by_note_id[hit["id"]] for hit in results]
            rank = next((rank for rank, pid in enumerate(ranked_ids, 1) if pid in expected_ids), None)
            rows.append({
                "query_id": query_id,
                "query": queries[query_id],
                "expected_passage_ids": " ".join(sorted(expected_ids)),
                "first_result": ranked_ids[0] if ranked_ids else None,
                "first_relevant_rank": rank,
                "hit_at_1": int(rank == 1),
                "hit_at_3": int(rank is not None and rank <= 3),
                "reciprocal_rank": 1 / rank if rank is not None else 0,
                "elapsed_ms": elapsed_ms,
            })

        summary = {
            "search_method": "vector",
            "embedding_model": os.getenv("EMBEDDING_MODEL"),
            "reranker_model": os.getenv("RERANKER_MODEL") if RERANK else None,
            "rerank": RERANK,
            "qrel_limit": QREL_LIMIT,
            "point_limit": POINT_LIMIT,
            "query_count": len(rows),
            "passage_count": len(passages),
            "hit_at_1": mean(row["hit_at_1"] for row in rows),
            "hit_at_3": mean(row["hit_at_3"] for row in rows),
            "mrr": mean(row["reciprocal_rank"] for row in rows),
            "median_elapsed_ms": median(row["elapsed_ms"] for row in rows),
        }
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        csv_path = reusable.write_results_csv(
            "results.csv", rows, run_folder=f"msmarco_single_{timestamp}"
        )
        with csv_path.with_name("metadata.json").open("x", encoding="utf-8") as file:
            json.dump(summary, file, indent=2)
            file.write("\n")

        print(
            f"Hit@1: {summary['hit_at_1']:.3f} | Hit@3: {summary['hit_at_3']:.3f} | "
            f"MRR: {summary['mrr']:.3f} | Median: {summary['median_elapsed_ms']:.1f} ms"
        )
        print(f"Saved results to {csv_path.parent}", flush=True)


if __name__ == "__main__":
    unittest.main()
