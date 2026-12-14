from qdrant_client.models import Distance, VectorParams, PointStruct, FilterSelector, Filter, FieldCondition, MatchValue, PointIdsList
from qdrant_client import QdrantClient
from collections.abc import Iterator
import uuid
# Modules
from app.schemas.router import  IN_SimilaritySearchRequest
from app.ai_models.model_registry import embedding_model
from app.schemas.embedding import  F_EmbedTextOut
from app.services.embedding import EmbeddingService
from app.core.helpers import parse_into_markdown
from app.services.sqlite import SQLiteService
from app.core.config import settings


class QdrantService:
    def __init__(self, host:str, port:int, embedding_svc: EmbeddingService, collection_name: str = "notes"):
        self.client = QdrantClient(host=host, port=port)
        self.default_collection_name = collection_name
        self.test_collection_name = "test"
        self.embedding_svc = embedding_svc

    def create_collections(self, args_collection_names:list) -> None:
        # Get all collections in Qdrant currently
        collections = self.client.get_collections().collections
        c_names = [c.name for c in collections]
        # Check if given collection names exist, if not create
        for col in args_collection_names:
            if col not in c_names:
                self.client.create_collection(
                    collection_name=col,
                    vectors_config=VectorParams(size=4, distance=Distance.COSINE)
                )
    
    def create_collection_default(self) -> None:
        # Get all collections in Qdrant currently
        collections = self.client.get_collections().collections
        c_names = [c.name for c in collections]
        # Check if given collection name exist, if not create
        if self.default_collection_name not in c_names:
            self.client.create_collection(
                collection_name=self.default_collection_name,
                vectors_config=VectorParams(
                    size=settings.qdrant_vector_length,
                    distance=Distance.COSINE #COSINE DOT EUCLID MANHATTAN
                ),
                metadata={"embedding_model": settings.embedding_model}
            )
        return {"message": "ok"}

    # def create_collection_test(self) -> None:
    #     # Get all collections in Qdrant currently
    #     collections = self.client.get_collections().collections
    #     c_names = [c.name for c in collections]
    #     # Check if given collection name exist, if not create
    #     if self.test_collection_name not in c_names:
    #         self.client.create_collection(
    #             collection_name=self.test_collection_name,
    #             vectors_config=VectorParams(
    #                 size=settings.qdrant_vector_length,
    #                 distance=Distance.COSINE #COSINE DOT EUCLID MANHATTAN
    #             )
    #         )
    #     return {"message": "ok"}

    def get_collection_info(self) -> list[dict]:
        collections = self.client.get_collections().collections
        result = []
        for collection in collections:
            info = self.client.get_collection(collection.name)
            result.append({
                "name": collection.name,
                "vector_size": info.config.params.vectors.size,
                "distance": str(info.config.params.vectors.distance),
                "points_count": info.points_count,
            })
        return result

    def validate_emb_response_len(self, emb_resp: F_EmbedTextOut):
        if emb_resp.vector_size != settings.qdrant_vector_length:
            raise ValueError(
                f"Embedded vector len does not match qdrant collection's vector length",
                f"emb len: {emb_resp.vector_size}",
                f"qdrant len: {settings.qdrant_vector_length}"
            )

    def embed_text(self, text:str) -> F_EmbedTextOut:
        # E5 models were trained with "passage/query" prefixes
        text_to_embed = self.embedding_svc.passage_prefix + text
        emb_resp:F_EmbedTextOut = self.embedding_svc.embed_text(text=text_to_embed)
        self.validate_emb_response_len(emb_resp)
        return emb_resp, text_to_embed

    def store_vector(self, text:str, note_id:int) -> dict:
        emb, text_to_embed = self.embed_text(text)
        vector = emb.vector
        point_id = uuid.uuid4()
        # Insert vector
        self.client.upsert(
            collection_name = self.default_collection_name,
            points = [
                PointStruct(
                    id = point_id,
                    vector = vector,
                    payload={"sqlite_note_id":note_id}
                )
            ]
        )
        return {"point_id": point_id, "text_to_embed": text_to_embed}

    def similarity_search(self, payload: IN_SimilaritySearchRequest):
        """
        Gets up to (payload.args_limit) notes by embedding a `payload.text` into a vector using `settings.embedding_model`
        then matching that vector using cosine simmilarity to qdrant collection\n
        Returns list of dict where each dict contains:
        - `id` (Qdrant note id, unique)
        - `score` (matching score)
        - `sqlite_id` (SQLite note row id stored along the vector)
        - `text_to_embed` (Original text + optional 'query: ' depedning on embedding model used)
        - `char_start` (Original text starting idx for this point)
        - `char_end` (Original text end idx for this pont )
        """
        # E5 models were trained with "passage/query" prefixes
        text_to_embed = payload.text
        if settings.embedding_model == "intfloat/e5-large-v2":
            text_to_embed = f"query: {text_to_embed}"
        self.validate_collection_dim()
        emb_resp: F_EmbedTextOut = self.embedding_svc.embed_text(text=text_to_embed)
        self.validate_emb_response_len(emb_resp)
        vector = emb_resp.vector
        search_result = self.client.query_points(
            collection_name = self.default_collection_name,
            query = vector,
            limit = payload.point_limit,
        )
        return [
            {
                "id": s.id,
                "score": s.score,
                "sqlite_id":  s.payload.get("sqlite_note_id") if s.payload else None,
                "text_to_embed": text_to_embed,
                "char_start": s.payload.get("char_start"),
                "char_end": s.payload.get("char_end")
            }
            for s in search_result.points
        ]
    
    def delete_vector(self, note_id: int) -> dict:
        """
        Deletes all Qdrant points where `payload.sqlite_note_id` == `note_id` given here
        because many Qdrant points can share a reference to one original SQLite note
        """
        self.client.delete(
            collection_name=self.default_collection_name,
            points_selector=FilterSelector(
                filter=Filter(
                    must=[
                        FieldCondition(
                            key="sqlite_note_id",
                            match=MatchValue(value=note_id),
                        )
                    ]
                )
            ),
            wait=True,
        )
        return {"sqlite_note_id": note_id, "message": "ok"}

    def delete_vector_old(self, note_id:int) -> dict:
        self.client.delete(
            collection_name = self.default_collection_name,
            points_selector = PointIdsList(points=[note_id]),
        )
        return {"deleted_point_id": note_id}

    def clear_points(self):
        self.client.delete(
            collection_name=self.default_collection_name,
            points_selector=FilterSelector(
                filter=Filter()
            ),
            wait=True,
        )

    # ------------ CHUNKING 
    def embed_text_chunks(self, text:str) -> Iterator[F_EmbedTextOut]:
        """### Wrapper generator around `embedding_svc.embed_text_chunks` call
        takes care of input and output of ebbedding chunks
        """
        # E5 models were trained with "passage/query" prefixes
        prefix = self.embedding_svc.passage_prefix
        #emb_resp:F_EmbedTextOut = self.embedding_svc.embed_text_chunks(text=text_to_embed)
        for emb_resp in self.embedding_svc.embed_text_chunks(text=text, prefix=prefix ):
            self.validate_emb_response_len(emb_resp) # Check if length matched collection
            yield emb_resp

    def store_vector_chunks(self, text:str, note_id:int) -> dict:
        #emb, text_to_embed = self.embed_text_chunks(text)
        last_chunk_idx = None
        for emb in self.embed_text_chunks(text): # emb: F_EmbedTextOut
            vector = emb.vector
            point_id = uuid.uuid4()
            last_chunk_idx = emb.chunk_index
            # Insert vector
            self.client.upsert(
                collection_name = self.default_collection_name,
                points = [
                    PointStruct(
                        id = point_id,
                        vector = vector,
                        payload={
                            "sqlite_note_id": note_id,
                            "chunk_idx": emb.chunk_index,
                            "char_start": emb.char_start,
                            "char_end": emb.char_end
                        }
                    )
                ]
            )
        return {"last_chunk_idx": last_chunk_idx}

    def validate_collection_dim(self) -> None:
        emb_model_dim = embedding_model.get_sentence_embedding_dimension()
        configured_dim = settings.qdrant_vector_length
        if emb_model_dim is None:
            raise ValueError(f"Could not determine dimension for {settings.embedding_model}")
        # Handle case where modle produces 256 dim output, but .env forces 512
        if emb_model_dim != configured_dim:
            raise ValueError(
                f"{settings.embedding_model} produces {emb_model_dim}-dimensional vectors. "
                f"Set QDRANT_VECTOR_LENGTH={emb_model_dim} (currently {configured_dim})."
            )
        coll_info = self.client.get_collection(self.default_collection_name)
        collection_dim = coll_info.config.params.vectors.size
        # Handle case where existing collection dim doesnt match emb_model produced dim
        if collection_dim != emb_model_dim:
            raise ValueError(
                f"Qdrant collection '{self.default_collection_name}' uses "
                f"{collection_dim} dimensions, but {settings.embedding_model} "
                f"produces {emb_model_dim}. "
                "Recreate the collection and rebuild the index from SQLite."
            )
        # Check if embedding model for existing collection matches current embedder (it must) 
        collection_model = (coll_info.config.metadata or {}).get("embedding_model")
        if collection_model is None:
            raise ValueError(
                f"Qdrant collection '{self.default_collection_name}' has no embedding model recorded. "
                "Recreate the collection and rebuild the index from SQLite."
            )
        if collection_model != settings.embedding_model:
            raise ValueError(
                f"Qdrant collection '{self.default_collection_name}' was built with '{collection_model}', "
                f"but the active model is '{settings.embedding_model}'. "
                "Recreate the collection and rebuild the index from SQLite."
            )
        