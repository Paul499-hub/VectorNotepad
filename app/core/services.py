from app.services.reciprocal_ranking import ReciprocalRankingService
from app.services.reranking import RerankingService
from app.services.embedding import EmbeddingService
from app.services.storage import StorageService
from app.services.sqlite import SQLiteService
from app.services.qdrant import QdrantService
from app.services.ai import AIService
from app.core.config import settings

sqlite_svc = SQLiteService()
embedding_svc = EmbeddingService()
reranking_svc = RerankingService()
ai_svc = AIService()
qdrant_svc = QdrantService(
    embedding_svc=embedding_svc,
    host=settings.qdrant_host,
    port=settings.qdrant_port,
    collection_name=settings.qdrant_collection_name,
)
storage_svc = StorageService(
    qdrant_svc=qdrant_svc,
    sqlite_svc=sqlite_svc,
    reranking_svc=reranking_svc,
    ai_svc=ai_svc
)
rrf_svc = ReciprocalRankingService(sqlite_svc=sqlite_svc, storage_svc=storage_svc)
