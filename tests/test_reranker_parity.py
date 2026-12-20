"""Compare the two reranking paths on the same model, without indexing notes."""

import unittest

import numpy as np

from app.services.reranking import RerankingService


class RerankerParityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = RerankingService()
        # Trigger lazy loading once so both paths use the same weights and device.
        cls.service.rerank("warmup", ["warmup"])
        cls.model = cls.service.reranker_model

    def assert_scores_match(self, query, notes):
        legacy = self.service._old_rerank(query, notes)
        current = self.service.rerank(query, notes)
        self.assertEqual(current.shape, (len(notes),))
        self.assertTrue(np.isfinite(current).all())
        np.testing.assert_allclose(current, legacy, rtol=1e-5, atol=1e-6)

    def test_empty_candidates(self):
        self.assertEqual(self.service._old_rerank("query", []), [])
        self.assertEqual(self.service.rerank("query", []), [])

    def test_scores_in_candidate_order_across_batches(self):
        # 32 candidates in the first batch and one in the last.
        notes = [
            f"Note {i}: " + ("Retry with the same payment key." if i % 2 else "Water the plants.")
            for i in range(33)
        ]
        self.assert_scores_match("How do I avoid a duplicate charge?", notes)

    def test_exact_fit_and_one_token_overflow(self):
        query = "How do I retry a payment?"
        notes = ["Use the same idempotency key when retrying a payment."]
        pair = self.model.tokenizer(query, notes[0], truncation=False, add_special_tokens=True)
        length = len(pair["input_ids"])
        self.assertLessEqual(length, self.model.max_length)
        self.addCleanup(setattr, self.model, "max_length", self.model.max_length)

        self.model.max_length = length
        self.assert_scores_match(query, notes)

        # Observe what reaches the actual transformer, including any truncation.
        self.model.max_length = length - 1
        input_lengths = []

        def record_length(module, args, kwargs):
            input_lengths.append(kwargs["input_ids"].shape[1])

        hook = self.model.model.register_forward_pre_hook(record_length, with_kwargs=True)
        self.addCleanup(hook.remove)
        legacy = self.service._old_rerank(query, notes)
        self.assertTrue(np.isfinite(legacy).all())
        self.assertEqual(input_lengths, [length - 1])

        input_lengths.clear()
        with self.assertRaisesRegex(ValueError, "Reranker input exceeds model capacity") as error:
            self.service.rerank(query, notes)
        self.assertIn(f"maximum tokens: {length - 1}", str(error.exception))
        self.assertIn(f"received: {length}", str(error.exception))
        self.assertEqual(input_lengths, [], "Overflow should fail before inference")


if __name__ == "__main__":
    unittest.main()
