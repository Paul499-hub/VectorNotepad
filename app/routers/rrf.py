from fastapi import APIRouter, HTTPException
# Modules
from app.core.services import rrf_svc
from app.schemas.router import IN_RRF

router = APIRouter(prefix="/rrf", tags=["Reciprocal Rank Fusion"])

@router.post("/fuse", status_code=200)
def r_rrf(
            payload: IN_RRF 
        ):
    try:
        return rrf_svc.RRF_merge_results(bm25_resp=payload.bm25_resp, vec_resp=payload.vec_resp)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
