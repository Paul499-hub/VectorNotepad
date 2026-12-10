import os
import unittest

import tests.reusable as reusable
from tests.test_similarity_search_quality import POINT_LIMIT, SearchQualityChecks

# -------- LAUNCH
# (CPU) .\run_test.ps1 test_vector_search_quality
# (GPU) .\run_test.ps1 test_vector_search_quality -Mode gpu
#



class VectorSearchLatencyQualityTest(SearchQualityChecks, unittest.TestCase):
    measure_latency = True

    def test_vector_search_latency_quality(self):
        embedding_model = os.environ["EMBEDDING_MODEL"]
        print(f"\nEmbedding model: {embedding_model}", flush=True)
        self.run_search_quality(
            folder_prefix="vector_search_quality",
            metadata={
                "search_method": "vector",
                "embedding_model": embedding_model,
                "rerank": False,
                "point_limit": POINT_LIMIT,
            },
        )

    def search(self, query):
        return reusable.request(
            "POST",
            "/storage/similarity_search_chunks",
            {"text": query, "point_limit": POINT_LIMIT, "rerank": False},
        )


if __name__ == "__main__":
    unittest.main()
