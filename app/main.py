from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from sqlalchemy.exc import DatabaseError
from fastapi import HTTPException
from pydantic import BaseModel
from fastapi import Request
from fastapi import FastAPI
from threading import Lock
import uvicorn
import logging
import os
# Modules
from app.core.services import qdrant_svc, storage_svc
from app.core.config import ROOT_DIR, APP_DIR
from app.db import db
# Routers
from app.routers.embedding import router as embedding_router
from app.routers.storage import router as storage_router
from app.routers.qdrant import router as qdrant_router
from app.routers.sqlite import router as sqlite_router
from app.routers.rrf import router as rrf_router
from app.routers.ai import router as ai_router
from app.routers.ui import router as ui_router

class UnlockRequest(BaseModel):
    password: str

unlock_lock = Lock()
logger = logging.getLogger(__name__)

# Define app lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    qdrant_svc.create_collection_default() # Create note table in Qdrant
    app.state.locked = os.getenv("START_ENCRYPTED", "false").lower() == "true"
    if not app.state.locked:
        db.Base.metadata.create_all(bind=db.engine)  # Create tables in SQLite
        db.create_notes_fts() # notes.text full text search index 
        db.ensure_note_status_column()
        storage_svc.remove_pending_notes() # Remove partial/failed notes
    logger.warning(f"ROOT_DIR --- {ROOT_DIR}")
    logger.warning(f"APP_DIR --- {APP_DIR}")
    yield
# Define app
app = FastAPI(lifespan=lifespan)

@app.middleware("http")
async def require_unlocked(request: Request, call_next):
    if request.app.state.locked and request.url.path not in {"/", "/unlock"}:
        return JSONResponse(status_code=423, content={"detail": "Notebook is locked"})
    return await call_next(request)

# Register css/js
app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)
# Register routers
app.include_router(embedding_router)
app.include_router(storage_router)
app.include_router(qdrant_router)
app.include_router(sqlite_router)
app.include_router(rrf_router)
app.include_router(ui_router)
app.include_router(ai_router)

@app.get("/")
async def root(request: Request): # FastAPI supplies request
    return {"status": "ok", "locked": request.app.state.locked }

@app.post("/unlock")
def unlock(payload: UnlockRequest, request: Request):
    if request.client is None or request.client.host != "127.0.0.1":
        raise HTTPException(status_code=403, detail="Unlock is local only")
    with unlock_lock:
        if not request.app.state.locked:
            raise HTTPException(status_code=409, detail="Notebook already unlocked")
        try:
            db.unlock_database(db.db_path, payload.password)
        except (ValueError, DatabaseError):
            raise HTTPException(status_code=400, detail="Could not unlock notebook") from None
        db.Base.metadata.create_all(bind=db.engine)
        db.ensure_note_status_column()
        db.create_notes_fts()
        storage_svc.remove_pending_notes() # Remove pending/failed notes
        request.app.state.locked = False
    return {"locked": False}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

