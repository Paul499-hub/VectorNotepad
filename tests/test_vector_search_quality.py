import os
import unittest

import tests.reusable as reusable
from tests.test_similarity_search_quality import POINT_LIMIT, SearchQualityChecks
from tests.vector_quality_report import write_report

# -------- LAUNCH
# (CPU) .\run_test.ps1 test_vector_search_quality
# (GPU) .\run_test.ps1 test_vector_search_quality -Mode gpu
#



class VectorSearchLatencyQualityTest(SearchQualityChecks, unittest.TestCase):
    measure_latency = True

    def test_vector_search_latency_quality(self):
        embedding_model = os.environ["EMBEDDING_MODEL"]
        print(f"\nEmbedding model: {embedding_model}", flush=True)
        run_dir = self.run_search_quality(
            folder_prefix="vector_search_quality",
            metadata={
                "search_method": "vector",
                "embedding_model": embedding_model,
                "rerank": False,
                "point_limit": POINT_LIMIT,
                "test_stack": {
                    "data/venote_gpu_test.db": "GPU",
                    "data/venote_cpu_test.db": "CPU",
                }.get(os.getenv("SQLITE_DB_PATH"), "Unknown"),
            },
        )
        report = write_report(run_dir)
        print(f"Open tests/log/{run_dir.name}/{report.name}", flush=True)

    def search(self, query):
        return reusable.request(
            "POST",
            "/storage/similarity_search_chunks_batched",
            {"text": query, "point_limit": POINT_LIMIT, "rerank": False},
        )


if __name__ == "__main__":
    unittest.main()
