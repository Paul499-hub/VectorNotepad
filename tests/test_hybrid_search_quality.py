import os
import unittest

import tests.reusable as reusable
from tests.test_bm25_search_quality import RESULT_LIMIT as BM25_LIMIT
from tests.test_similarity_search_quality import POINT_LIMIT, SearchQualityChecks

# -------- LAUNCH
# (CPU) .\run_test.ps1 test_hybrid_search_quality
# (GPU) .\run_test.ps1 test_hybrid_search_quality -Mode gpu
#
# ====== DOWN
# run_test.ps1 stops the test stack after the test finishes.


class HybridSearchQualityTest(SearchQualityChecks, unittest.TestCase):
    measure_latency = True

    def test_hybrid_search_quality(self):
        embedding_model = os.environ["EMBEDDING_MODEL"]
        print(f"\nSearch method: Vector + BM25 (RRF)\nEmbedding model: {embedding_model}", flush=True)
        self.run_search_quality(
            folder_prefix="hybrid_search_quality",
            metadata={
                "search_method": "hybrid",
                "fusion": "rrf",
                "embedding_model": embedding_model,
                "point_limit": POINT_LIMIT,
                "bm25_limit": BM25_LIMIT,
                "rerank": False,
            },
        )

    def search(self, query):
        vec_resp = reusable.request(
            "POST",
            "/storage/similarity_search_chunks_batched",
            {"text": query, "point_limit": POINT_LIMIT, "rerank": False},
        )
        bm25_resp = reusable.request(
            "POST", "/sqlite/search_fts_bm25", {"text": query, "limit": BM25_LIMIT}
        )
        return reusable.request(
            "POST", "/rrf/fuse", {"vec_resp": vec_resp, "bm25_resp": bm25_resp}
        )


if __name__ == "__main__":
    unittest.main()
