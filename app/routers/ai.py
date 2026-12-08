from fastapi import APIRouter, HTTPException
# Modules
from app.core.services import ai_svc
from app.schemas.ai import AiInput

router = APIRouter(prefix="/ai", tags=["AI"])

@router.post("/send_msg_to_ai", status_code=200)
def r_msg(
            payload: AiInput
        ):
    try:
        return ai_svc.msg_ai(msg=payload.msg)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/auto_prefix", status_code=200)
def r_msg(payload: AiInput):
    try:
        return ai_svc.generate_variant(payload.msg)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))