from fastapi import APIRouter, HTTPException, Form
# Modules
from app.services.embedding import EmbeddingService
from app.schemas.router import IN_TextEmbedRequest
from app.core.services import embedding_svc

router = APIRouter(prefix="/embed", tags=["Embedding"])

@router.post("/embed_text", status_code=200)
def r_embed_text(
                payload: IN_TextEmbedRequest
            ):
    try:
        return embedding_svc.embed_text(text=payload.text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/update_vec_chunk_overlap/{chunk_overlap}", status_code=200)
async def r_update_vector_chunk_overlap(
                                        chunk_overlap: int,
                                    ):
    try:
        if isinstance(chunk_overlap, int) and (0 < chunk_overlap < 9999):
            embedding_svc.chunk_overlap = chunk_overlap
        else:
            raise ValueError(f"Invalid value supplied: {chunk_overlap}")
        return embedding_svc.chunk_overlap
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))