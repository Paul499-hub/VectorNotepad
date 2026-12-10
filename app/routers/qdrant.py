from fastapi import APIRouter, HTTPException
# Modules
from app.schemas.router import  IN_SimilaritySearchRequest
from app.core.services import qdrant_svc

router = APIRouter(prefix="/qdrant", tags=["QDRANT"])

@router.get("/get_collections", status_code=200)
def r_qdrant_get_collection():
    try:
        return {"collections": qdrant_svc.get_collection_info()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/create_collection_default", status_code=200)
def r_qdrant_create_collection():
    try:
        return qdrant_svc.create_collection_default()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/similarity_search", status_code=200)
def r_similarity_search(
                        payload: IN_SimilaritySearchRequest,
                    ):
    try:
        return qdrant_svc.similarity_search(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    
@router.delete("/del_vector/{note_id}", status_code=200)
def r_delete_vector(
                    note_id: int
                ):
    try:
        return qdrant_svc.delete_vector(note_id = note_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/collections/{collection_name}")
def r_delete_collection(collection_name: str):
    deleted = qdrant_svc.client.delete_collection(collection_name=collection_name)
    return {"collection": collection_name, "deleted": deleted}


    
# Un-used
if False:
    pass
    # @router.post("/create_collections", status_code=200)
    # def r_qdrant_create_collections():
    #     try:
    #         qdrant_svc.create_collections(["notes_test"])
    #         return {"status": "ok", "collections": qdrant_svc.get_collection_info()}
    #     except ValueError as e:
    #         raise HTTPException(status_code=400, detail=str(e))
    #     except Exception as e:
    #         raise HTTPException(status_code=500, detail=str(e))