"""Time the production reranker directly on identical, prebuilt candidate texts.

GPU: docker compose -f docker-compose.test.yml run --rm --no-deps -T backend python3 -m tests.test_reranker_latency -v
CPU: use docker-compose.cpu.test.yml instead.
"""

import gc
import json
import unittest
from datetime import datetime, timezone
from statistics import median
from time import perf_counter
from unittest.mock import patch

import numpy as np
import torch

from app.core.config import settings
from app.services.reranking import RerankingService
from tests.latency_plot import write_latency_plot
from tests.reusable import write_results_csv
from tests.test_search_latency import NOTE_TEXTS, QUERY


# Add single-score CrossEncoder models here. Each gets its own fresh service.
RERANKERS = [
    "cross-encoder/ms-marco-MiniLM-L2-v2",
    "cross-encoder/ms-marco-MiniLM-L6-v2",
    "BAAI/bge-reranker-v2-m3",
]
CANDIDATE_COUNTS = (1, 5, 10, 20, 50, 100, 150, 200, 500)
REPEATS = 3


class RerankerLatencyTest(unittest.TestCase):
    def test_reranker_latency(self):
        self.assertTrue(RERANKERS)
        self.assertEqual(len(RERANKERS), len(set(RERANKERS)), "Duplicate reranker name")
        # One text per query-candidate pair. No embedding, retrieval or chunking.
        candidates = [
            f"# Candidate {i + 1}\n\n{NOTE_TEXTS[i % len(NOTE_TEXTS)]}"
            for i in range(max(CANDIDATE_COUNTS))
        ]
        device = torch.cuda.get_device_name() if torch.cuda.is_available() else "CPU"
        rows = [{"candidates": n} for n in CANDIDATE_COUNTS]
        print(f"\nDevice: {device} | Median of {REPEATS} calls per size", flush=True)

        for name in RERANKERS:
            print(f"\nReranker: {name}", flush=True)
            with patch.object(settings, "reranker_model", name):
                service = RerankingService()
                for row in rows:
                    batch = candidates[:row["candidates"]]
                    service.rerank(QUERY, batch)  # Exclude model load and per-size warm-up.
                    samples = []
                    for _ in range(REPEATS):
                        start = perf_counter()
                        scores = service.rerank(QUERY, batch)
                        # The service returns CPU NumPy scores, so GPU work is complete.
                        samples.append((perf_counter() - start) * 1000)
                        self.assertEqual(scores.shape, (len(batch),))
                        self.assertTrue(np.isfinite(scores).all())
                    row[name] = round(median(samples), 3)
                    print(f"{len(batch):>4} candidates | {row[name]:.2f} ms", flush=True)
                del service
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path = write_results_csv("results.csv", rows, run_folder=f"reranker_latency_{timestamp}")
        metadata = {
            "reranker_models": RERANKERS,
            "device": device,
            "query": QUERY,
            "repeats": REPEATS,
            "metric": "median_ms",
        }
        path.with_name("metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        plot = write_latency_plot(path.parent)
        print(f"Open tests/log/{plot.parent.name}/{plot.name}", flush=True)


if __name__ == "__main__":
    unittest.main()
