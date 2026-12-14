import unittest
from unittest.mock import patch
from uuid import uuid4

# -------- LAUNCH (CPU)
# docker compose -f docker-compose.cpu.test.yml up -d qdrant
# docker compose -f docker-compose.cpu.test.yml run --rm --no-deps -T backend python3 -m tests.test_collection_dim_mismatch -v

# ====== DOWN (CPU)
# docker compose -f docker-compose.cpu.test.yml down


class QdrantCollectionDimensionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.ai_models.model_registry import embedding_model
        from app.core.config import settings
        from app.services.embedding import EmbeddingService
        from app.services.qdrant import QdrantService

        cls.settings = settings
        cls.model_dim = embedding_model.get_sentence_embedding_dimension()
        if cls.model_dim is None:
            raise AssertionError(f"Unknown embedding dimension for {settings.embedding_model}")
        cls.embedding_service = EmbeddingService()
        cls.qdrant_service_type = QdrantService

    def setUp(self):
        self.qdrant = self.qdrant_service_type(
            host=self.settings.qdrant_host,
            port=self.settings.qdrant_port,
            embedding_svc=self.embedding_service,
            collection_name=f"test_dimension_{uuid4().hex}",
        )
        self.addCleanup(self.qdrant.client.close)

    def create_collection(self, dimension: int, *, metadata: dict[str, str] | None = None):
        from qdrant_client.models import Distance, VectorParams

        name = self.qdrant.default_collection_name
        self.qdrant.client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
            metadata=metadata,
        )
        self.addCleanup(self.qdrant.client.delete_collection, name)

    def test_new_collection_matches_dimension_and_model(self):
        with patch.object(self.settings, "qdrant_vector_length", self.model_dim):
            self.qdrant.create_collection_default()
            self.addCleanup(self.qdrant.client.delete_collection, self.qdrant.default_collection_name)
            self.qdrant.validate_collection_dim()

    def test_existing_collection_with_wrong_dimension_reports_rebuild(self):
        collection_dim = self.model_dim + 1
        self.create_collection(collection_dim, metadata={"embedding_model": self.settings.embedding_model})
        with patch.object(self.settings, "qdrant_vector_length", self.model_dim):
            with self.assertRaisesRegex(ValueError, "Recreate the collection") as error:
                self.qdrant.validate_collection_dim()

        self.assertIn(f"uses {collection_dim} dimensions", str(error.exception))
        self.assertIn(f"produces {self.model_dim}", str(error.exception))

    def test_same_dimension_with_different_model_reports_rebuild(self):
        old_model = f"{self.settings.embedding_model}-old"
        self.create_collection(self.model_dim, metadata={"embedding_model": old_model})

        with patch.object(self.settings, "qdrant_vector_length", self.model_dim):
            self.qdrant.create_collection_default()
            with self.assertRaisesRegex(ValueError, "Recreate the collection") as error:
                self.qdrant.validate_collection_dim()

        self.assertIn(f"was built with '{old_model}'", str(error.exception))
        self.assertIn(f"active model is '{self.settings.embedding_model}'", str(error.exception))

    def test_collection_without_model_metadata_reports_rebuild(self):
        self.create_collection(self.model_dim)
        with patch.object(self.settings, "qdrant_vector_length", self.model_dim):
            with self.assertRaisesRegex(ValueError, "has no embedding model recorded"):
                self.qdrant.validate_collection_dim()

    def test_wrong_configured_dimension_reports_expected_setting(self):
        with patch.object(self.settings, "qdrant_vector_length", self.model_dim + 1):
            with self.assertRaisesRegex(ValueError, f"Set QDRANT_VECTOR_LENGTH={self.model_dim}"):
                self.qdrant.validate_collection_dim()


if __name__ == "__main__":
    unittest.main()
